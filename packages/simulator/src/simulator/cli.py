"""Command line interface for the Lightplotter simulator."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

from .plot import PlotFormatError, load_plot
from .render import save_plot, show_plot


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="simulator",
        description=(
            "Render a Lightplotter plot JSON file as a matplotlib 3D "
            "simulation of the long-exposure image."
        ),
    )
    parser.add_argument("input", type=Path, help="Lightplotter JSON file to simulate")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        metavar="PATH",
        help="save the rendering to PATH instead of only opening a window",
    )
    parser.add_argument(
        "--view",
        choices=("3d", "camera"),
        default="3d",
        help="camera preset: '3d' overview or 'camera' straight-on view (default: 3d)",
    )
    parser.add_argument(
        "--show-axes",
        action="store_true",
        help="show axis labels, ticks and grid",
    )
    parser.add_argument(
        "--no-cube",
        action="store_true",
        help="hide the -1 to 1 plotting cube wireframe",
    )
    parser.add_argument(
        "--no-title",
        action="store_true",
        help="hide the plot name",
    )
    parser.add_argument(
        "--line-width",
        type=float,
        default=1.5,
        metavar="POINTS",
        help="width of the light trails in points (default: 1.5)",
    )
    parser.add_argument(
        "--background",
        default="black",
        metavar="COLOR",
        help="background color (default: black)",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=200,
        help="resolution used when saving (default: 200)",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="also open an interactive window when --output is given",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        plot = load_plot(args.input)
    except OSError as exc:
        parser.exit(1, f"simulator: error: {exc}\n")
    except PlotFormatError as exc:
        parser.exit(1, f"simulator: error: {args.input}: {exc}\n")

    render_options = {
        "view": args.view,
        "background": args.background,
        "line_width": args.line_width,
        "show_cube": not args.no_cube,
        "show_axes": args.show_axes,
        "show_title": not args.no_title,
    }

    if args.output is not None:
        destination = save_plot(plot, args.output, dpi=args.dpi, **render_options)
        print(f"Saved {plot.name!r} to {destination}")
        if args.show:
            show_plot(plot, **render_options)
    else:
        show_plot(plot, **render_options)
