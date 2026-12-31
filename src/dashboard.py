"""Streamlit dashboard for Parts 2-4, reading cell_counts.db."""

import plotly.express as px
import streamlit as st

from load_data import POPULATIONS
from src import part2_initial_analysis as part2
from src import part3_statistical_analysis as part3
from src import part4_data_subset_analysis as part4
from src.database import query
from src.part3_statistical_analysis import COLORS, LABELS, RESPONSE_LABELS

st.set_page_config(page_title="Miraclib trial: immune cell populations", layout="wide")

frequency_table = st.cache_data(part2.frequency_table)
responder_frequencies = st.cache_data(part3.responder_frequencies)


@st.cache_data
def filter_options(table, column):
    # Both names come from the literals below, never from user input.
    return query(f"SELECT DISTINCT {column} FROM {table} ORDER BY {column}")[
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
    view = st.radio("Observations compared", list(part3.VIEWS), horizontal=True)
    observations = part3.select_view(responder_frequencies(), view)
    statistics = part3.compare_responders(observations)

    if view == part3.ALL_SAMPLES:
        st.warning(
            "Each patient contributes three samples here, so the observations are not "
            "independent and these p-values are not reliable."
        )

    plotted = observations.assign(
        group=observations["response"].map(RESPONSE_LABELS),
        Population=observations["population"].map(LABELS),
    )
    fig = px.box(
        plotted, x="Population", y="percentage", color="group",
        category_orders={"Population": list(LABELS.values()), "group": list(COLORS)},
        color_discrete_map=COLORS, hover_data=["subject"],
        labels={"percentage": "Relative frequency (%)", "Population": "", "group": "Patient group"},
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
    patients = observations.groupby("response")["subject"].nunique()
    st.caption(
        f"{patients['yes']} responders and {patients['no']} non-responders. Medians are "
        "percentages. Two-sided Mann-Whitney U tests, with q-values from the "
        "Benjamini-Hochberg adjustment over the five populations."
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
    subset = part4.subset_samples(*chosen)

    if subset.empty:
        st.info("No samples match these filters.")
    else:
        st.metric("Samples", f"{len(subset):,}")
        for box, (name, group, counted) in zip(st.columns(3), part4.COUNTS):
            box.markdown(name.replace("_", " ").capitalize())
            box.dataframe(part4.count_by(subset, group, counted), hide_index=True)
        st.dataframe(subset, hide_index=True)

    st.metric(
        "Mean B cell count at day 0, male melanoma responders, all treatments and sample types",
        f"{part4.mean_b_cells():.2f}",
    )


st.title("Miraclib trial: immune cell populations")
for tab, show in zip(
    st.tabs(["Data overview", "Responder comparison", "Sample subsets"]),
    [show_overview, show_responders, show_subsets],
):
    with tab:
        show()
