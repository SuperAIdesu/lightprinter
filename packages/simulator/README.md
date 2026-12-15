# simulator

Render [Lightplotter](https://github.com/benhess02/glow-plotter-server/wiki/Light-Plotter-API-Documentation)
plot JSON as a matplotlib 3D simulation of the long-exposure image.

The simulator walks the plot commands in order and draws each `move` as a
straight line in the color active at that moment. Moves made while the LED is
off (before the first `set_color`, or after `set_color` with `0, 0, 0`) are not
drawn. Coordinates use the Lightplotter cube spanning -1 to 1 on each axis.

## Usage

From the repository root:

```sh
uv run --package simulator simulator data/xz_square.json                 # open a window
uv run --package simulator simulator data/xz_square.json -o square.png   # save an image
uv run --package simulator simulator data/xz_square.json --view camera --show-axes
```

`uv run --package simulator` installs the simulator's dependencies on demand.
Alternatively run `uv sync --all-packages` once, then use `uv run simulator ...`
and `python -m simulator ...`.

Options:

| Option | Description |
| --- | --- |
| `-o, --output PATH` | Save the rendering to a file instead of only showing it. |
| `--view 3d\|camera` | `3d` (default) gives an overview; `camera` looks straight down -Z. |
| `--show-axes` | Show axis labels, ticks and grid. |
| `--no-cube` | Hide the wireframe plotting cube. |
| `--no-title` | Hide the plot name. |
| `--line-width POINTS` | Width of the light trails (default `1.5`). |
| `--background COLOR` | Background color (default `black`). |
| `--dpi N` | Resolution when saving (default `200`). |
| `--show` | Also open a window when `--output` is used. |

## Python API

```python
from simulator import load_plot, render_plot, save_plot

plot = load_plot("data/xz_square.json")
save_plot(plot, "square.png", view="camera", line_width=2.0)

# Draw into an existing figure:
figure, ax = render_plot(plot)

# Convert back to Lightplotter JSON:
document = plot.to_dict()
text = plot.to_json()
```

Parsed plots are `Plot` objects containing immutable `Segment` objects, which
is also useful if you want to inspect the cursor path without rendering it.
`Plot.to_commands()`, `Plot.to_dict()` and `Plot.to_json()` reconstruct
Lightplotter commands from the recorded segments, so plots can be round-tripped
through the simulator's data model.
