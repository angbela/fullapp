"""NSGA-II Dredging Fleet Planner (merged from NSGA-II-dredgers-planner)."""

import sys
import time
from pathlib import Path

NSGA2_ROOT = str(Path(__file__).parent / "nsga2_dredgers")
if NSGA2_ROOT not in sys.path:
    sys.path.insert(0, NSGA2_ROOT)

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from metrics.indicators import igd_normalised
from nsga2.algorithm import run_nsga2
from nsga2.dominance import fast_non_dominated_sort
from problems.dredging import DREDGERS, MAX_DREDGERS, TOTAL_PCT, Dredging

ACCENT = "#E4572E"
REF_COLOUR = "#2E86AB"
GREY = "#B8C4CE"

st.title("🚜 NSGA-II Dredging Fleet Planner")
st.caption(
    "Choose up to three dredgers and split the volume between them. Minimise the operational "
    "duration and the total cost, and watch the Pareto front evolve."
)


@st.cache_data(show_spinner=False)
def reference_front_for(volume, fleet):
    """Exact true front by enumeration. Cached so repeated runs stay fast."""
    return Dredging(volume, list(fleet)).reference_front()


def fmt_idr(value):
    if value >= 1e9:
        return f"IDR {value / 1e9:,.2f} billion"
    return f"IDR {value / 1e6:,.0f} million"


st.markdown(
    "<style>[data-testid='stMetricValue'] {font-size: 1.5rem;}</style>",
    unsafe_allow_html=True,
)


with st.sidebar:
    st.header("Dredging job")
    volume = st.number_input(
        "Volume to dredge (m³)", min_value=1.0, value=100_000.0, step=1_000.0, format="%.0f",
    )
    st.caption(
        f"Up to {MAX_DREDGERS} dredgers. Repeat a type to use identical units "
        f"(A, A, B means two A's and one B)."
    )

    st.header("Algorithm")
    pop_size = st.slider("Population size", min_value=10, max_value=300, value=100, step=2)
    n_gen = st.slider("Generations", min_value=10, max_value=500, value=200, step=10)
    seed = st.number_input("Random seed", min_value=0, max_value=9999, value=0, step=1)
    standard_mutation = st.checkbox(
        "Standard mutation (1 / number of genes)", value=True,
        help="On by default, as the original algorithm (about 17% per gene for six genes). Untick to set your own rate.",
    )
    mutation_pct = st.slider(
        "Mutation probability (% per gene)", min_value=0, max_value=100, value=17, step=1,
        disabled=standard_mutation,
        help="Chance that each gene mutates. Used only when the standard mutation box is unticked.",
    )
    standard_elitism = st.checkbox(
        "Standard NSGA-II elitism (keep all best parents and offspring)", value=True,
        help="On by default, as the original algorithm. Untick to set the elitism ratio below.",
    )
    elitism_pct = st.slider(
        "Elitism ratio (% of next generation from parents)", min_value=0, max_value=90, value=50, step=5,
        disabled=standard_elitism,
        help="0% keeps only offspring. Higher values keep more of the best parents each generation.",
    )
    delay_ms = st.slider("Animation delay (ms per generation)", min_value=0, max_value=300, value=30, step=10)

    with st.expander("Dredger fleet data"):
        fleet_df = pd.DataFrame(DREDGERS, columns=["Dredger", "IDR/day", "Productivity (m³/day)"])
        fleet_edit = st.data_editor(
            fleet_df, hide_index=True, num_rows="fixed", key="fleet", width="stretch",
        )

    run_clicked = st.button("▶ Run optimisation", type="primary")

fleet = tuple(
    (str(name), float(rate), float(prod))
    for name, rate, prod in fleet_edit.dropna().itertuples(index=False)
)
if not fleet:
    st.error("Add at least one dredger to the fleet data.")
    st.stop()

problem = Dredging(volume, list(fleet))
reference = reference_front_for(volume, fleet)

metric_cols = st.columns(5)
metric_slots = [col.empty() for col in metric_cols]
chart_cols = st.columns(2)
decision_slot = chart_cols[0].empty()
objective_slot = chart_cols[1].empty()
convergence_slot = st.empty()
table_header = st.empty()
table_slot = st.empty()


def plan_frame(X):
    """One row per distinct plan on the front, with duration, cost and per-dredger shares."""
    types, pct = problem.decode(X)
    F = problem.objectives(types, pct)
    days = np.where(pct > 0, problem.volume * pct / TOTAL_PCT / problem.prod[types], 0.0)
    rows = {}
    for i in range(len(X)):
        label = problem.plan_label(types[i], pct[i])
        if label in rows:
            continue
        slots = sorted(
            (problem.codes[t], int(p), float(d))
            for t, p, d in zip(types[i], pct[i], days[i]) if p > 0
        )
        row = {code: 0 for code in problem.codes}
        for code, p, _ in slots:
            row[code] += p
        row.update({
            "Plan": label,
            "Breakdown": " · ".join(f"{c} {p}% ({d:,.1f} d)" for c, p, d in slots),
            "Duration (days)": float(F[i, 0]),
            "Cost (IDR)": float(F[i, 1]),
        })
        rows[label] = row
    return pd.DataFrame(rows.values()).sort_values("Duration (days)").reset_index(drop=True)


def decision_figure(df=None):
    """Workload split per Pareto plan, as stacked bars that always total 100%."""
    fig = go.Figure()
    if df is not None and len(df):
        x = list(range(1, len(df) + 1))
        for code in problem.codes:
            if df[code].sum() > 0:
                fig.add_trace(go.Bar(
                    x=x, y=df[code], name=f"Dredger {code}", hovertext=df["Plan"],
                    hovertemplate="%{hovertext}<extra></extra>",
                ))
    fig.update_layout(
        title="Workload split per plan (decision space)",
        xaxis_title="Plan (fastest first)", yaxis_title="Share of volume (%)",
        barmode="stack", yaxis=dict(range=[0, TOTAL_PCT]),
        height=420, legend=dict(orientation="h", y=-0.2),
    )
    return fig


def objective_figure(pop_F=None, df=None):
    """Objective space: duration vs cost, with the true front for comparison."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=reference[:, 0], y=reference[:, 1] / 1e9, mode="lines", name="true front",
        line=dict(color=REF_COLOUR, width=3),
    ))
    if pop_F is not None:
        fig.add_trace(go.Scatter(
            x=pop_F[:, 0], y=pop_F[:, 1] / 1e9, mode="markers", name="population",
            marker=dict(color=GREY, size=6, opacity=0.5),
        ))
    if df is not None and len(df):
        fig.add_trace(go.Scatter(
            x=df["Duration (days)"], y=df["Cost (IDR)"] / 1e9, mode="markers", name="NSGA-II front",
            hovertext=df["Plan"], marker=dict(color=ACCENT, size=9, line=dict(color="white", width=1)),
        ))
    fig.update_layout(
        title="Duration vs cost (objective space)",
        xaxis_title="Operational duration (days)", yaxis_title="Total cost (IDR billion)",
        height=420, legend=dict(orientation="h", y=-0.2),
    )
    return fig


def convergence_figure(gens, igds):
    fig = go.Figure(go.Scatter(
        x=gens, y=igds, mode="lines+markers", line=dict(color=ACCENT, width=3),
        marker=dict(size=5),
    ))
    fig.update_layout(
        title="Convergence: normalised IGD (lower is better)",
        xaxis_title="Generation", yaxis_title="IGD (normalised)",
        height=300,
    )
    return fig


def show_metrics(gen, n_front, fastest, cheapest, igd_value):
    values = [
        ("Generation", f"{gen} / {n_gen}"),
        ("Plans on front", f"{n_front}"),
        ("Fastest", f"{fastest:,.1f} days" if fastest is not None else "–"),
        ("Cheapest", fmt_idr(cheapest) if cheapest is not None else "–"),
        ("Distance to true front", f"{igd_value:.4f}" if igd_value is not None else "–"),
    ]
    for slot, (label, value) in zip(metric_slots, values):
        slot.metric(label, value)


def draw_initial_state():
    show_metrics(0, 0, None, None, None)
    decision_slot.plotly_chart(decision_figure(), width="stretch")
    objective_slot.plotly_chart(objective_figure(), width="stretch")


draw_initial_state()

if run_clicked:
    gens, igds = [], []
    update_every = max(1, n_gen // 100)

    def on_generation(gen, X, F, CV):
        fronts = fast_non_dominated_sort(F, CV)
        front_idx = fronts[0]
        igd_value = igd_normalised(F[front_idx], reference)
        gens.append(gen)
        igds.append(igd_value)

        if gen % update_every == 0 or gen == n_gen:
            df = plan_frame(X[front_idx])
            show_metrics(
                gen, len(df), df["Duration (days)"].min(), df["Cost (IDR)"].min(), igd_value,
            )
            decision_slot.plotly_chart(decision_figure(df), width="stretch", key=f"dec_{gen}")
            objective_slot.plotly_chart(
                objective_figure(F, df), width="stretch", key=f"obj_{gen}",
            )
            convergence_slot.plotly_chart(convergence_figure(gens, igds), width="stretch", key=f"conv_{gen}")

        if delay_ms:
            time.sleep(delay_ms / 1000.0)

    with st.spinner("Evolving dredging plans..."):
        result = run_nsga2(
            problem, pop_size=pop_size, n_gen=n_gen, seed=int(seed), callback=on_generation,
            prob_mut=None if standard_mutation else mutation_pct / 100.0,
            elite_ratio=None if standard_elitism else elitism_pct / 100.0,
        )

    final = plan_frame(result.pareto_X)
    st.success(
        f"Done: {len(final)} distinct plans on the Pareto front after "
        f"{result.n_evals:,} evaluations."
    )
    table = pd.DataFrame({
        "Breakdown": final["Breakdown"],
        "Duration (days)": final["Duration (days)"].round(1),
        "Cost": final["Cost (IDR)"].map(fmt_idr),
    })
    table_header.subheader("Pareto-optimal dredging plans")
    table_slot.dataframe(table, width="stretch", hide_index=True)
else:
    st.info("Set the volume and fleet data in the sidebar, then press **Run optimisation**.")
