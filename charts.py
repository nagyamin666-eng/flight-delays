"""Shared chart style."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Draw to files, without opening a window.
import matplotlib.pyplot as plt

CHART_DIR = Path(__file__).parent / "charts"
BLUE = "#257de0"
ORANGE = "#f47230"
INK = "#191919"
SOFT_INK = "#666666"


def new_chart(title, subtitle):
    """An empty chart with a percentage axis that starts at zero."""
    figure, axis = plt.subplots(figsize=(9, 4.8), layout="constrained")
    figure.suptitle(title, x=0.01, ha="left", fontsize=15, fontweight="bold", color=INK)
    axis.set_title(subtitle, loc="left", fontsize=10.5, color=SOFT_INK, pad=12)
    axis.yaxis.set_major_formatter(lambda value, _: f"{value:.0f}%")
    axis.set_axisbelow(True)
    axis.grid(axis="y", color="#e6e6e6", linewidth=1)
    axis.tick_params(length=0, colors=SOFT_INK)
    axis.xaxis.label.set_color(SOFT_INK)
    axis.spines[["top", "left", "right"]].set_visible(False)
    axis.spines["bottom"].set_color("#cccccc")
    return figure, axis


def save(figure, name):
    figure.axes[0].set_ylim(bottom=0)
    figure.savefig(CHART_DIR / name, dpi=150)
    plt.close(figure)
