"""Streamlit dashboard for Parts 2-4, reading cell_counts.db."""

import plotly.express as px
import streamlit as st

import analysis
from figures import COLORS, LABELS, RESPONSE_LABELS
from load_data import POPULATIONS

st.set_page_config(page_title="Miraclib trial: immune cell populations", layout="wide")

frequency_table = st.cache_data(analysis.frequency_table)
responder_frequencies = st.cache_data(analysis.responder_frequencies)


@st.cache_data
def filter_options(table, column):
    # Both names come from the literals below, never from user input.
    return analysis.query(f"SELECT DISTINCT {column} FROM {table} ORDER BY {column}")[
        column
    ].tolist()


def show_overview():
    st.subheader("Relative frequency of each population in each sample")
    table = frequency_table()
    left, right = st.columns(2)
    search = left.text_input("Sample ID contains")
    populations = right.multiselect(
        "Populations", POPULATIONS, default=POPULATIONS, format_func=LABELS.get
    )
    shown = table[
        table["sample"].str.contains(search, regex=False) & table["population"].isin(populations)
    ]
    st.caption(f"{len(shown):,} rows from {shown['sample'].nunique():,} samples")
    st.dataframe(
        shown,
        hide_index=True,
        column_config={"percentage": st.column_config.NumberColumn(format="%.2f")},
    )
    st.download_button("Download as CSV", shown.to_csv(index=False), "frequency_table.csv")


def show_responders():
    st.subheader("Responders and non-responders: melanoma, miraclib, PBMC")
    view = st.radio("Observations compared", list(analysis.VIEWS), horizontal=True)
    observations = analysis.select_view(responder_frequencies(), view)
    statistics = analysis.compare_responders(observations)

    significant = statistics.loc[statistics["significant"], "population"].map(LABELS)
    if len(significant):
        st.markdown(f"Significant at q < {analysis.ALPHA}: {', '.join(significant)}.")
    else:
        best = statistics.loc[statistics["p_value"].idxmin()]
        st.markdown(
            f"No population differs significantly at q < {analysis.ALPHA}. "
            f"The smallest p-value is for {LABELS[best['population']]} "
            f"(p = {best['p_value']:.3f}, q = {best['q_value']:.3f}, AUC = {best['auc']:.2f})."
        )
    if view == analysis.ALL_SAMPLES:
        st.warning(
            "Each patient contributes three samples here, so the observations are not "
            "independent and these p-values are not reliable."
        )

    plotted = observations.assign(
        Response=observations["response"].map(RESPONSE_LABELS),
        Population=observations["population"].map(LABELS),
    )
    fig = px.box(
        plotted, x="Population", y="percentage", color="Response",
        category_orders={"Population": list(LABELS.values()), "Response": list(COLORS)},
        color_discrete_map=COLORS, hover_data=["subject"],
        labels={"percentage": "Relative frequency (%)", "Population": ""},
    )
    fig.update_yaxes(rangemode="tozero", showgrid=False)
    fig.update_layout(legend={"orientation": "h", "y": -0.12, "x": 0.5, "xanchor": "center"})
    st.plotly_chart(fig)

    st.dataframe(
        statistics.assign(population=statistics["population"].map(LABELS)),
        hide_index=True,
        column_config={
            c: st.column_config.NumberColumn(format="%.3f")
            for c in statistics.columns
            if statistics[c].dtype == float
        },
    )
    st.caption(
        "Two-sided Mann-Whitney U tests, with q-values from the Benjamini-Hochberg adjustment "
        "over the five populations. Medians are percentages. AUC is the chance that a random "
        "responder has a higher frequency than a random non-responder, and 0.5 means no separation."
    )


def show_subsets():
    st.subheader("Sample subsets")
    st.caption("The starting filters select baseline PBMC samples from melanoma patients given miraclib.")
    filters = [
        ("Condition", "subjects", "condition", "melanoma"),
        ("Treatment", "subjects", "treatment", "miraclib"),
        ("Sample type", "samples", "sample_type", "PBMC"),
        ("Days from treatment start", "samples", "time_from_treatment_start", 0),
    ]
    chosen = []
    for box, (label, table, column, default) in zip(st.columns(4), filters):
        options = filter_options(table, column)
        chosen.append(box.selectbox(label, options, index=options.index(default)))
    subset = analysis.subset_samples(*chosen)

    if subset.empty:
        st.info("No samples match these filters.")
    else:
        summary = analysis.subset_summary(subset)
        st.metric("Samples", f"{len(subset):,}")
        titles = {
            "project": "Samples per project",
            "response": "Subjects by response",
            "sex": "Subjects by sex",
        }
        for box, (column, title) in zip(st.columns(3), titles.items()):
            box.markdown(title)
            box.dataframe(
                summary.loc[summary["grouped_by"] == column, ["group", "n"]], hide_index=True
            )
        st.dataframe(subset, hide_index=True)

    st.metric(
        "Mean B cell count at day 0, male melanoma responders, all treatments and sample types",
        f"{analysis.mean_b_cells():.2f}",
    )


st.title("Miraclib trial: immune cell populations")
for tab, show in zip(
    st.tabs(["Data overview", "Responder comparison", "Sample subsets"]),
    [show_overview, show_responders, show_subsets],
):
    with tab:
        show()
