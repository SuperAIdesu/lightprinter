"""Simulate Lightplotter plots as matplotlib 3D figures."""

from __future__ import annotations

from .cli import main
from .plot import (
    OFF,
    ORIGIN,
    Color,
    Plot,
    PlotFormatError,
    Point,
    Segment,
    load_plot,
    parse_plot,
)
from .render import render_plot, save_plot, show_plot

__all__ = [
    "OFF",
    "ORIGIN",
    "Color",
    "Plot",
    "PlotFormatError",
    "Point",
    "Segment",
    "load_plot",
    "main",
    "parse_plot",
    "render_plot",
    "save_plot",
    "show_plot",
]
