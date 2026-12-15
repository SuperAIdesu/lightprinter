"""Convert a single font character into a Lightplotter plot.

The glyph outline is flattened into straight line segments with fontPens,
mapped from font units into the Lightplotter's -1 to 1 coordinate space, and
returned as a :class:`simulator.Plot`.
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from fontPens.flattenPen import FlattenPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont, TTLibError
from simulator import Color, Plot, Segment

DEFAULT_FONT_DIR = "/usr/share/fonts/adobe-source-han-sans/"
DEFAULT_FONT_NAME = "SourceHanSansCN-Bold.otf"
DEFAULT_CHAR = "A"
DEFAULT_COLOR: Color = (116 / 255, 199 / 255, 236 / 255)


@dataclass(frozen=True, slots=True)
class PrintInput:
    """The character, font, and color to print."""

    font_dir: str | Path
    font_name: str
    char: str
    color: Color


@dataclass(frozen=True, slots=True)
class PrintSettings:
    """How the glyph is placed inside the plotter's coordinate cube."""

    z: float
    x_bound: tuple[float, float]
    y_bound: tuple[float, float]
    segment_len: float


def build_plot(print_input: PrintInput, print_settings: PrintSettings) -> Plot:
    """Flatten a glyph into a Lightplotter plot.

    Raises:
        ValueError: If ``char`` is not a single character or the font has no
            glyph for it.
    """

    if len(print_input.char) != 1:
        raise ValueError("char must be exactly one character")

    font_path = Path(print_input.font_dir) / print_input.font_name
    with TTFont(font_path) as font:
        glyph_set = font.getGlyphSet()
        cmap = font.getBestCmap()
        units_per_em = font["head"].unitsPerEm

        glyph_name = cmap.get(ord(print_input.char))
        if glyph_name is None:
            raise ValueError(
                f"font {print_input.font_name!r} has no glyph for {print_input.char!r}"
            )

        recording_pen = RecordingPen()
        flatten_pen = FlattenPen(
            recording_pen,
            approximateSegmentLength=print_settings.segment_len,
            segmentLines=False,
            filterDoubles=True,
        )
        glyph_set[glyph_name].draw(flatten_pen)

    segments: list[Segment] = []
    last_point: tuple[float, float] | None = None

    for operator, points in recording_pen.value:
        if operator == "moveTo":
            last_point = points[0]

        elif operator == "lineTo":
            assert last_point is not None
            segments.append(
                Segment(
                    start=_to_plot_point(
                        last_point[0],
                        last_point[1],
                        print_settings,
                        units_per_em,
                    ),
                    end=_to_plot_point(
                        points[0][0],
                        points[0][1],
                        print_settings,
                        units_per_em,
                    ),
                    color=print_input.color,
                )
            )
            last_point = points[0]

        elif operator in ("closePath", "endPath"):
            last_point = None

    return Plot(name=print_input.char, segments=tuple(segments))


def main(argv: Sequence[str] | None = None) -> None:
    """Write a single character as a Lightplotter JSON file."""

    parser = argparse.ArgumentParser(
        prog="lightprinter-character",
        description="Convert a single character from a font into Lightplotter JSON.",
    )
    parser.add_argument(
        "char",
        nargs="?",
        default=DEFAULT_CHAR,
        help=f"character to print (default: {DEFAULT_CHAR!r})",
    )
    parser.add_argument(
        "--font-dir",
        default=DEFAULT_FONT_DIR,
        help=f"directory containing the font (default: {DEFAULT_FONT_DIR})",
    )
    parser.add_argument(
        "--font-name",
        default=DEFAULT_FONT_NAME,
        help=f"font file name (default: {DEFAULT_FONT_NAME})",
    )
    parser.add_argument(
        "--color",
        type=_parse_color,
        default=DEFAULT_COLOR,
        metavar="COLOR",
        help="sRGB color as #rrggbb or r,g,b with channels 0-255 (default: #74c7ec)",
    )
    parser.add_argument(
        "--z",
        type=float,
        default=0.0,
        help="Z coordinate for the whole glyph (default: 0)",
    )
    parser.add_argument(
        "--x-bound",
        nargs=2,
        type=float,
        default=(-0.5, 0.5),
        metavar=("MIN", "MAX"),
        help="horizontal range for the glyph (default: -0.5 0.5)",
    )
    parser.add_argument(
        "--y-bound",
        nargs=2,
        type=float,
        default=(-0.5, 0.5),
        metavar=("MIN", "MAX"),
        help="vertical range for the glyph (default: -0.5 0.5)",
    )
    parser.add_argument(
        "--segment-len",
        type=float,
        default=10.0,
        metavar="UNITS",
        help="approximate flattened segment length in font units (default: 10)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        metavar="PATH",
        help="output JSON file (default: data/<font name>_<char>.json)",
    )
    args = parser.parse_args(argv)

    print_input = PrintInput(
        font_dir=args.font_dir,
        font_name=args.font_name,
        char=args.char,
        color=args.color,
    )
    print_settings = PrintSettings(
        z=args.z,
        x_bound=(args.x_bound[0], args.x_bound[1]),
        y_bound=(args.y_bound[0], args.y_bound[1]),
        segment_len=args.segment_len,
    )

    try:
        plot = build_plot(print_input, print_settings)
    except (OSError, TTLibError, ValueError) as exc:
        parser.exit(1, f"lightprinter-character: error: {exc}\n")

    output = args.output or Path(
        "data", f"{Path(args.font_name).stem}_{args.char}.json"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(plot.to_json() + "\n", encoding="utf-8")

    print(f"Wrote {plot.name!r} ({len(plot.segments)} segments) to {output}")


def _to_plot_point(
    x: float,
    y: float,
    settings: PrintSettings,
    units_per_em: int,
) -> tuple[float, float, float]:
    return (
        _map_to_bounds(x, settings.x_bound, units_per_em),
        _map_to_bounds(y, settings.y_bound, units_per_em),
        settings.z,
    )


def _map_to_bounds(
    value: float,
    bounds: tuple[float, float],
    units_per_em: int,
) -> float:
    minimum, maximum = bounds
    return minimum + value * (maximum - minimum) / units_per_em


def _parse_color(value: str) -> Color:
    text = value.strip()

    if text.startswith("#"):
        digits = text[1:]
        if len(digits) != 6:
            raise argparse.ArgumentTypeError("hex colors must look like #rrggbb")
        try:
            channels = tuple(int(digits[index : index + 2], 16) for index in (0, 2, 4))
        except ValueError:
            raise argparse.ArgumentTypeError(f"invalid hex color {value!r}") from None
    else:
        parts = text.replace(" ", "").split(",")
        if len(parts) != 3:
            raise argparse.ArgumentTypeError(
                "colors must be #rrggbb or r,g,b with three channels"
            )
        try:
            channels = tuple(int(part) for part in parts)
        except ValueError:
            raise argparse.ArgumentTypeError(f"invalid color {value!r}") from None

    if any(not 0 <= channel <= 255 for channel in channels):
        raise argparse.ArgumentTypeError("color channels must be between 0 and 255")

    red, green, blue = channels
    return (red / 255.0, green / 255.0, blue / 255.0)


if __name__ == "__main__":
    main()
