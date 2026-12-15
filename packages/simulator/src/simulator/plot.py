"""Parse Lightplotter plot documents into colored 3D segments.

The Lightplotter API describes a plot as an ordered list of ``move`` and
``set_color`` commands over the coordinate cube spanning -1 to 1 on every
axis. Parsing a document follows those commands in order and records the
straight line the cursor draws with the color that is active at the time.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

Point = tuple[float, float, float]
Color = tuple[float, float, float]

#: The LED starts off, so moves made before the first ``set_color`` leave no
#: visible trail. A color of pure black also turns the LED off.
OFF: Color = (0.0, 0.0, 0.0)

#: The cursor's assumed starting position.
ORIGIN: Point = (0.0, 0.0, 0.0)


class PlotFormatError(ValueError):
    """Raised when a plot document does not match the Lightplotter API."""


@dataclass(frozen=True, slots=True)
class Segment:
    """A straight cursor move drawn in a single color."""

    start: Point
    end: Point
    color: Color


@dataclass(frozen=True, slots=True)
class Plot:
    """A parsed Lightplotter plot."""

    name: str
    segments: tuple[Segment, ...]

    @property
    def extent(self) -> float:
        """Largest absolute coordinate, at least 1 to cover the plot cube."""

        coordinates = [
            abs(value)
            for segment in self.segments
            for point in (segment.start, segment.end)
            for value in point
        ]
        return max(1.0, *coordinates)

    def to_commands(self) -> list[dict[str, Any]]:
        """Return the plot as Lightplotter ``move`` / ``set_color`` commands.

        Commands are reconstructed from the recorded segments, starting at
        :data:`ORIGIN` with the LED :data:`OFF`. When a segment does not start
        at the cursor's current position, the LED is turned off for the
        repositioning move so no unintended trail is drawn.
        """

        commands: list[dict[str, Any]] = []
        position = ORIGIN
        color = OFF

        for segment in self.segments:
            if segment.start != position:
                if color != OFF:
                    commands.append(_color_command(OFF))
                    color = OFF
                commands.append(_point_command(segment.start))
                position = segment.start

            if segment.color != color:
                commands.append(_color_command(segment.color))
                color = segment.color

            commands.append(_point_command(segment.end))
            position = segment.end

        return commands

    def to_dict(self) -> dict[str, Any]:
        """Return the plot as a Lightplotter JSON-compatible dictionary."""

        return {"name": self.name, "commands": self.to_commands()}

    def to_json(self, *, indent: int | None = 2) -> str:
        """Return the plot as Lightplotter JSON text."""

        return json.dumps(self.to_dict(), indent=indent)


def parse_plot(document: str | bytes | bytearray | Mapping[str, Any]) -> Plot:
    """Parse a decoded JSON document (or its raw text) into a :class:`Plot`.

    Raises:
        PlotFormatError: If the document is not a valid Lightplotter plot.
    """

    if isinstance(document, (str, bytes, bytearray)):
        try:
            document = json.loads(document)
        except json.JSONDecodeError as exc:
            raise PlotFormatError(f"invalid JSON: {exc}") from exc

    if not isinstance(document, Mapping):
        raise PlotFormatError("plot document must be a JSON object")

    name = document.get("name", "Untitled plot")
    if not isinstance(name, str):
        raise PlotFormatError("'name' must be a string")

    commands = document.get("commands")
    if not isinstance(commands, list):
        raise PlotFormatError("'commands' must be a list")

    segments: list[Segment] = []
    position = ORIGIN
    color = OFF

    for index, command in enumerate(commands):
        where = f"command {index}"
        if not isinstance(command, Mapping):
            raise PlotFormatError(f"{where} must be an object")

        op = command.get("op")

        if op == "move":
            target = (
                _number(command.get("x"), f"{where} field 'x'"),
                _number(command.get("y"), f"{where} field 'y'"),
                _number(command.get("z"), f"{where} field 'z'"),
            )
            if color != OFF and target != position:
                segments.append(Segment(position, target, color))
            position = target

        elif op == "set_color":
            color = (
                _channel(command.get("r"), f"{where} field 'r'"),
                _channel(command.get("g"), f"{where} field 'g'"),
                _channel(command.get("b"), f"{where} field 'b'"),
            )

        elif op is None:
            raise PlotFormatError(f"{where} is missing 'op'")

        else:
            raise PlotFormatError(f"{where} has unknown op {op!r}")

    return Plot(name=name, segments=tuple(segments))


def load_plot(path: str | Path) -> Plot:
    """Read and parse a Lightplotter JSON file."""

    return parse_plot(Path(path).read_text(encoding="utf-8"))


def _point_command(point: Point) -> dict[str, Any]:
    x, y, z = point
    return {"op": "move", "x": x, "y": y, "z": z}


def _color_command(color: Color) -> dict[str, Any]:
    red, green, blue = color
    return {
        "op": "set_color",
        "r": _srgb_channel(red),
        "g": _srgb_channel(green),
        "b": _srgb_channel(blue),
    }


def _srgb_channel(value: float) -> int:
    return max(0, min(255, round(value * 255.0)))


def _number(value: Any, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PlotFormatError(f"{where} must be a number")
    return float(value)


def _channel(value: Any, where: str) -> float:
    number = _number(value, where)
    if not 0 <= number <= 255:
        raise PlotFormatError(f"{where} must be between 0 and 255")
    return number / 255.0
