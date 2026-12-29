"""Draw the Part 3 boxplot from outputs/responder_boxplot.csv."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from analysis import OUTPUT_DIR
from load_data import POPULATIONS

LABELS = {
    "b_cell": "B cell",
    "cd8_t_cell": "CD8 T cell",
    "cd4_t_cell": "CD4 T cell",
    "nk_cell": "NK cell",
    "monocyte": "Monocyte",
}
RESPONSE_LABELS = {"yes": "Responder", "no": "Non-responder"}
COLORS = {"Responder": "#0072B2", "Non-responder": "#E69F00"}


def main():
    data = pd.read_csv(OUTPUT_DIR / "responder_boxplot.csv")
    data["Response"] = data["response"].map(RESPONSE_LABELS)

    plt.rcParams.update({"figure.dpi": 300, "savefig.dpi": 300, "savefig.transparent": True})
    fig, ax = plt.subplots(figsize=(7, 3.6))
    sns.boxplot(
        data=data, x="population", y="percentage", hue="Response",
        order=POPULATIONS, hue_order=list(COLORS), palette=COLORS,
        width=0.65, gap=0.12, linewidth=0.8, fliersize=1.5, ax=ax,
    )
    ax.set_xticks(range(len(POPULATIONS)), [LABELS[p] for p in POPULATIONS])
    ax.set(xlabel="", ylabel="Relative frequency (%)")
    ax.set_ylim(bottom=0)
    sns.despine(ax=ax)
    sns.move_legend(ax, "upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False)
    for suffix in ("pdf", "png"):
        fig.savefig(OUTPUT_DIR / f"responder_boxplot.{suffix}", bbox_inches="tight")


if __name__ == "__main__":
    main()
