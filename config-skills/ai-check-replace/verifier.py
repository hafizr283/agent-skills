"""Submission readiness verifier for ai-check-replace (based on make_humanize_text.txt).

Usage:
    python verifier.py <final.docx> [--orig <original.docx>] [--limit <brief_word_limit>]
"""

from __future__ import annotations

import argparse
import re
import sys
import zipfile
from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

AI_TELL_PATTERNS: list[tuple[str, str]] = [
    ("meta_ai_phrase", r"\b(as an ai|as a language model|i cannot|certainly, here is)\b"),
    ("cliche_delve", r"\b(delve into|delves into|delving into|tapestry of|testament to)\b"),
    ("cliche_landscape", r"\b(evolving landscape|ever-changing landscape|nuanced interplay|pivotal role|crucial role|underscores the importance)\b"),
    ("em_dash", r"—"),
    ("placeholder", r"(\bdate_unavailable\b|\[\s*(insert|tbd|todo|placeholder|name|id)[^\]]*\]|\bword\s*count\s*[:=]\s*\d+)"),
    ("stealthwriter_garble", r"\b(self-ejaculation|scatter of all|of the accession of)\b"),
]

ALLOWED_BODY_COLORS = {None, "000000", "auto", "00000A"}


def _image_positions(doc: docx.Document) -> list[tuple[int, int, str]]:
    res: list[tuple[int, int, str]] = []
    for i, p in enumerate(doc.paragraphs):
        blips = p._element.findall(".//" + qn("a:blip"))
        if blips:
            cap = doc.paragraphs[i + 1].text.strip()[:60] if i + 1 < len(doc.paragraphs) else ""
            res.append((i, len(blips), cap))
    return res


def _has_page_break_before(doc: docx.Document, idx: int) -> bool:
    p = doc.paragraphs[idx]
    if p.paragraph_format.page_break_before:
        return True
    if "w:br" in p._element.xml and "page" in p._element.xml:
        return True
    if idx > 0:
        prev = doc.paragraphs[idx - 1]
        if "w:br" in prev._element.xml and "page" in prev._element.xml:
            return True
    return False


def verify_docx(final_path: Path, orig_path: Path | None = None, word_limit: int | None = None) -> int:
    doc = docx.Document(final_path)
    failures: list[str] = []
    warnings: list[str] = []

    print(f"=== VERIFIER: {final_path.name} ===")

    # 1. Media & screenshots
    with zipfile.ZipFile(final_path) as z:
        fin_media = sorted(n for n in z.namelist() if n.startswith("word/media/") and not n.endswith("/"))
    fin_imgs = _image_positions(doc)
    print(f"[INFO] Media files: {len(fin_media)} | Image paragraphs: {len(fin_imgs)}")

    if orig_path and orig_path.exists():
        orig = docx.Document(orig_path)
        with zipfile.ZipFile(orig_path) as z:
            orig_media = sorted(n for n in z.namelist() if n.startswith("word/media/") and not n.endswith("/"))
        orig_imgs = _image_positions(orig)
        if len(fin_media) != len(orig_media) or fin_imgs != orig_imgs:
            failures.append(
                f"Screenshots mismatch vs original: media {len(fin_media)} vs {len(orig_media)}, "
                f"image positions match={fin_imgs == orig_imgs}"
            )
        else:
            print("[PASS] Screenshots: all media files and paragraph positions match original")

        if len(doc.tables) != len(orig.tables):
            warnings.append(f"Table count changed: {len(doc.tables)} vs original {len(orig.tables)}")
        else:
            print(f"[PASS] Tables: count ({len(doc.tables)}) matches original")

    # 2. Blank tables check
    blank_tables = []
    for ti, tbl in enumerate(doc.tables):
        cells_text = "".join(c.text.strip() for row in tbl.rows for c in row.cells)
        if not cells_text:
            blank_tables.append(ti)
    if blank_tables:
        failures.append(f"Blank table(s) found at index: {blank_tables}")
    else:
        print(f"[PASS] Tables: {len(doc.tables)} tables, none blank")

    # 3. Structure order: Cover/Logo -> Executive Summary -> Table of Contents -> References (page break)
    texts = [p.text.strip() for p in doc.paragraphs]
    exec_idx = next((i for i, t in enumerate(texts) if t.lower().startswith("executive summary")), None)
    toc_idx = next((i for i, t in enumerate(texts) if t.lower() in ("table of contents", "contents")), None)
    ref_idx = next((i for i, t in enumerate(texts) if t.lower() in ("references", "reference list", "bibliography")), None)

    if exec_idx is None:
        failures.append("Missing 'Executive Summary' section")
    if toc_idx is None:
        failures.append("Missing 'Table of Contents' section")
    if exec_idx is not None and toc_idx is not None:
        if exec_idx < toc_idx:
            print(f"[PASS] Structure: Executive Summary (P{exec_idx}) is before Table of Contents (P{toc_idx})")
        else:
            failures.append(f"Executive Summary (P{exec_idx}) must appear BEFORE Table of Contents (P{toc_idx})")

    if ref_idx is None:
        failures.append("Missing 'References' section")
    else:
        if _has_page_break_before(doc, ref_idx):
            print(f"[PASS] References: starts on a new page (P{ref_idx})")
        else:
            failures.append(f"References (P{ref_idx}) does not start with a page break")

        # Check Harvard citations & no brief in references
        app_idx = next((i for i in range(ref_idx + 1, len(texts)) if texts[i].lower().startswith("appendix")), len(texts))
        ref_lines = [t for t in texts[ref_idx + 1 : app_idx] if t]
        brief_hits = [r for r in ref_lines if re.search(r"\b(assignment brief|coursework brief|module brief)\b", r, re.I)]
        if brief_hits:
            failures.append(f"Assignment brief cited in References: {brief_hits[:2]}")
        else:
            print(f"[PASS] References: {len(ref_lines)} entries, no assignment brief cited")

    # 4. Typography, alignment, spacing, colors, subheadings
    bad_spacing = []
    bad_align = []
    bad_colors = []
    bad_subheadings = []
    in_body = False

    for i, p in enumerate(doc.paragraphs):
        t = p.text.strip()
        if not t:
            continue
        style = p.style.name if p.style else ""
        if exec_idx is not None and i >= exec_idx:
            in_body = True
        if ref_idx is not None and i >= ref_idx:
            in_body = False

        if style == "Heading 2":
            if t.endswith("."):
                bad_subheadings.append((i, f"ends with '.': {t[:50]}"))
            elif not t.endswith(":"):
                warnings.append(f"Subheading P{i} missing trailing ':': {t[:50]}")
            if p.paragraph_format.left_indent and p.paragraph_format.left_indent > 0:
                bad_subheadings.append((i, f"indented subheading: {t[:50]}"))

        if in_body and style == "Normal":
            ls = p.paragraph_format.line_spacing
            if ls is not None and abs(float(ls) - 1.5) > 0.05:
                bad_spacing.append((i, ls))
            if p.alignment not in (WD_ALIGN_PARAGRAPH.JUSTIFY, None) and len(t.split()) > 15:
                bad_align.append((i, str(p.alignment)))
            for r in p.runs:
                if r.font.color and r.font.color.rgb:
                    rgb = str(r.font.color.rgb).upper()
                    if rgb not in ALLOWED_BODY_COLORS:
                        bad_colors.append((i, rgb))

    if bad_subheadings:
        failures.append(f"Subheading formatting issues: {bad_subheadings[:5]}")
    if bad_spacing:
        failures.append(f"Non-1.5 line spacing in body paragraphs: {bad_spacing[:5]}")
    else:
        print("[PASS] Line spacing: 1.5 spacing intact in body")
    if bad_align:
        warnings.append(f"Non-justified body paragraphs (>15 words): {bad_align[:5]}")
    if bad_colors:
        warnings.append(f"Colored text in body runs: {bad_colors[:5]}")

    # 5. AI-tells, em-dashes, placeholders, garbles
    ai_hits = []
    for i, t in enumerate(texts):
        if not t:
            continue
        for cat, pat in AI_TELL_PATTERNS:
            m = re.search(pat, t, re.I)
            if m:
                ai_hits.append((cat, i, m.group(0)))
    if ai_hits:
        failures.append(f"AI-tell / em-dash / placeholder / garble hits: {ai_hits[:10]}")
    else:
        print("[PASS] Text scan: 0 em-dashes, 0 placeholders, 0 AI-tell/garble patterns")

    # 6. Word count
    para_words = sum(len(t.split()) for t in texts)
    print(f"[INFO] Paragraph word count: {para_words}")
    if word_limit:
        diff = word_limit - para_words
        print(f"[INFO] Brief limit: {word_limit} | Margin below limit: {diff}")
        if para_words > word_limit:
            failures.append(f"Word count ({para_words}) exceeds brief limit ({word_limit})")

    for w in warnings:
        print(f"[WARN] {w}")
    for f in failures:
        print(f"[FAIL] {f}")

    if failures:
        print("\nVERIFIER RESULT: FAIL (fix issues above before academi.cx)")
        return 1
    print("\nVERIFIER RESULT: PASS (ready for academi.cx)")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify .docx submission readiness.")
    parser.add_argument("final_docx", type=Path, help="Path to the final .docx")
    parser.add_argument("--orig", type=Path, default=None, help="Optional original .docx for screenshot/table comparison")
    parser.add_argument("--limit", type=int, default=None, help="Optional brief word limit")
    args = parser.parse_args()
    sys.exit(verify_docx(args.final_docx, args.orig, args.limit))


if __name__ == "__main__":
    main()
