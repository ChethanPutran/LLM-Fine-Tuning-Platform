"""PDF exports (d21 Evaluation "Export PDF", Model card "Export PDF"), rendered when requested and not stored.

``pdf.PdfDocument`` is the layout on matplotlib's PDF backend (no new dependency); ``render_evaluation_report`` and
``render_model_card`` turn the screens' own views into documents. Rendering is blocking: call it in a worker thread.
"""

from backend.core.features.reports.evaluation_pdf import render_evaluation_report
from backend.core.features.reports.model_card_pdf import render_model_card

__all__ = ["render_evaluation_report", "render_model_card"]
