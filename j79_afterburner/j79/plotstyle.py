"""Shared matplotlib style for report figures (print-friendly, light background)."""
import matplotlib as mpl
import matplotlib.pyplot as plt

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT2 = "#52514e"
GRID = "#e4e3df"

REAL = "#2a78d6"    # categorical slot 1 (blue)
IDEAL = "#eb6834"   # categorical slot 2 (orange)
ACCENT = "#1baf7a"  # slot 3

# ordinal blue ramp for altitude (step 250 -> 700); low altitude = light
ALT_RAMP = ["#86b6ef", "#6da7ec", "#5598e7", "#3987e5", "#2a78d6", "#256abf",
            "#1c5cab", "#184f95", "#104281", "#0d366b"]


def alt_colors(n: int):
    if n == 1:
        return [ALT_RAMP[5]]
    idx = [round(i * (len(ALT_RAMP) - 1) / (n - 1)) for i in range(n)]
    return [ALT_RAMP[i] for i in idx]


def apply():
    mpl.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT, "text.color": TEXT,
        "xtick.color": TEXT2, "ytick.color": TEXT2,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False,
        "lines.linewidth": 2.0, "font.size": 10, "axes.titlesize": 11,
        "axes.titleweight": "bold", "legend.frameon": False,
        "savefig.dpi": 200, "savefig.bbox": "tight",
    })


def save(fig, path):
    fig.savefig(path)
    plt.close(fig)
