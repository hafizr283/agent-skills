"""Comprehensive automated verification helper for Wahab freelance assignments.

Runs deterministic checks across:
1. Assignment .docx metadata & XML privacy (Author/Creator/Company, comments, tracked changes).
2. Embedded media integrity & EXIF/PNG chunk inspection + evidence/ matching.
3. Typography, layout, spacing, TOC, and structure rules (wahab-workflow + make_humanize_text.txt).
4. AI-tell phrases, placeholders, em-dashes, and prompt/identity leak patterns.
5. Referencing parity (IEEE or Harvard) + optional live HTTP URL verification (--live-urls).
6. Rendered page PNG ink-density scan (catches accidental blank/trailing pages).
7. Built-in Windows Media OCR privacy scan across embedded media images (--ocr).

Usage:
    python verify_wahab_task.py --task-dir e:\\wahab\\ass23 [--docx path.docx]
        [--pages-dir path\\to\\pages] [--ref-style auto|ieee|harvard]
        [--word-limit N] [--allow-exec-summary] [--live-urls] [--ocr] [--out report.json]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import docx
import numpy as np
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from PIL import Image, PngImagePlugin

SCRIPT_DIR = Path(__file__).resolve().parent
WIN_OCR_PS1 = SCRIPT_DIR / "win_ocr.ps1"

ALLOWED_BODY_COLORS = {None, "000000", "AUTO", "00000A"}

PRIVACY_PATTERNS: list[tuple[str, str]] = [
    ("owner_handle", r"\bhafiz(?:ur|r283|ursiam)?\b"),
    ("local_win_path", r"[A-Za-z]:\\Users\\hafiz\b|/Users/hafiz\b"),
    ("client_name_leak", r"\b(abdul\s*wahab|wahab|nazmul\s*huda|academicwritingpro)\b"),
    ("ai_tool_leak", r"\b(chatgpt|openai|claude\.ai|anthropic|stealthwriter|antigravity|gemini|academi\.cx|python-docx)\b"),
    ("tracking_param", r"(utm_source=|fbclid=|gclid=|chatgpt\.com)"),
]

TEXT_FLAG_PATTERNS: list[tuple[str, str]] = [
    ("em_dash", "\u2014"),
    ("word_count_artifact", r"\bword\s*count\s*[:=]\s*\d+"),
    ("placeholder_token", r"(\bdate_unavailable\b|\[\s*(insert|todo|placeholder|your\s+name|your\s+id)[^\]]*\]|\blorem\s+ipsum\b)"),
    ("ai_meta_phrase", r"\b(as an ai|as a language model|certainly,\s*here is|i cannot verify)\b"),
    ("ai_cliche", r"\b(delve into|delves into|delving into|tapestry of|ever-changing landscape|evolving landscape|underscores the importance)\b"),
]


def _sha256_bytes(data: bytes) -> str:
    """Compute SHA-256 hex digest of raw bytes."""
    return hashlib.sha256(data).hexdigest()


def check_metadata_and_xml(docx_path: Path) -> tuple[list[str], list[str], dict]:
    """Inspect .docx XML core/app properties, comments, and tracked revisions."""
    fails, warns = [], []
    meta: dict[str, object] = {}
    with zipfile.ZipFile(docx_path) as z:
        names = set(z.namelist())
        for prop_file in ("docProps/core.xml", "docProps/app.xml"):
            if prop_file not in names:
                continue
            xml_txt = z.read(prop_file).decode("utf-8", "ignore")
            root = ET.fromstring(xml_txt)
            fields = {el.tag.split("}")[-1]: (el.text or "").strip() for el in root.iter() if (el.text or "").strip()}
            meta[prop_file] = fields
            for k, v in fields.items():
                if k.lower() in ("creator", "lastmodifiedby", "company", "manager", "description"):
                    for cat, pat in PRIVACY_PATTERNS[:4]:
                        if re.search(pat, v, re.I):
                            fails.append(f"Metadata leak in {prop_file} <{k}>: '{v}' ({cat})")

        doc_xml = z.read("word/document.xml").decode("utf-8", "ignore")
        if "<w:ins " in doc_xml or "<w:del " in doc_xml:
            warns.append("Unaccepted tracked changes (<w:ins>/<w:del>) found inside document.xml")
        if "word/comments.xml" in names:
            c_txt = z.read("word/comments.xml").decode("utf-8", "ignore")
            if "<w:comment " in c_txt:
                fails.append("Word comments remain inside document (word/comments.xml)")

    # Verify Microsoft Word COM can actually open the final .docx cleanly (catches corrupted XML/namespaces)
    ps_cmd = (
        "$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0; "
        "$w.AutomationSecurity = 3; try { "
        f"$d = $w.Documents.Open('{str(docx_path)}', $false, $true); "
        "Write-Output ('WORD_OPEN_OK=' + $d.ComputeStatistics(2)); $d.Close([ref]0) "
        "} catch { Write-Output ('WORD_OPEN_ERR=' + $_.Exception.Message) } finally { $w.Quit([ref]0) }"
    )
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True, timeout=30)
    out = (res.stdout + res.stderr).strip()
    if "WORD_OPEN_OK=" not in out:
        fails.append(f"Microsoft Word failed to open deliverable .docx cleanly: {out}")
    return fails, warns, meta


def check_media_and_extract(docx_path: Path, evidence_dir: Path, extract_dir: Path) -> tuple[list[str], list[str], list[dict]]:
    """Verify embedded images against evidence/, inspect image chunks/EXIF, and extract for OCR."""
    fails, warns, info = [], [], []
    ev_hashes: dict[str, list[str]] = {}
    if evidence_dir.exists():
        for f in evidence_dir.rglob("*"):
            if f.is_file() and f.suffix.lower() in (".png", ".jpg", ".jpeg", ".bmp", ".webp"):
                ev_hashes.setdefault(_sha256_bytes(f.read_bytes()), []).append(f.name)

    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(docx_path) as z:
        media = sorted(n for n in z.namelist() if n.startswith("word/media/") and not n.endswith("/"))
        for mname in media:
            raw = z.read(mname)
            digest = _sha256_bytes(raw)
            out_img = extract_dir / Path(mname).name
            out_img.write_bytes(raw)
            matched = ev_hashes.get(digest, [])
            item: dict[str, object] = {
                "media": Path(mname).name,
                "bytes": len(raw),
                "sha256": digest[:16],
                "matched_evidence": matched,
            }
            try:
                with Image.open(out_img) as im:
                    item["size"] = list(im.size)
                    item["mode"] = im.mode
                    meta_blobs = []
                    for k, v in (im.info or {}).items():
                        if isinstance(v, (str, bytes)):
                            s = v.decode("utf-8", "ignore") if isinstance(v, bytes) else v
                            if k.lower() not in ("icc_profile",):
                                meta_blobs.append(f"{k}={s[:160]}")
                    exif = im.getexif()
                    if exif:
                        for tag_id, val in exif.items():
                            meta_blobs.append(f"EXIF_{tag_id}={str(val)[:120]}")
                    joined_meta = " | ".join(meta_blobs)
                    for cat, pat in PRIVACY_PATTERNS[:4]:
                        if re.search(pat, joined_meta, re.I):
                            fails.append(f"Image metadata leak in {Path(mname).name}: {cat}")
                    if im.size[0] < 220 or im.size[1] < 60:
                        warns.append(f"Very small embedded image {Path(mname).name}: {im.size}")
            except Exception as exc:
                warns.append(f"Could not inspect image {Path(mname).name}: {exc}")
            info.append(item)

    if not info:
        warns.append("No bitmap images in word/media/ (check if diagrams/screenshots are missing or native canvases)")
    return fails, warns, info


def run_ocr_privacy_scan(img_dir: Path, label: str) -> tuple[list[str], list[str], dict[str, str]]:
    """Run Windows built-in OCR on images in img_dir and scan recognized text for leaks."""
    fails, warns = [], []
    ocr_map: dict[str, str] = {}
    if not WIN_OCR_PS1.exists() or not any(img_dir.glob("*.png")):
        return fails, warns, ocr_map
    cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(WIN_OCR_PS1), "-ImageDir", str(img_dir)]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if res.returncode != 0:
        warns.append(f"OCR scan skipped for {label}: {res.stderr.strip()[:160]}")
        return fails, warns, ocr_map
    raw_json = res.stdout.strip()
    if not raw_json:
        return fails, warns, ocr_map
    data = json.loads(raw_json)
    if isinstance(data, dict):
        data = [data]
    for entry in data:
        fname = entry.get("file", "")
        txt = entry.get("text", "")
        ocr_map[fname] = txt
        for cat, pat in PRIVACY_PATTERNS:
            m = re.search(pat, txt, re.I)
            if m:
                fails.append(f"OCR privacy/leak hit in {label}/{fname}: '{m.group(0)}' ({cat})")
    return fails, warns, ocr_map


def scan_rendered_pages(pages_dir: Path) -> tuple[list[str], list[str], list[dict]]:
    """Measure non-white pixel density on rendered Word COM PNGs to catch blank/near-blank pages."""
    fails, warns, stats = [], [], []
    if not pages_dir or not pages_dir.exists():
        warns.append("Rendered pages directory not provided/missing; skipped visual ink-density scan")
        return fails, warns, stats
    for p in sorted(pages_dir.glob("page_*.png")):
        with Image.open(p) as im:
            arr = np.asarray(im.convert("L"))
            # Exclude bottom footer margin (bottom 10%) so a lone page number doesn't hide a blank page
            body_region = arr[: int(arr.shape[0] * 0.89), :]
            ink_pct = float(np.mean(body_region < 245) * 100.0)
            stats.append({"page": p.name, "body_ink_pct": round(ink_pct, 3)})
            if ink_pct < 0.08:
                fails.append(f"Blank or near-blank page detected: {p.name} (body ink {ink_pct:.3f}%)")
            elif ink_pct < 0.65:
                warns.append(f"Sparse page detected: {p.name} (body ink {ink_pct:.3f}%) - verify manually")
    return fails, warns, stats


def check_docx_rules(docx_path: Path, ref_style: str, word_limit: int | None, allow_exec_summary: bool, allowed_students: list[str]) -> tuple[list[str], list[str], dict]:
    """Validate typography, structure, prose flags, citations, and privacy rules."""
    fails, warns = [], []
    doc = docx.Document(docx_path)

    fonts, sizes, colors = set(), set(), set()
    bullets, bad_ls, bad_align, bad_h2 = [], [], [], []
    flag_hits, privacy_hits = [], []

    paras = doc.paragraphs
    texts = [p.text.strip() for p in paras]

    # Boundary detection: find TOC, first body Heading, References, Appendix
    toc_idx = next((i for i, t in enumerate(texts) if t.lower() in ("table of contents", "contents")), None)
    ref_idx = next((i for i, t in enumerate(texts) if re.match(r"^(?:\d+\.?\s*)?(references|reference list|bibliography)$", t, re.I)), None)
    app_idx = next((i for i in range((ref_idx or 0) + 1, len(texts)) if texts[i].lower().startswith("appendix")), len(texts))
    first_h1_after_toc = next(
        (i for i in range((toc_idx or 0) + 1, len(paras)) if paras[i].style.name == "Heading 1"),
        (toc_idx + 2) if toc_idx is not None else 0,
    )

    if any("Right-click to update Table of Contents" in t for t in texts):
        fails.append("Table of Contents field was NOT updated ('Right-click to update Table of Contents' literal present)")

    if not allow_exec_summary and any(t.lower().startswith("executive summary") for t in texts):
        fails.append("Unexpected 'Executive Summary' section found (forbidden by wahab-workflow unless requested)")

    if ref_idx is None:
        fails.append("Missing References section")
    else:
        p_ref = paras[ref_idx]
        prev_has_brk = ref_idx > 0 and ("w:br" in paras[ref_idx - 1]._element.xml and "page" in paras[ref_idx - 1]._element.xml)
        if not (p_ref.paragraph_format.page_break_before or ("w:br" in p_ref._element.xml and "page" in p_ref._element.xml) or prev_has_brk):
            fails.append(f"References (P{ref_idx}) does not start on a new page")

    def inspect_run(r, p):
        fname = r.font.name or (p.style.font.name if p.style and p.style.font else None)
        fsize = r.font.size or (p.style.font.size if p.style and p.style.font else None)
        if fname:
            fonts.add(fname)
        if fsize:
            sizes.add(round(fsize.pt, 1))
        if r.font.color and r.font.color.rgb:
            rgb = str(r.font.color.rgb).upper()
            colors.add(rgb)
            if rgb not in ALLOWED_BODY_COLORS:
                fails.append(f"Non-black font color #{rgb} in paragraph '{p.text[:40]}'")

    def scan_text(t: str, loc: str, check_privacy: bool = True):
        for cat, pat in TEXT_FLAG_PATTERNS:
            m = re.search(pat, t, re.I)
            if m:
                flag_hits.append(f"{cat} at {loc}: '{m.group(0)}'")
        if check_privacy:
            for cat, pat in PRIVACY_PATTERNS:
                if cat == "client_name_leak" and any(re.search(pat, s, re.I) for s in allowed_students):
                    continue
                m = re.search(pat, t, re.I)
                if m:
                    privacy_hits.append(f"{cat} at {loc}: '{m.group(0)}'")

    body_lines, prose_lines = [], []
    for i, p in enumerate(paras):
        t = p.text.strip()
        scan_text(t, f"P{i}")
        if not t:
            continue
        in_body_section = i >= first_h1_after_toc and (ref_idx is None or i < ref_idx)
        if i >= (toc_idx or 0):
            for r in p.runs:
                inspect_run(r, p)

        if in_body_section:
            body_lines.append(t)
            st = p.style.name if p.style else ""
            if st == "Heading 2":
                if not t.endswith(":"):
                    bad_h2.append(f"P{i}: '{t[:45]}'")
                if p.paragraph_format.left_indent and p.paragraph_format.left_indent > 0:
                    bad_h2.append(f"P{i} indented: '{t[:45]}'")
            elif st == "Normal":
                is_caption = t.startswith(("Figure ", "Table "))
                if not is_caption and len(t.split()) >= 12:
                    prose_lines.append(t)
                    ls = p.paragraph_format.line_spacing
                    if ls is not None and abs(float(ls) - 1.5) > 0.06:
                        bad_ls.append(f"P{i}={ls}")
                    if p.alignment not in (WD_ALIGN_PARAGRAPH.JUSTIFY, None):
                        bad_align.append(f"P{i}={p.alignment}")
            if st.lower().startswith("list") or t.lstrip().startswith(("•", "- ", "* ")):
                bullets.append(f"P{i}: '{t[:35]}'")

    blank_tables = []
    for ti, tbl in enumerate(doc.tables):
        row_txt = "".join(c.text.strip() for row in tbl.rows for c in row.cells)
        if not row_txt:
            blank_tables.append(ti)
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    scan_text(p.text.strip(), f"T{ti}")
                    body_lines.append(p.text.strip())
                    for r in p.runs:
                        inspect_run(r, p)

    if fonts and fonts != {"Times New Roman"}:
        fails.append(f"Invalid fonts found: {sorted(fonts)} (must be Times New Roman only)")
    if sizes and not sizes.issubset({12.0, 14.0}):
        fails.append(f"Font sizes must strictly be [12.0, 14.0]; found {sorted(sizes)}")
    if bullets:
        fails.append(f"Bullet points/list items found in prose ({len(bullets)}): {bullets[:4]}")
    if bad_ls:
        fails.append(f"Body paragraphs without 1.5 line spacing: {bad_ls[:5]}")
    if bad_align:
        warns.append(f"Non-justified body paragraphs (>=12 words): {bad_align[:5]}")
    if bad_h2:
        fails.append(f"Heading 2 formatting violations (flush-left + ':' required): {bad_h2[:5]}")
    if blank_tables:
        fails.append(f"Blank table(s) at index: {blank_tables}")
    if flag_hits:
        fails.append(f"Text/AI-tell/placeholder flags: {flag_hits[:8]}")
    if privacy_hits:
        fails.append(f"Text privacy/leak hits: {privacy_hits[:8]}")

    # Citations check
    refs_list = [t for t in texts[(ref_idx + 1) if ref_idx is not None else len(texts) : app_idx] if t]
    joined_body = "\n".join(body_lines)
    joined_refs = "\n".join(refs_list)

    if ref_style == "auto":
        ref_style = "ieee" if re.search(r"^\[\d+\]", joined_refs, re.M) else "harvard"

    urls = sorted(set(re.findall(r"https?://[^\s<>)\]]+", "\n".join(texts))))
    if ref_idx is not None:
        brief_leaks = [r for r in refs_list if re.search(r"\b(assignment brief|coursework brief|module brief|project brief)\b", r, re.I)]
        if brief_leaks:
            fails.append(f"Brief cited in References: {brief_leaks[:2]}")

    if ref_style == "ieee":
        first_seen_order = []
        for m in re.finditer(r"\[(\d+)\]", joined_body):
            num = m.group(1)
            if num not in first_seen_order:
                first_seen_order.append(num)
        body_cites = sorted(set(first_seen_order), key=int)
        ref_nums = sorted(set(re.findall(r"^\[(\d+)\]", joined_refs, re.M)), key=int)
        if not ref_nums:
            fails.append("IEEE style active but no numbered [N] entries found in References")
        elif body_cites != ref_nums:
            fails.append(f"IEEE citation mismatch: body={body_cites} vs refs={ref_nums}")
        elif first_seen_order != body_cites:
            fails.append(f"IEEE first-appearance order violation: seen={first_seen_order} vs expected={body_cites}")
    else:
        # Harvard sanity check: verify parenthetical (Author, 20XX) citations and non-empty alphabetical refs
        cites = re.findall(r"\(([A-Z][A-Za-z0-9 &.,'-]+?,\s*(?:19|20)\d{2}[a-z]?)\)", joined_body)
        if not cites:
            warns.append("Harvard style active but no standard '(Author, Year)' in-text citations matched regex")
        if not refs_list:
            fails.append("Harvard References section is empty")

    prose_words = sum(len(re.findall(r"\S+", x)) for x in prose_lines)
    all_para_words = sum(len(re.findall(r"\S+", x)) for x in texts if x)
    if word_limit and prose_words > word_limit:
        fails.append(f"Prose word count ({prose_words}) exceeds brief limit ({word_limit})")

    metrics = {
        "fonts": sorted(fonts),
        "sizes_pt": sorted(sizes),
        "tables": len(doc.tables),
        "ref_style": ref_style,
        "ref_count": len(refs_list),
        "urls_found": urls,
        "prose_words": prose_words,
        "all_para_words": all_para_words,
    }
    return fails, warns, metrics


def verify_live_urls(urls: list[str]) -> tuple[list[str], list[dict]]:
    """Check HTTP reachability of extracted Reference URLs."""
    warns, results = [], []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    for url in urls[:25]:
        status = None
        err = None
        for method in ("HEAD", "GET"):
            try:
                req = urllib.request.Request(url, method=method, headers=headers)
                with urllib.request.urlopen(req, timeout=8) as resp:
                    status = resp.status
                    break
            except urllib.error.HTTPError as he:
                status = he.code
                if method == "HEAD" and status in (403, 405):
                    continue
                err = str(he)
                break
            except Exception as exc:
                err = str(exc)
                break
        ok = status is not None and (200 <= status < 400 or status in (403,))
        if status == 404 or status == 410 or (status is None and err):
            warns.append(f"URL check issue ({status or err}): {url}")
        results.append({"url": url, "status": status, "ok": ok, "error": err})
    return warns, results


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Wahab assignment workspace and .docx deliverables.")
    parser.add_argument("--task-dir", required=True, type=Path)
    parser.add_argument("--docx", type=Path, default=None)
    parser.add_argument("--pages-dir", type=Path, default=None)
    parser.add_argument("--ref-style", choices=["auto", "ieee", "harvard"], default="auto")
    parser.add_argument("--word-limit", type=int, default=None)
    parser.add_argument("--allow-exec-summary", action="store_true")
    parser.add_argument("--student", action="append", default=[])
    parser.add_argument("--live-urls", action="store_true")
    parser.add_argument("--ocr", action="store_true")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    task_dir = args.task_dir
    if args.docx is None:
        cands = sorted((task_dir / "submit").glob("*.docx"))
        assert cands, f"No .docx found in {task_dir / 'submit'}"
        args.docx = cands[0]

    fails, warns = [], []
    with tempfile.TemporaryDirectory() as tmp:
        media_dir = Path(tmp) / "media"
        f1, w1, meta = check_metadata_and_xml(args.docx)
        f2, w2, media_info = check_media_and_extract(args.docx, task_dir / "evidence", media_dir)
        f3, w3, metrics = check_docx_rules(args.docx, args.ref_style, args.word_limit, args.allow_exec_summary, args.student)
        f4, w4, page_stats = scan_rendered_pages(args.pages_dir)

        ocr_summary: dict[str, str] = {}
        f5, w5 = [], []
        if args.ocr:
            fm, wm, om = run_ocr_privacy_scan(media_dir, "word_media")
            f5.extend(fm); w5.extend(wm); ocr_summary.update({f"media/{k}": v[:180] for k, v in om.items()})
            if args.pages_dir and args.pages_dir.exists():
                fp, wp, _ = run_ocr_privacy_scan(args.pages_dir, "rendered_pages")
                f5.extend(fp); w5.extend(wp)

        url_results = []
        w6 = []
        if args.live_urls and metrics["urls_found"]:
            w6, url_results = verify_live_urls(metrics["urls_found"])

        fails.extend(f1 + f2 + f3 + f4 + f5)
        warns.extend(w1 + w2 + w3 + w4 + w5 + w6)

    report = {
        "docx": str(args.docx),
        "verdict": "FAIL" if fails else "PASS",
        "failures": fails,
        "warnings": warns,
        "metrics": metrics,
        "media_count": len(media_info),
        "media": media_info,
        "page_count": len(page_stats),
        "pages": page_stats,
        "url_checks": url_results,
        "ocr_samples": ocr_summary,
        "metadata": meta,
    }

    if args.out:
        args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"=== WAHAB VERIFIER: {args.docx.name} ===")
    print(f"VERDICT: {report['verdict']} | FAILS: {len(fails)} | WARNS: {len(warns)}")
    print(f"METRICS: pages={report['page_count']} tables={metrics['tables']} media={len(media_info)} prose_words={metrics['prose_words']} ref_style={metrics['ref_style']} ({metrics['ref_count']} refs)")
    for w in warns:
        print(f"[WARN] {w}")
    for f in fails:
        print(f"[FAIL] {f}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
