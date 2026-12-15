import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    from lightprinter.character import build_plot, PrintInput, PrintSettings
    from dataclasses import dataclass
    from pathlib import Path
    from simulator.plot import Segment, Color, Plot
    from simulator.render import render_plot

    return (
        Color,
        Path,
        Plot,
        PrintInput,
        PrintSettings,
        build_plot,
        dataclass,
        render_plot,
    )


@app.cell
def _(Color, Path, dataclass):
    @dataclass(frozen=True, slots=True)
    class MultiCharPrint():
        font_dir: str | Path
        font_name: str
        text: str
        color: Color
        z: float
        segment_len: float
        x_grid_bounds: tuple[float, float]
        y_grid_bounds: tuple[float, float]

    return (MultiCharPrint,)


@app.cell
def _(MultiCharPrint):
    multi_char_print = MultiCharPrint(
        font_dir="/home/kei/.local/share/fonts/y/",
        font_name="yuruka.ttf",
        text="ごす\nえみ",
        color=(236 / 255, 167 / 255, 1.),
        z=0,
        segment_len=15,
        x_grid_bounds=(-0.7, 0.7),
        y_grid_bounds=(-0.7, 0.7)
    )
    return (multi_char_print,)


@app.function
def individual_bounds(text, x_grid_bounds, y_grid_bounds, offset=0.05):
    # assume x and y are square
    lines = text.split('\n')
    n_lines = len(lines)
    max_line_chars = max([len(l) for l in lines])
    grid_n = max(n_lines, max_line_chars)

    def single_box_bounds(i, j, grid_n, x_grid_bounds, y_grid_bounds):
        x_em = (x_grid_bounds[1] - x_grid_bounds[0]) / grid_n
        y_em = (y_grid_bounds[1] - y_grid_bounds[0]) / grid_n
        return (
            (
                x_grid_bounds[0] + j * x_em + offset * x_em,
                x_grid_bounds[0] + (j + 1) * x_em - offset * x_em,
            ),
            (
                y_grid_bounds[1] - (i + 1) * y_em + offset * y_em,
                y_grid_bounds[1] - i * y_em - offset * y_em,
            )
        )
    
    result = []
    for i, line in enumerate(lines):
        for j, char in enumerate(line):
            bs = single_box_bounds(i, j, grid_n, x_grid_bounds, y_grid_bounds)
            result.append(
                {
                    "char": char,
                    "x_bounds": bs[0],
                    "y_bounds": bs[1]
                }
            )
    return result


@app.cell
def _(Plot, PrintInput, PrintSettings, build_plot, multi_char_print):
    all_bounds = individual_bounds(
        multi_char_print.text,
        multi_char_print.x_grid_bounds,
        multi_char_print.y_grid_bounds
    )

    final_segs = ()

    for char_bounds in all_bounds:
        segs = build_plot(
            PrintInput(
                font_dir=multi_char_print.font_dir,
                font_name=multi_char_print.font_name,
                char=char_bounds["char"],
                color=multi_char_print.color
            ),
            PrintSettings(
                z=multi_char_print.z,
                x_bound=char_bounds["x_bounds"],
                y_bound=char_bounds["y_bounds"],
                segment_len=multi_char_print.segment_len
            )
        ).segments
        final_segs += segs

    final_plot = Plot(
        name="".join(multi_char_print.text.split()),
        segments=final_segs
    )
    return (final_plot,)


@app.cell
def _(final_plot, render_plot):
    render_plot(
        final_plot,
        view="camera",
        show_axes=True
    )


@app.cell
def _(final_plot):
    len(final_plot.segments)


@app.cell
def _(final_plot, multi_char_print):
    output_file = multi_char_print.font_name.split(".")[0] + "_" + "".join(multi_char_print.text.split()) + ".json"
    with open("data/" + output_file, "w") as f:
        f.write(final_plot.to_json())


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
