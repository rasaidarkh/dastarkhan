"""Charts of the deck as native Excel charts: right click, Edit data opens the numbers in Excel."""

from collections.abc import Mapping, Sequence
from typing import Any

from lxml import etree
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import (
    XL_CHART_TYPE,
    XL_LABEL_POSITION,
    XL_LEGEND_POSITION,
    XL_MARKER_STYLE,
    XL_TICK_LABEL_POSITION,
    XL_TICK_MARK,
)
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from experiments.facts import (
    RULE_SETS,
    Summary,
    field_shares,
    option_gap,
    response_shares,
    rule_set_table,
)

TEXT, GRID = "595959", "D9D9D9"  # Excel's own greys
TEAL, OCHRE, TERRACOTTA = "0B6B60", "C8820F", "A63F2D"
M = XL_MARKER_STYLE
METHODS = {  # label, colour, marker
    "cpsat": ("Exact", TEAL, M.SQUARE),
    "sa": ("Annealing", OCHRE, M.CIRCLE),
    "tabu": ("Tabu", TERRACOTTA, M.TRIANGLE),
    "manual_rule": ("Manual rule", "404040", M.X),
    "greedy": ("Greedy", "7F7F7F", M.DIAMOND),
    "random": ("Random", "BFBFBF", M.DASH),
}
Place = tuple[float, float, float, float]
Series = Mapping[str, tuple[Sequence[float | None], str, Any]]


def _rgb(target: Any, color: str) -> None:
    target.rgb = RGBColor.from_string(color)


def _font(font: Any, size: float, color: str = TEXT) -> None:
    font.size, font.bold, font.name = Pt(size), False, "Calibri"
    _rgb(font.color, color)


def _chart(
    slide: Any, kind: Any, place: Place, title: str, categories: Sequence[str], series: Series,
    form: str, x_title: str = "",
) -> Any:  # fmt: skip
    """A chart with the usual Excel look: title on top, legend below, grey grid, white area."""
    data = CategoryChartData(number_format="0.0")
    data.categories = list(categories)
    for label, (values, *_) in series.items():
        data.add_series(label, list(values))
    chart = slide.shapes.add_chart(kind, *(Inches(v) for v in place), data).chart
    chart.has_title = True
    chart.chart_title.include_in_layout = False
    chart.chart_title.text_frame.text = title
    _font(chart.chart_title.text_frame.paragraphs[0].runs[0].font, 18)
    chart.has_legend = len(series) > 1
    if chart.has_legend:
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False
        _font(chart.legend.font, 14)
    for axis in (chart.category_axis, chart.value_axis):
        _font(axis.tick_labels.font, 14)
        axis.major_tick_mark = XL_TICK_MARK.NONE
        axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
        _rgb(axis.format.line.color, GRID)
    chart.value_axis.format.line.fill.background()
    _rgb(chart.value_axis.major_gridlines.format.line.color, GRID)
    chart.value_axis.tick_labels.number_format = form
    chart.value_axis.tick_labels.number_format_is_linked = False
    if x_title:
        frame = chart.category_axis.axis_title.text_frame
        frame.text = x_title
        _font(frame.paragraphs[0].runs[0].font, 14)
    _area(chart)
    return chart


def _area(chart: Any) -> None:
    """White chart area with a thin grey border, as in a chart pasted from Excel."""
    space = chart._chartSpace
    area = etree.Element(qn("c:spPr"))
    fill = etree.SubElement(area, qn("a:solidFill"))
    etree.SubElement(fill, qn("a:srgbClr")).set("val", "FFFFFF")
    border = etree.SubElement(etree.SubElement(area, qn("a:ln"), w="9525"), qn("a:solidFill"))
    etree.SubElement(border, qn("a:srgbClr")).set("val", GRID)
    space.find(qn("c:chart")).addnext(area)
    for old in space.findall(qn("c:roundedCorners")):
        space.remove(old)
    corners = etree.Element(qn("c:roundedCorners"), val="0")  # without it the corners are round
    before = space.find(qn("c:date1904"))
    if before is None:
        space.insert(0, corners)
    else:
        before.addnext(corners)


def _columns(
    slide: Any, place: Place, title: str, categories: Sequence[str], series: Series, top: float,
    gap: int = 80,
) -> Any:  # fmt: skip
    kind = XL_CHART_TYPE.COLUMN_CLUSTERED
    chart = _chart(slide, kind, place, title, categories, series, '0"%"')
    chart.value_axis.minimum_scale, chart.value_axis.maximum_scale = 0, top
    plot = chart.plots[0]
    plot.gap_width = gap
    plot.has_data_labels = True
    labels = plot.data_labels
    labels.number_format, labels.number_format_is_linked = '0"%"', False
    labels.position = XL_LABEL_POSITION.OUTSIDE_END
    _font(labels.font, 16, "404040")
    for drawn, (_, color, _) in zip(plot.series, series.values(), strict=True):
        drawn.format.fill.solid()
        _rgb(drawn.format.fill.fore_color, color)
    return chart


def _lines(
    slide: Any, place: Place, title: str, categories: Sequence[str], series: Series, form: str,
    scale: tuple[float, float], x_title: str,
) -> Any:  # fmt: skip
    kind = XL_CHART_TYPE.LINE_MARKERS
    chart = _chart(slide, kind, place, title, categories, series, form, x_title)
    chart.value_axis.minimum_scale, chart.value_axis.maximum_scale = scale
    for drawn, (_, color, marker) in zip(chart.plots[0].series, series.values(), strict=True):
        drawn.smooth = False
        drawn.format.line.width = Pt(2.25)
        _rgb(drawn.format.line.color, color)
        drawn.marker.style, drawn.marker.size = marker, 8
        _rgb(drawn.marker.format.line.color, color)
        if marker == M.X:  # a filled cross would look like a square
            drawn.marker.format.fill.background()
        else:
            drawn.marker.format.fill.solid()
            _rgb(drawn.marker.format.fill.fore_color, color)
    return chart


def gap_by_option(slide: Any, place: Place) -> None:
    gap = option_gap("event", 100)
    names = {"none": "Plain model", "hint": "Starting hint", "symmetry": "Symmetry breaking",
             "cuts": "Our extra rule"}  # fmt: skip
    series = {"Gap": ([gap[k] for k in names], TEAL, None)}
    title = "Gap after 60 seconds, toi with 100 guests"
    _columns(slide, place, title, list(names.values()), series, 600)


def quality(slide: Any, facts: Summary, place: Place) -> None:
    sizes = facts.sizes("event")
    series = {
        label: (facts.line("event", m, "share_of_best_mean", 100), color, marker)
        for m, (label, color, marker) in METHODS.items()
    }
    _lines(slide, place, "Quality, % of the best known plan", [str(n) for n in sizes], series,
           '0"%"', (40, 100), "Guests")  # fmt: skip


def seconds(slide: Any, facts: Summary, place: Place) -> None:
    sizes = facts.sizes("event")
    series = {}
    for m in ("cpsat", "sa", "tabu"):
        label, color, marker = METHODS[m]
        series[label] = (facts.line("event", m, "runtime_s_mean", 1), color, marker)
    # the decimals are written out, because Excel would print them in the local style
    form = '[<0.05]"0.01";[<0.5]"0.1";0'
    chart = _lines(slide, place, "Time, seconds (log scale)", [str(n) for n in sizes], series,
                   form, (0.01, 100), "Guests")  # fmt: skip
    base = etree.Element(qn("c:logBase"))
    base.set("val", "10")
    chart.value_axis._element.find(qn("c:scaling")).insert(0, base)


def questions(slide: Any, place: Place) -> None:
    labels = ["Household", "+ family side", "+ age", "+ language", "+ wishes"]
    series = {"Quality": (list(field_shares().values()), TEAL, None)}
    chart = _columns(slide, place, "Quality when the form has more questions", labels, series, 120)
    chart.value_axis.tick_labels.number_format = '[>100]"";0"%"'  # room for the labels only


def silent_guests(slide: Any, place: Place) -> None:
    known, unknown = response_shares(True), response_shares(False)
    rates = sorted(known, reverse=True)
    series = {
        "Organizer knows the family side": ([known[r] for r in rates], TEAL, M.SQUARE),
        "Family side unknown": ([unknown[r] for r in rates], TERRACOTTA, M.TRIANGLE),
    }
    chart = _lines(slide, place, "Quality when guests do not answer",
                   [f"{1 - r:.0%}" for r in rates], series, '0"%"', (80, 100),
                   "Guests without an answer")  # fmt: skip
    chart.value_axis.major_unit = 5


def rule_sets(slide: Any, place: Place, n: int) -> None:
    table = rule_set_table(n)
    methods = (("manual_rule", "Manual rule", "A6A6A6"), ("cpsat", "Exact", TEAL),
               ("sa", "Annealing", OCHRE))  # fmt: skip
    series = {
        label: ([float(table.loc[rules, m]) for rules in RULE_SETS], color, None)
        for m, label, color in methods
    }
    title = f"Quality, % of the best known plan, {n} guests"
    names = ["Classic", "In-laws mixed", "Everybody meets"]
    chart = _columns(slide, place, title, names, series, 120, gap=60)
    chart.value_axis.tick_labels.number_format = '[>100]"";0"%"'  # room for the labels only
    _font(chart.plots[0].data_labels.font, 14, "404040")


def conference(slide: Any, facts: Summary, place: Place) -> None:
    sizes = facts.sizes("conference")
    series = {
        label: (facts.line("conference", m, "mean_satisfaction_mean", 100), color, None)
        for m, label, color in (("manual_rule", "Usual rule", "A6A6A6"), ("sa", "Our plan", TEAL))
    }
    title = "How well people at a table match, % of the best"
    _columns(slide, place, title, [f"{n} people" for n in sizes], series, 100, gap=60)
