"""Drawing helpers for the deck: a plain theme, text, tables, pictures and the ornament."""

import re
from collections.abc import Collection, Sequence
from pathlib import Path
from typing import Any

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

FONT = "Arial"
IMAGES = Path(__file__).parent / "images"
INK, WHITE, GREY, RULE = "222222", "FFFFFF", "6B6B6B", "BFBFBF"
PAPER = "FBF7F0"  # warm off-white background
GREEN, ORANGE, RED = "0B6B60", "C8820F", "A63F2D"  # deep teal, ochre, terracotta


class Deck:
    def __init__(self) -> None:
        self.file = Presentation()
        self.file.slide_width, self.file.slide_height = Inches(13.333), Inches(7.5)
        self.notes: list[tuple[str, str]] = []
        master = self.file.slide_master
        theme = master.part.part_related_by(RT.THEME)
        xml = theme.blob.decode("utf-8")
        xml = re.sub(r'(<a:(?:major|minor)Font>\s*<a:latin typeface=")[^"]*', rf"\g<1>{FONT}", xml)
        theme._blob = xml.encode("utf-8")
        master.background.fill.solid()
        master.background.fill.fore_color.rgb = RGBColor.from_string(PAPER)
        for layout in list(master.slide_layouts):
            if layout.name != "Title Only":
                master.slide_layouts.remove(layout)
        self.layout = master.slide_layouts[0]
        style = master.element.find(qn("p:txStyles")).find(qn("p:titleStyle")).find(qn("a:lvl1pPr"))
        style.set("algn", "l")
        style.find(qn("a:defRPr")).set("sz", "3200")
        style.find(qn("a:defRPr")).set("b", "1")
        for owner in (master, self.layout):
            for holder in list(owner.placeholders):
                kind = str(holder.placeholder_format.type)
                if "TITLE" in kind:
                    place(holder, 0.7, 0.4, 11.9, 0.9)
                    margins(holder.text_frame)
                    holder.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
                elif "SLIDE_NUMBER" in kind:
                    place(holder, 11.6, 6.95, 1.0, 0.35)
                elif owner is self.layout:
                    holder.element.getparent().remove(holder.element)

    def slide(self, title: str, notes: str, number: bool = True, technical: bool = False) -> Any:
        slide = self.file.slides.add_slide(self.layout)
        slide.shapes.title.text = title
        self.notes.append((title, notes.strip()))
        slide.notes_slide.notes_text_frame.text = notes.strip()
        if number:
            holder = next(
                h
                for h in self.layout.placeholders
                if "SLIDE_NUMBER" in str(h.placeholder_format.type)
            )
            element = holder.element
            slide.shapes._spTree.append(
                etree.fromstring(etree.tostring(element), element.getroottree().parser)
            )
        if technical:
            text(
                slide,
                10.6,
                0.2,
                2.0,
                0.3,
                "Technical",
                16,
                color=GREEN,
                bold=True,
                align=PP_ALIGN.RIGHT,
            )
        return slide


def place(shape: Any, x: float, y: float, w: float, h: float) -> None:
    shape.left, shape.top, shape.width, shape.height = (Inches(v) for v in (x, y, w, h))


def margins(frame: Any) -> None:
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.word_wrap = True


Item = str | tuple[str, dict[str, Any]]


def text(
    slide: Any, x: float, y: float, w: float, h: float, content: str | Sequence[Item], size: float,
    color: str = INK, bold: bool = False, bullets: bool = False, gap: float = 0, align: Any = None,
) -> Any:  # fmt: skip
    """One paragraph per item. (text, options) overrides size, color, bold or bullets."""
    frame = slide.shapes.add_textbox(*(Inches(v) for v in (x, y, w, h))).text_frame
    margins(frame)
    for k, item in enumerate([content] if isinstance(content, str) else content):
        words, own = item if isinstance(item, tuple) else (item, {})
        paragraph = frame.paragraphs[0] if k == 0 else frame.add_paragraph()
        paragraph.space_after = Pt(own.get("gap", gap))
        if align is not None:
            paragraph.alignment = align
        if own.get("bullets", bullets):
            properties = paragraph._p.get_or_add_pPr()
            properties.set("marL", "285750")
            properties.set("indent", "-285750")
            etree.SubElement(properties, qn("a:buFont")).set("typeface", "Arial")
            etree.SubElement(properties, qn("a:buChar")).set("char", "•")
        for n, part in enumerate(re.split(r"\^\{(.+?)\}", words)):  # 10^{385} -> superscript
            if not part:
                continue
            run = paragraph.add_run()
            run.text = part
            run.font.size = Pt(own.get("size", size))
            run.font.bold = own.get("bold", bold)
            run.font.color.rgb = RGBColor.from_string(own.get("color", color))
            if "font" in own:
                run.font.name = own["font"]
            if n % 2:
                run._r.get_or_add_rPr().set("baseline", "30000")
    return frame


def picture(
    slide: Any, path: Path, alt: str, x: float, y: float, w: float, h: float | None = None,
    frame: bool = False,
) -> float:  # fmt: skip
    """A picture of width w. With h it is cropped to fill w by h. Returns the height."""
    shape = slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))
    shape._element.nvPicPr.cNvPr.set("descr", alt)
    if h is not None:
        with Image.open(path) as image:
            ratio = image.width / image.height
        if ratio > w / h:
            shape.crop_left = shape.crop_right = (1 - w / h / ratio) / 2
        else:
            shape.crop_top = shape.crop_bottom = (1 - ratio * h / w) / 2
        place(shape, x, y, w, h)
    if frame:
        shape.line.color.rgb = RGBColor.from_string(RULE)
    return float(shape.height / Inches(1))


def part_of(path: Path, box: tuple[int, int, int, int]) -> Path:
    """A part of a screenshot (left, top, right, bottom in pixels), saved with the images."""
    target = IMAGES / f"{path.stem}_part.png"
    with Image.open(path) as image:
        image.crop(box).save(target)
    return target


def speaker(slide: Any, name: str) -> None:
    """Who presents the slide, top right; left of the Technical label if the slide has one."""
    labels = (s.text_frame.text for s in slide.shapes if s.has_text_frame)
    right = 11.15 if "Technical" in labels else 12.6
    text(slide, right - 4.0, 0.2, 4.0, 0.3, name, 16, color=GREY, bold=True, align=PP_ALIGN.RIGHT)


def _flat(shape: Any, fill: str) -> Any:
    shape.shadow.inherit = False
    shape.line.fill.background()
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(fill)
    return shape


def ornament(slide: Any, y: float) -> None:
    """A flat band of diamonds for the first and the last slide."""
    step = 13.333 / 18
    for k in range(18):
        for size, fill in ((0.62, (GREEN, ORANGE, RED)[k % 3]), (0.3, PAPER), (0.14, GREEN)):
            corner = (Inches((k + 0.5) * step - size / 2), Inches(y + 0.31 - size / 2))
            shape = slide.shapes.add_shape(MSO_SHAPE.DIAMOND, *corner, Inches(size), Inches(size))
            _flat(shape, fill).name = "Ornament"


def table(
    slide: Any,
    x: float,
    y: float,
    widths: Sequence[float],
    rows: Sequence[Sequence[str]],
    size: float = 16,
    height: float = 0.5,
    numbers_from: int = 99,
    bold: Collection[tuple[int, int]] = (),
) -> None:
    """An ordinary table with a grid. Columns from numbers_from on are centred."""
    corner = (Inches(v) for v in (x, y, sum(widths), height * len(rows)))
    grid = slide.shapes.add_table(len(rows), len(widths), *corner).table
    properties = grid._tbl.tblPr
    properties.set("firstRow", "1")
    properties.set("bandRow", "0")
    properties.find(qn("a:tableStyleId")).text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # plain
    for c, w in enumerate(widths):
        grid.columns[c].width = Inches(w)
    for r, row in enumerate(rows):
        grid.rows[r].height = Inches(height)
        for c, value in enumerate(row):
            cell = grid.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(0.1)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            paragraph = cell.text_frame.paragraphs[0]
            paragraph.alignment = PP_ALIGN.CENTER if c >= numbers_from else PP_ALIGN.LEFT
            run = paragraph.add_run()
            run.text = value
            run.font.size = Pt(size)
            run.font.bold = r == 0 or (r, c) in bold
            run.font.color.rgb = RGBColor.from_string(WHITE if r == 0 else INK)
            if r == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor.from_string(GREEN)
            for k, side in enumerate(("lnL", "lnR", "lnT", "lnB")):
                border = etree.Element(qn(f"a:{side}"), w="9525")
                paint = etree.SubElement(border, qn("a:solidFill"))
                etree.SubElement(paint, qn("a:srgbClr")).set("val", RULE)
                cell._tc.get_or_add_tcPr().insert(k, border)


def best_cells(
    rows: Sequence[Sequence[str]], lines: Collection[int], columns: range, lowest: bool = False
) -> set[tuple[int, int]]:
    """The cells with the best value of each line, compared as printed, so ties are all marked."""
    best = set()
    for r in lines:
        found = {c: re.match(r"[\d,.]+", rows[r][c]) for c in columns}
        values = {c: float(m[0].replace(",", "")) for c, m in found.items() if m}
        top = min(values.values()) if lowest else max(values.values())
        best |= {(r, c) for c, v in values.items() if v == top}
    return best
