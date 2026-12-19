"""The model card as a PDF: facts, the card's sections, training data, evaluated slices and how to call it."""

from __future__ import annotations

from typing import Any

from backend.core.features.reports.pdf import PdfDocument

SECTIONS = (
    ("summary", "Summary"),
    ("intended_use", "Intended use"),
    ("limitations", "Limitations"),
    ("ethical_considerations", "Ethical considerations"),
)
EMPTY = "Not written yet."


def render_model_card(card: dict[str, Any]) -> bytes:
    """``card`` is the ModelCard view (``ModelRegistry.card``)."""
    name, version = card["model_name"], card["version"]
    doc = PdfDocument(f"{name} v{version} model card", "Modelwright model card")
    stage = card.get("stage")
    doc.heading_block(f"{name} v{version}", f"Model card · {stage}" if stage else "Model card")
    if card.get("facts"):
        doc.facts([(f["label"], f["value"]) for f in card["facts"]])
    sections = card.get("sections") or {}
    for key, label in SECTIONS:
        doc.heading(label)
        doc.paragraph(str(sections.get(key) or EMPTY))
    doc.heading("Out of scope")
    out_of_scope = [str(item) for item in sections.get("out_of_scope") or []]
    if out_of_scope:
        doc.bullets(out_of_scope)
    else:
        doc.paragraph(EMPTY)
    if sections.get("licence"):
        doc.heading("Licence")
        doc.paragraph(str(sections["licence"]))
    data = card.get("training_data")
    if data:
        doc.heading("Training data")
        pairs = [
            ("Dataset", str(data.get("dataset_name") or data.get("dataset_uri"))),
            ("Samples", f"{data.get('samples', 0):,} {data.get('sample_unit') or ''}".strip()),
            ("Split", str(data.get("split") or "")),
        ]
        if data.get("notes"):
            pairs.append(("Notes", str(data["notes"])))
        doc.facts(pairs)
    slices = card.get("slices") or []
    if slices:
        labels = card.get("metric_labels") or {}
        keys = list(slices[0].get("metrics") or {})
        doc.heading("Evaluation")
        doc.table(
            ["Slice", "Samples", *[labels.get(k, k) for k in keys]],
            [[s["name"], s["samples"], *[f"{(s.get('metrics') or {}).get(k, 0):.3f}" for k in keys]] for s in slices],
        )
    usage = card.get("usage") or {}
    if usage.get("curl"):
        doc.heading("How to call it")
        doc.paragraph(usage["curl"], size=8.0)
    footer = [
        f"Updated by {card['updated_by']}" if card.get("updated_by") else None,
        f"on {card['updated_at']:%d %b %Y}" if card.get("updated_at") else None,
    ]
    if any(footer):
        doc.paragraph(" ".join(p for p in footer if p), color="#5f6368")
    return doc.bytes()
