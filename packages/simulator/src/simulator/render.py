"""Render parsed Lightplotter plots with matplotlib's 3D toolkit."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d.art3d import Line3DCollection
from mpl_toolkits.mplot3d.axes3d import Axes3D

from .plot import Color, Plot, Point

View = Literal["3d", "camera"] | tuple[float, float]

#: ``(elevation, azimuth)`` pairs for the named camera views. ``"camera"``
#: looks straight down the -Z axis, matching the Lightplotter's camera.
_VIEWS: dict[str, tuple[float, float]] = {
    "3d": (22.0, -60.0),
    "camera": (90.0, -90.0),
}

_DEFAULT_FIGURE_SIZE = (8.0, 8.0)


def render_plot(
    plot: Plot,
    *,
    ax: Axes3D | None = None,
    view: View = "3d",
    background: str = "black",
    line_width: float = 1.5,
    show_cube: bool = True,
    show_axes: bool = False,
    show_title: bool = True,
    figure_size: tuple[float, float] = _DEFAULT_FIGURE_SIZE,
    dpi: int = 100,
) -> tuple[Figure, Axes3D]:
    """Draw ``plot`` as a 3D matplotlib figure.

    Args:
        plot: The parsed plot to render.
        ax: An existing 3D axes to draw into. A new figure is created when
            omitted.
        view: ``"3d"`` for an overview, ``"camera"`` for the plotter camera's
            straight-on view, or an explicit ``(elevation, azimuth)`` pair.
        background: Figure and axes background color.
        line_width: Width of the plotted light trails in points.
        show_cube: Draw the -1 to 1 plotting cube as a wireframe.
        show_axes: Show axis labels, ticks and grid.
        show_title: Show the plot name above the figure.
        figure_size: Figure size in inches, used only when creating a figure.
        dpi: Figure resolution, used only when creating a figure.

    Returns:
        The figure and 3D axes containing the rendering.
    """

    elevation, azimuth = _resolve_view(view)

    if ax is None:
        figure = plt.figure(figsize=figure_size, dpi=dpi, facecolor=background)
        ax = figure.add_subplot(projection="3d")
    else:
        figure = ax.figure
        figure.set_facecolor(background)

    ax.set_facecolor(background)

    # Keep the panes out of the way so the background shows through.
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_pane_color((0.0, 0.0, 0.0, 0.0))

    foreground = _foreground(background)

    if show_cube:
        cube = Line3DCollection(
            _cube_edges(),
            colors=foreground,
            linewidths=0.8,
            alpha=0.3,
        )
        ax.add_collection3d(cube)

    lines, colors = _polylines(plot)
    if lines:
        trails = Line3DCollection(
            lines,
            colors=colors,
            linewidths=line_width,
            capstyle="round",
            joinstyle="round",
        )
        ax.add_collection3d(trails)

    limit = plot.extent
    ax.set_xlim(-limit, limit)
    ax.set_ylim(-limit, limit)
    ax.set_zlim(-limit, limit)
    ax.set_box_aspect((1.0, 1.0, 1.0))
    ax.view_init(elev=elevation, azim=azimuth)

    if show_axes:
        ax.set_axis_on()
        ax.set_xlabel("X", color=foreground)
        ax.set_ylabel("Y", color=foreground)
        ax.set_zlabel("Z", color=foreground)
        ax.tick_params(colors=foreground)
        ax.grid(True, color=foreground, alpha=0.2)
    else:
        ax.set_axis_off()

    if show_title:
        ax.set_title(plot.name, color=foreground, pad=8)

    return figure, ax


def save_plot(
    plot: Plot,
    path: str | Path,
    *,
    dpi: int = 200,
    **kwargs: Any,
) -> Path:
    """Render ``plot`` and write it to ``path``.

    The ``.png`` suffix is added when ``path`` has no suffix. Extra keyword
    arguments are forwarded to :func:`render_plot`.
    """

    destination = Path(path)
    if not destination.suffix:
        destination = destination.with_suffix(".png")

    figure, _ = render_plot(plot, dpi=dpi, **kwargs)
    try:
        figure.savefig(
            destination,
            dpi=dpi,
            facecolor=figure.get_facecolor(),
        )
    finally:
        plt.close(figure)

    return destination


def show_plot(plot: Plot, **kwargs: Any) -> None:
    """Render ``plot`` in an interactive matplotlib window."""

    render_plot(plot, **kwargs)
    plt.show()


def _resolve_view(view: View) -> tuple[float, float]:
    if isinstance(view, str):
        try:
            return _VIEWS[view]
        except KeyError:
            choices = ", ".join(sorted(_VIEWS))
            raise ValueError(
                f"unknown view {view!r}; expected one of {choices}"
            ) from None
    elevation, azimuth = view
    return float(elevation), float(azimuth)


def _polylines(plot: Plot) -> tuple[list[list[Point]], list[Color]]:
    """Join consecutive segments of the same color into polyline runs."""

    lines: list[list[Point]] = []
    colors: list[Color] = []

    for segment in plot.segments:
        if lines and colors[-1] == segment.color and lines[-1][-1] == segment.start:
            lines[-1].append(segment.end)
        else:
            lines.append([segment.start, segment.end])
            colors.append(segment.color)

    return lines, colors


def _cube_edges(half_size: float = 1.0) -> list[list[Point]]:
    corners = [
        (x * half_size, y * half_size, z * half_size)
        for x in (-1.0, 1.0)
        for y in (-1.0, 1.0)
        for z in (-1.0, 1.0)
    ]

    return [
        [first, second]
        for index, first in enumerate(corners)
        for second in corners[index + 1 :]
        if sum(a != b for a, b in zip(first, second)) == 1
    ]


def _foreground(background: str) -> str:
    red, green, blue = to_rgb(background)
    luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    return "black" if luminance > 0.5 else "white"
