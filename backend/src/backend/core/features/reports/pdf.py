"""A small flowing-layout PDF writer on matplotlib's PDF backend (no pyplot, so it is safe in worker threads).

``PdfDocument`` places headings, wrapped paragraphs, key/value lists, tables and charts top to bottom on A4 pages and
starts a new page when one is full. ``bytes()`` returns the finished file.
"""

from __future__ import annotations

import io
import textwrap
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from typing import Any, Protocol, cast

from matplotlib.axes import Axes
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure

PAGE_W, PAGE_H = 8.27, 11.69  # A4 in inches
MARGIN = 0.75
POINTS_PER_INCH = 72
LINE_SPACING = 1.45
CHAR_WIDTH = 0.52  # average glyph width as a share of the font size (DejaVu Sans)
BODY, SMALL, HEADING, TITLE = 9.5, 8.0, 12.0, 17.0
MUTED = "#5f6368"
RULE = "#d0d3d8"
MAX_CELL_CHARS = 40


class _Pages(Protocol):
    """The part of matplotlib's ``PdfPages`` used here (the class itself carries no type annotations)."""

    def savefig(self, figure: Figure) -> None: ...

    def close(self) -> None: ...


class PdfDocument:
    """Builds a PDF of A4 pages; content flows down and onto new pages."""

    def __init__(self, title: str, subject: str = "") -> None:
        self.title = title
        self._buffer = io.BytesIO()
        self._pdf = cast(
            _Pages, PdfPages(self._buffer, metadata={"Title": title, "Subject": subject, "Creator": "Modelwright"})
        )
        self.figure = Figure(figsize=(PAGE_W, PAGE_H))
        self._y = MARGIN  # inches from the top of the page
        self._pages = 1
        self._footer()

    # --- layout -----------------------------------------------------------------------------------------------------

    def _new_page(self) -> None:
        self._pdf.savefig(self.figure)
        self.figure = Figure(figsize=(PAGE_W, PAGE_H))
        self._pages += 1
        self._y = MARGIN
        self._footer()

    def _footer(self) -> None:
        self.figure.text(
            1 - MARGIN / PAGE_W,
            MARGIN / 2 / PAGE_H,
            f"{self.title} · page {self._pages}",
            ha="right",
            va="center",
            fontsize=SMALL - 1,
            color=MUTED,
        )

    def _room(self, height: float) -> None:
        if self._y + height > PAGE_H - MARGIN:
            self._new_page()

    def _line(self, text: str, size: float, x: float = MARGIN, **style: Any) -> None:
        height = size * LINE_SPACING / POINTS_PER_INCH
        self._room(height)
        self.figure.text(x / PAGE_W, 1 - (self._y + height * 0.8) / PAGE_H, text, fontsize=size, va="baseline", **style)
        self._y += height

    @staticmethod
    def _wrap(text: str, size: float, width: float) -> list[str]:
        chars = max(10, int(width * POINTS_PER_INCH / (size * CHAR_WIDTH)))
        lines: list[str] = []
        for paragraph in str(text).splitlines() or [""]:
            lines.extend(textwrap.wrap(paragraph, chars) or [""])
        return lines

    def space(self, inches: float = 0.12) -> None:
        """Vertical space."""
        self._y += inches

    # --- content ----------------------------------------------------------------------------------------------------

    def heading_block(self, title: str, subtitle: str | None = None) -> None:
        """The document title, a subtitle and the time it was made."""
        self._line(title, TITLE, weight="bold")
        if subtitle:
            for line in self._wrap(subtitle, BODY, PAGE_W - 2 * MARGIN):
                self._line(line, BODY, color=MUTED)
        self._line(f"Exported {datetime.now(UTC):%d %b %Y %H:%M} UTC", SMALL, color=MUTED)
        self.space(0.2)

    def heading(self, text: str) -> None:
        """A section heading with a rule under it."""
        self._room(0.6)
        self.space(0.1)
        self._line(text, HEADING, weight="bold")
        y = 1 - (self._y + 0.02) / PAGE_H
        self.figure.add_artist(_hline(self.figure, MARGIN / PAGE_W, 1 - MARGIN / PAGE_W, y))
        self.space(0.1)

    def paragraph(self, text: str, size: float = BODY, color: str = "black") -> None:
        """Wrapped text."""
        for line in self._wrap(text, size, PAGE_W - 2 * MARGIN):
            self._line(line, size, color=color)
        self.space(0.05)

    def bullets(self, items: Sequence[str]) -> None:
        """A bulleted list."""
        for item in items:
            lines = self._wrap(item, BODY, PAGE_W - 2 * MARGIN - 0.2)
            for i, line in enumerate(lines):
                self._line(("•  " if i == 0 else "   ") + line, BODY)
        self.space(0.05)

    def facts(self, pairs: Sequence[tuple[str, str]]) -> None:
        """Label / value lines."""
        for label, value in pairs:
            lines = self._wrap(value, BODY, PAGE_W - 2 * MARGIN - 1.9)
            for i, line in enumerate(lines):
                height = BODY * LINE_SPACING / POINTS_PER_INCH
                self._room(height)
                if i == 0:
                    self.figure.text(
                        MARGIN / PAGE_W,
                        1 - (self._y + height * 0.8) / PAGE_H,
                        label,
                        fontsize=BODY,
                        color=MUTED,
                        va="baseline",
                    )
                self.figure.text(
                    (MARGIN + 1.9) / PAGE_W, 1 - (self._y + height * 0.8) / PAGE_H, line, fontsize=BODY, va="baseline"
                )
                self._y += height
        self.space(0.05)

    def table(
        self, header: Sequence[str], rows: Sequence[Sequence[Any]], widths: Sequence[float] | None = None
    ) -> None:
        """A simple table; long cells are shortened. ``widths`` are shares of the text width."""
        widths = list(widths or [1 / len(header)] * len(header))
        usable = PAGE_W - 2 * MARGIN
        starts = [MARGIN + usable * sum(widths[:i]) for i in range(len(header))]

        def row(cells: Sequence[Any], **style: Any) -> None:
            height = BODY * LINE_SPACING / POINTS_PER_INCH
            self._room(height)
            for x, cell in zip(starts, cells, strict=True):
                text = str(cell)
                if len(text) > MAX_CELL_CHARS:
                    text = text[: MAX_CELL_CHARS - 1] + "…"
                self.figure.text(
                    x / PAGE_W, 1 - (self._y + height * 0.8) / PAGE_H, text, fontsize=BODY, va="baseline", **style
                )
            self._y += height

        row(header, weight="bold")
        for cells in rows:
            row(cells)
        self.space(0.1)

    def chart(self, height: float, draw: Callable[[Axes], None], width: float | None = None) -> None:
        """A chart ``height`` inches tall; ``draw`` fills the axes."""
        self._room(height + 0.2)
        width = width or PAGE_W - 2 * MARGIN
        bottom = PAGE_H - self._y - height
        axes = self.figure.add_axes((MARGIN / PAGE_W + 0.08, bottom / PAGE_H, width / PAGE_W - 0.1, height / PAGE_H))
        draw(axes)
        self._y += height + 0.35

    def bytes(self) -> bytes:
        """Finish the document and return the PDF file."""
        self._pdf.savefig(self.figure)
        self._pdf.close()
        return self._buffer.getvalue()


def _hline(figure: Figure, x0: float, x1: float, y: float) -> Any:
    from matplotlib.lines import Line2D

    return Line2D([x0, x1], [y, y], transform=figure.transFigure, color=RULE, linewidth=0.6)
