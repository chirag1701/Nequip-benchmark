"""Common look of the figures: fonts, sizes, colours and the save function."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIGURES = Path(__file__).resolve().parent.parent / "figures"
SINGLE, DOUBLE = 3.4, 7.0  # column widths in inches
SMALL = 7
INK, SOFT, GRID = "#0b0b0b", "#6f6d68", "#e4e3df"
COLOR = {"NequIP": "#1baf7a", "NequIP-LR": "#2a78d6", "NequIP-NoQeQ": "#eb6834"}
MARKER = {"NequIP": "D", "NequIP-LR": "o", "NequIP-NoQeQ": "s"}

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Times", "Nimbus Roman", "STIXGeneral", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8,
    "xtick.labelsize": SMALL, "ytick.labelsize": SMALL, "legend.fontsize": SMALL,
    "legend.frameon": False, "legend.handlelength": 1.6,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": 0.6, "axes.edgecolor": SOFT, "axes.grid": True, "axes.axisbelow": True,
    "grid.color": GRID, "grid.linewidth": 0.5,
    "xtick.color": SOFT, "ytick.color": SOFT, "xtick.labelcolor": INK, "ytick.labelcolor": INK,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "lines.linewidth": 1.3, "lines.markersize": 4.5,
    "figure.constrained_layout.use": True, "savefig.bbox": "tight", "savefig.pad_inches": 0.03,
    "pdf.fonttype": 42,
})


def letters(axes):
    """Put (a), (b), ... above the top-left corner of each panel."""
    for ax, letter in zip(axes, "abcdefghi"):
        ax.text(-0.02, 1.03, f"({letter})", transform=ax.transAxes, ha="right", va="bottom", fontweight="bold")


def save(fig, name):
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / f"{name}.pdf")
    fig.savefig(FIGURES / f"{name}.png", dpi=250)
    plt.close(fig)
    print(f"figures/{name}.pdf")
