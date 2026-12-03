"""Arrange existing vector figures; never run or alter research estimators."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import importlib.metadata
from io import BytesIO
import json
from pathlib import Path
import platform
import sys

from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_manifests(root: Path, source_root: Path) -> list[dict]:
    records = []
    for name in ["Revision Frequency", "Revision Size", "Consensus Alignment",
                 "Forecast Accuracy", "Forecast Disagreement"]:
        manifest = source_root / name / "SOURCE_MANIFEST.csv"
        with manifest.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                source = root / row["path"]
                if not source.is_file() or sha256(source) != row["sha256"]:
                    raise ValueError(f"Source manifest mismatch: {source}")
                records.append({"manifest": str(manifest.relative_to(root)),
                                "path": row["path"], "sha256": row["sha256"]})
    return records


def page_header(title: str, page_no: int, total: int):
    buffer = BytesIO()
    document = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    document.setTitle("Forecast behavior: quarterly and horizon-volatility figures")
    document.setFillColorRGB(0.12, 0.16, 0.22)
    document.setFont("Helvetica-Bold", 15)
    document.drawString(20, height - 34, title)
    document.setFont("Helvetica", 9)
    document.setFillColorRGB(0.38, 0.42, 0.47)
    document.drawString(20, height - 51, "CNY/USD forecast behavior | Existing replication figures")
    document.setStrokeColorRGB(0.8, 0.82, 0.85)
    document.line(20, height - 61, width - 20, height - 61)
    document.setFont("Helvetica-Bold", 10)
    document.drawString(20, 773, "By quarter")
    document.drawString(20, 387, "By horizon and volatility state")
    document.setFont("Helvetica", 8)
    document.drawRightString(width - 20, 17, f"{page_no} / {total}")
    document.showPage()
    document.save()
    return PdfReader(BytesIO(buffer.getvalue())).pages[0]


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path,
                        default=root / "report/config/forecast_behavior_chartbook.json")
    args = parser.parse_args()
    config_path = args.config.resolve()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if len(config["pages"]) != 6:
        raise ValueError("The chartbook must contain exactly six pages.")
    source_root = root / config["source_root"]
    verified = verify_manifests(root, source_root)
    destination = root / config["output_pdf"]
    audit_dir = root / config["audit_dir"]
    destination.parent.mkdir(parents=True, exist_ok=True)
    audit_dir.mkdir(parents=True, exist_ok=True)
    sources, placements = [], []
    writer = PdfWriter()
    for page_no, specification in enumerate(config["pages"], 1):
        page = page_header(specification["title"], page_no, 6)
        for key, box in zip(("quarter", "horizon_volatility"), config["chart_boxes_pt"]):
            source = source_root / specification[key]
            reader = PdfReader(source)
            if len(reader.pages) != 1:
                raise ValueError(f"Expected a single-page figure: {source}")
            figure = reader.pages[0]
            figure.transfer_rotation_to_content()
            figure_width, figure_height = float(figure.mediabox.width), float(figure.mediabox.height)
            left, bottom, width, height = box
            scale = min(width / figure_width, height / figure_height)
            placed_width, placed_height = figure_width * scale, figure_height * scale
            x = left + (width - placed_width) / 2
            y = bottom + (height - placed_height) / 2
            if not (0 <= x <= x + placed_width <= A4[0]
                    and 0 <= y <= y + placed_height <= A4[1]):
                raise ValueError("A figure placement falls outside A4.")
            transform = (Transformation()
                         .translate(-float(figure.mediabox.left), -float(figure.mediabox.bottom))
                         .scale(scale).translate(x, y))
            page.merge_transformed_page(figure, transform, expand=False)
            sources.append({"path": str(source.relative_to(root)), "sha256": sha256(source)})
            placements.append({"page": page_no, "panel": key,
                               "path": str(source.relative_to(root)),
                               "source_size_pt": [figure_width, figure_height],
                               "placed_box_pt": [x, y, placed_width, placed_height], "scale": scale})
        writer.add_page(page)
    writer.add_metadata({"/Title": "CNY/USD Forecast Behavior - Six-Page Figure Collection",
                         "/Subject": "Existing vector charts, by quarter and horizon-volatility state"})
    with destination.open("wb") as handle:
        writer.write(handle)

    # Reopen the actual output and verify its print size, content, and source integrity.
    result = PdfReader(destination)
    checks = {"six_pages": len(result.pages) == 6,
              "a4_portrait": all(abs(float(p.mediabox.width) - A4[0]) < .01
                                 and abs(float(p.mediabox.height) - A4[1]) < .01
                                 for p in result.pages),
              "both_panel_captions": all("By quarter" in p.extract_text()
                                         and "By horizon and volatility state" in p.extract_text()
                                         for p in result.pages),
              "page_order": all(s["title"] in p.extract_text()
                                for s, p in zip(config["pages"], result.pages)),
              "twelve_source_figures": len(sources) == 12,
              "source_files_unchanged": all(sha256(root / s["path"]) == s["sha256"] for s in sources),
              "source_manifests_match": True}
    if not all(checks.values()):
        raise ValueError(f"Chartbook validation failed: {checks}")
    metadata = {"generated_utc": datetime.now(timezone.utc).isoformat(),
                "purpose": "Layout only; no data transformation or re-estimation",
                "argv": sys.argv, "config": config,
                "config_sha256": sha256(config_path),
                "code_sha256": sha256(Path(__file__)),
                "environment": {"python": platform.python_version(),
                                "executable": sys.executable,
                                "packages": {p: importlib.metadata.version(p)
                                             for p in ["pypdf", "reportlab", "Pillow"]}},
                "sources": sources, "placements": placements,
                "manifest_records_checked": len(verified),
                "manifest_checks": verified, "validation": checks,
                "visual_qa": "pending final rendering and human-style visual inspection",
                "output": {"path": str(destination.relative_to(root)), "sha256": sha256(destination)}}
    (audit_dir / "assembly_metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"pdf": str(destination), "checks": checks}, ensure_ascii=False))


if __name__ == "__main__":
    main()
