from __future__ import annotations
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from datetime import datetime
import os

from .config_loader import load_app_cfg

def overall_verdict(pass_rate: float, file_ok: bool, threshold: float) -> tuple[str, str]:
    """
    Returns ("PASS" or "FAIL", details_message)
    Overall PASS if file_ok is True AND pass_rate >= threshold.
    """
    if file_ok and pass_rate >= threshold:
        return "PASS", "All checks satisfied"
    reasons = []
    if pass_rate < threshold:
        reasons.append(f"Pass rate {pass_rate:.1%} below threshold {threshold:.0%}")
    if not file_ok:
        reasons.append("One or more file-level checks failed")
    return "FAIL", "; ".join(reasons)

def export_pdf(df: pd.DataFrame, pass_rate: float, file_ok: bool, out_path: str = 'Report.pdf') -> str:
    """
    Generate a one-page summary PDF with verdict and metadata.
    """
    cfg = load_app_cfg()
    verdict, msg = overall_verdict(pass_rate, file_ok, cfg.pass_threshold)

    c = canvas.Canvas(out_path, pagesize=A4)
    width, height = A4

    # Header
    y = height - 25 * mm
    if os.path.exists(cfg.logo_path):
        try:
            c.drawImage(ImageReader(cfg.logo_path), 15 * mm, y - 10 * mm,
                        width=20 * mm, height=20 * mm,
                        preserveAspectRatio=True, mask='auto')
        except Exception:
            # Logo issues shouldn't block report creation
            pass
    c.setFont("Helvetica-Bold", 18)
    c.drawString(40 * mm, y, cfg.title)
    c.setFont("Helvetica", 11)
    c.drawString(40 * mm, y - 7 * mm, f"Brand: {cfg.brand}")
    c.drawString(40 * mm, y - 14 * mm, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Verdict box
    c.setFont("Helvetica-Bold", 16)
    c.drawString(15 * mm, y - 30 * mm, f"Overall Verdict: {verdict}")
    c.setFont("Helvetica", 12)
    c.drawString(15 * mm, y - 38 * mm, f"Details: {msg}")
    c.drawString(15 * mm, y - 46 * mm, f"Row Pass Rate: {pass_rate:.1%}")

    # Footer
    c.setFont("Helvetica-Oblique", 9)
    c.drawString(15 * mm, 10 * mm, cfg.pdf_footer)

    c.showPage()
    c.save()
    return out_path

def export_csv(df: pd.DataFrame, out_path: str = 'RowResults.csv') -> str:
    df.to_csv(out_path, index=False)
    return out_path

def export_excel(df: pd.DataFrame, out_path: str = 'RowResults.xlsx') -> str:
    df.to_excel(out_path, index=False)
    return out_path
