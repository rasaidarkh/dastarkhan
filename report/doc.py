"""A small document: the same blocks are written as Markdown and as Word."""

import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "Calibri"
INK, ACCENT, MUTED = RGBColor(0x2B, 0x2B, 0x2B), RGBColor(0x0B, 0x5A, 0x52), RGBColor(90, 90, 90)
WIDTH_CM = 17.0  # text width on A4 with 2 cm margins


class Report:
    def __init__(self, title: str, subtitle: str, authors: str) -> None:
        self.md = [f"# {title}", "", subtitle, "", authors, ""]
        self.word = Document()
        self._styles()
        self.tables = self.figures = 0
        self.word.add_paragraph(title, style="Title")
        self._plain(subtitle, 12, MUTED, after=2)
        self._plain(authors, 11, MUTED, after=8)

    def _styles(self) -> None:
        section = self.word.sections[0]
        section.page_width, section.page_height = Cm(21), Cm(29.7)
        section.left_margin = section.right_margin = Cm(2)
        section.top_margin = section.bottom_margin = Cm(2)
        styles = self.word.styles
        for name, size, before, after, color in (
            ("Normal", 11, 0, 5, INK),
            ("Title", 20, 0, 2, ACCENT),
            ("Heading 1", 14, 10, 3, ACCENT),
            ("Heading 2", 11.5, 6, 2, INK),
            ("Caption", 9.5, 2, 8, MUTED),
            ("List Bullet", 11, 0, 2, INK),
        ):
            style = styles[name]
            style.font.name, style.font.size = FONT, Pt(size)
            style.font.color.rgb = color
            fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
            for key in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                fonts.set(qn(key), FONT)
            for key in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
                fonts.attrib.pop(qn(key), None)
            style.paragraph_format.space_before = Pt(before)
            style.paragraph_format.space_after = Pt(after)
            style.paragraph_format.line_spacing = 1.05
            if name.startswith(("Heading", "Title")):
                style.font.bold = True
                style.paragraph_format.keep_with_next = True
            if name == "Caption":
                style.font.bold = False
        border = styles["Title"].element.pPr.find(qn("w:pBdr"))
        if border is not None:
            styles["Title"].element.pPr.remove(border)
        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = footer.add_run()
        for kind, content in (("begin", None), (None, "PAGE"), ("end", None)):
            if kind is None:
                node = OxmlElement("w:instrText")
                node.text = content
            else:
                node = OxmlElement("w:fldChar")
                node.set(qn("w:fldCharType"), kind)
            run._r.append(node)

    def _plain(self, content: str, size: float, color: Any, after: float) -> None:
        paragraph = self.word.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(after)
        run = paragraph.add_run(content)
        run.font.size, run.font.color.rgb = Pt(size), color

    def _runs(self, paragraph: Any, content: str) -> None:
        """**bold**, *italic* and `code` are supported."""
        for part in re.split(r"(\*\*.+?\*\*|\*.+?\*|`.+?`)", content):
            if part.startswith("**"):
                paragraph.add_run(part[2:-2]).bold = True
            elif part.startswith("*"):
                paragraph.add_run(part[1:-1]).italic = True
            elif part.startswith("`"):
                run = paragraph.add_run(part[1:-1])
                run.font.name, run.font.size = "Consolas", Pt(9.5)
            elif part:
                paragraph.add_run(part)

    def heading(self, content: str, level: int = 1) -> None:
        self.md += [f"{'#' * (level + 1)} {content}", ""]
        self.word.add_heading(content, level)

    def text(self, content: str) -> None:
        content = " ".join(content.split())
        self.md += [content, ""]
        self._runs(self.word.add_paragraph(), content)

    def bullets(self, items: Sequence[str]) -> None:
        self.md += [f"- {' '.join(i.split())}" for i in items] + [""]
        for item in items:
            self._runs(self.word.add_paragraph(style="List Bullet"), " ".join(item.split()))

    def references(self, items: Sequence[str]) -> None:
        for k, item in enumerate(items, start=1):
            self.md += [f"[{k}] {item}", ""]
            paragraph = self.word.add_paragraph()
            form = paragraph.paragraph_format
            form.left_indent, form.first_line_indent, form.space_after = Cm(0.7), Cm(-0.7), Pt(2)
            run = paragraph.add_run(f"[{k}] {item}")
            run.font.size = Pt(9.5)

    def table(
        self,
        caption: str,
        rows: Sequence[Sequence[str]],
        widths: Sequence[float],
        numbers_from: int,
        may_break: bool = False,
    ) -> None:
        """First row is the header. Widths are relative. Columns from numbers_from align right.

        A long table that may break continues on the next page under a repeated header.
        """
        self.tables += 1
        self.md += [f"**Table {self.tables}.** {caption}", ""]
        self.md += ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * len(rows[0])]
        self.md += ["| " + " | ".join(r) + " |" for r in rows[1:]] + [""]
        title = self.word.add_paragraph(style="Caption")
        title.paragraph_format.keep_with_next = True
        title.paragraph_format.space_before, title.paragraph_format.space_after = Pt(4), Pt(3)
        title.add_run(f"Table {self.tables}. ").bold = True
        title.add_run(caption)
        grid = self.word.add_table(len(rows), len(rows[0]))
        grid.alignment, grid.autofit = WD_TABLE_ALIGNMENT.CENTER, False
        unit = WIDTH_CM / sum(widths)
        for r, row in enumerate(rows):
            properties = grid.rows[r]._tr.get_or_add_trPr()
            properties.append(OxmlElement("w:cantSplit"))
            if r == 0:
                properties.append(OxmlElement("w:tblHeader"))
            for c, value in enumerate(row):
                cell = grid.cell(r, c)
                cell.width = Cm(widths[c] * unit)
                paragraph = cell.paragraphs[0]
                paragraph.paragraph_format.space_after = Pt(1)
                paragraph.paragraph_format.space_before = Pt(1)
                paragraph.paragraph_format.keep_with_next = not may_break and r < len(rows) - 1
                if c >= numbers_from:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                self._runs(paragraph, value)
                for run in paragraph.runs:
                    run.font.size = Pt(9.5)
                    run.bold = True if r == 0 else run.bold
                self._rule(cell, "8" if r in (0, len(rows) - 1) else "2")
        for c, w in enumerate(widths):
            grid.columns[c].width = Cm(w * unit)
        self._gap(4)

    @staticmethod
    def _rule(cell: Any, size: str) -> None:
        borders = OxmlElement("w:tcBorders")
        line = OxmlElement("w:bottom")
        for key, value in (("val", "single"), ("sz", size), ("color", "7A7A7A")):
            line.set(qn(f"w:{key}"), value)
        borders.append(line)
        cell._tc.get_or_add_tcPr().append(borders)

    def _gap(self, points: float) -> None:
        paragraph = self.word.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = Pt(points)

    def figure(self, path: Path, caption: str, width_cm: float, alt: str) -> None:
        self.figures += 1
        self.md += [f"![{alt}](../figures/{path.name})", ""]
        self.md += [f"**Figure {self.figures}.** {caption}", ""]
        paragraph = self.word.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.keep_with_next = True
        paragraph.paragraph_format.space_after = Pt(0)
        shape = paragraph.add_run().add_picture(str(path), width=Cm(width_cm))
        shape._inline.docPr.set("descr", alt)
        title = self.word.add_paragraph(style="Caption")
        title.add_run(f"Figure {self.figures}. ").bold = True
        title.add_run(caption)

    def save(self, folder: Path, name: str = "report") -> Path:
        (folder / f"{name}.md").write_text("\n".join(self.md), encoding="utf-8", newline="\n")
        properties = self.word.core_properties
        properties.title, properties.author = self.md[0].removeprefix("# "), "Team Dastarkhan"
        # The template of python-docx leaves out this attribute, which the file format requires.
        self.word.settings.element.find(qn("w:zoom")).set(qn("w:percent"), "100")
        target = folder / f"{name}.docx"
        self.word.save(str(target))
        return target
