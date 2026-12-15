import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    from fontTools.ttLib import TTFont
    from fontTools.pens.recordingPen import RecordingPen
    from fontPens.flattenPen import FlattenPen

    from dataclasses import dataclass

    return FlattenPen, RecordingPen, TTFont, dataclass


@app.cell
def _():
    from simulator.plot import Segment, Plot

    return Plot, Segment


@app.cell
def _(dataclass):
    @dataclass(frozen=True, slots=True)
    class PrintInput:
        font_dir: str
        font_name: str
        char: str
        color: tuple[float, float, float]

    @dataclass(frozen=True, slots=True)
    class PrintSettings:
        z: float
        x_bound: tuple[float, float]
        y_bound: tuple[float, float]
        segment_len: float

    return PrintInput, PrintSettings


@app.cell
def _(PrintInput, PrintSettings):
    print_input = PrintInput(
        font_dir="/usr/share/fonts/adobe-source-han-sans/",
        font_name="SourceHanSansJP-Normal.otf",
        char="あ",
        color=(116 / 255, 199 / 255, 236 / 255)
    )

    print_settings = PrintSettings(
        z=0,
        x_bound=(-0.5, 0.5),
        y_bound=(-0.5, 0.5),
        segment_len=10
    )
    return print_input, print_settings


@app.cell
def _(TTFont, print_input):
    font = TTFont(f"{print_input.font_dir}{print_input.font_name}")
    glyph_set = font.getGlyphSet()
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    return cmap, glyph_set, upm


@app.cell
def _(FlattenPen, RecordingPen, cmap, glyph_set, print_input, print_settings):
    rec_pen = RecordingPen()
    flatten_pen = FlattenPen(
        rec_pen,
        approximateSegmentLength=print_settings.segment_len,
        segmentLines=False,
        filterDoubles=True
    )

    glyph_name = cmap[ord(print_input.char)]
    glyph_set[glyph_name].draw(flatten_pen)
    return (rec_pen,)


@app.cell
def _(Plot, Segment, print_input, print_settings, rec_pen, upm):
    segments = []
    last_pt = None

    def resize_to_grid(
        val,
        min=-1,
        max=1,
        upm=1000
    ):
        return min + val * (max - min) / upm

    _resize = lambda pt, bounds: resize_to_grid(pt, bounds[0], bounds[1], upm)

    for operator, points in rec_pen.value:
        if operator == "moveTo":
            last_pt = points[0]
        elif operator == "lineTo":
            assert last_pt is not None
            segments.append(
                Segment(
                    start=(_resize(last_pt[0], print_settings.x_bound), _resize(last_pt[1], print_settings.y_bound), print_settings.z),
                    end=(_resize(points[0][0], print_settings.x_bound), _resize(points[0][1], print_settings.y_bound), print_settings.z),
                    color=print_input.color
                )
            )
            last_pt = points[0]
        elif operator in ("closePath", "endPath"):
            last_pt = None

    plot = Plot(
        name=print_input.char,
        segments=tuple(segments)
    )
    return (plot,)


@app.cell
def _():
    from simulator.render import render_plot

    return (render_plot,)


@app.cell
def _(plot, render_plot):
    render_plot(
        plot,
        view="camera",
        show_axes=True
    )


@app.cell
def _(plot, print_input):
    output_file = print_input.font_name.split(".")[0] + "_" + print_input.char + ".json"
    with open("data/" + output_file, "w") as f:
        f.write(plot.to_json())


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
