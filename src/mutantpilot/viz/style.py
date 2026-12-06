"""Shared figure styling.

One place defines the palette and the chrome so that every figure in the report
reads as part of the same set. Colours follow a validated scheme: categorical
hues are assigned in a fixed order (never cycled), magnitude uses a single-hue
sequential ramp, and signed quantities use a blue-to-red diverging ramp with a
neutral grey midpoint.
"""

from __future__ import annotations

import matplotlib as mpl
from matplotlib.colors import LinearSegmentedColormap

#: Categorical slots, in assignment order.
SERIES = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17")

#: Chart chrome.
SURFACE = "#ffffff"
INK = "#191919"
INK_SECONDARY = "#666666"
GRID = "#e7e7e7"
MUTED = "#9c9c9c"

#: Single-hue ramp for magnitude (light to dark blue).
SEQUENTIAL_STEPS = ("#cce3fd", "#9dc8f7", "#519ced", "#257de0", "#1b64be", "#0e3d7e")
SEQUENTIAL = LinearSegmentedColormap.from_list("mutantpilot_sequential", SEQUENTIAL_STEPS)

#: Diverging ramp for signed effects (blue, neutral grey, red).
DIVERGING_STEPS = ("#0e3d7e", "#257de0", "#9dc8f7", "#efefef", "#f7a9a9", "#ec4647", "#9b1f20")
DIVERGING = LinearSegmentedColormap.from_list("mutantpilot_diverging", DIVERGING_STEPS)


def apply_style() -> None:
    """Set the Matplotlib defaults used by every figure."""

    mpl.rcParams.update(
        {
            "figure.facecolor": SURFACE,
            "figure.dpi": 150,
            "savefig.dpi": 150,
            "savefig.bbox": "tight",
            "savefig.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "axes.edgecolor": GRID,
            "axes.labelcolor": INK_SECONDARY,
            "axes.titlecolor": INK,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.labelsize": 9,
            "axes.grid": True,
            "axes.axisbelow": True,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "xtick.color": INK_SECONDARY,
            "ytick.color": INK_SECONDARY,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.frameon": False,
            "legend.fontsize": 8,
            "font.size": 9,
            "lines.linewidth": 2.0,
            "lines.markersize": 5,
        }
    )


def label_inside(color: str) -> str:
    """Ink for a label drawn on top of a filled mark."""

    return "#0b0b0b" if color in {"#f2a600", "#cce3fd", "#9dc8f7", "#efefef"} else "#ffffff"
