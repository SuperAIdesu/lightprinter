import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    from fontTools.ttLib import TTFont
    from fontTools.pens.recordingPen import RecordingPen
    from fontPens.flattenPen import FlattenPen

    return FlattenPen, RecordingPen, TTFont


@app.cell
def _():
    from simulator.plot import Segment, Plot

    return Plot, Segment


@app.cell
def _(TTFont):
    font_dir = "/usr/share/fonts/adobe-source-han-sans/"
    font_name = "SourceHanSansJP-Normal.otf"

    font = TTFont(f"{font_dir}{font_name}")
    glyph_set = font.getGlyphSet()
    cmap = font.getBestCmap()
    return cmap, font, font_name, glyph_set


@app.cell
def _(font):
    upm = font["head"].unitsPerEm
    upm


@app.cell
def _(FlattenPen, RecordingPen, cmap, glyph_set):
    rec_pen = RecordingPen()
    flatten_pen = FlattenPen(
        rec_pen,
        approximateSegmentLength=5,
        segmentLines=False,
        filterDoubles=True
    )

    char = "A"
    glyph_name = cmap[ord(char)]
    glyph_set[glyph_name].draw(flatten_pen)
    return char, rec_pen


@app.cell
def _():
    color = (1.0, 0.0, 0.0)
    z = 0
    return color, z


@app.cell
def _(Plot, Segment, char, color, rec_pen, z):
    segments = []
    last_pt = None

    def resize_to_grid(
        val,
        min=-1,
        max=1,
        upm=1000
    ):
        return min + val * (max - min) / upm

    for operator, points in rec_pen.value:
        if operator == "moveTo":
            last_pt = points[0]
        elif operator == "lineTo":
            assert last_pt is not None
            segments.append(
                Segment(
                    start=(resize_to_grid(last_pt[0]), resize_to_grid(last_pt[1]), z),
                    end=(resize_to_grid(points[0][0]), resize_to_grid(points[0][1]), z),
                    color=color
                )
            )
            last_pt = points[0]
        elif operator in ("closePath", "endPath"):
            last_pt = None

    plot = Plot(
        name=char,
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
def _(char, font_name, plot):
    output_file = font_name.split(".")[0] + "_" + char + ".json"
    with open("data/" + output_file, "w") as f:
        f.write(plot.to_json())


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
