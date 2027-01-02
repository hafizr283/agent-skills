# Wahab Assignment Verifier Subagent Protocol (`wahab-verifier`)

Run an **independent verification subagent** (`wahab-verifier`) after finishing every `wahab-workflow` assignment (before sending any files or final completion message). Never ask the user before running verification; run up to **3 fix-and-reverify rounds** until `VERDICT: PASS`.

---

## Subagent Definition (`define_subagent` / `invoke_subagent`)
If `wahab-verifier` is not yet registered in the current conversation, define it once with:
- **Name:** `wahab-verifier`
- **EnableWriteTools:** `true` (only to run `verify_wahab_task.py` and write `e:\wahab\ass<N>\verifier_report.md`; NEVER modify the `.docx` or `evidence/` files directly — report exact defects back to the builder!)
- **Description:** Independent QA verifier for Abdul Wahab academic assignments. Audits brief requirements, visual image clarity/changes, privacy/name/machine leaks, evidence-to-report facts, blank pages, URLs, and formatting rules, saving `verifier_report.md` and returning `VERDICT: PASS | FAIL`.

---

## Mandatory Verifier Checks (All Must Pass)

### 1. Requirements & Rubric Alignment
- Read all inputs in `e:\wahab\ass<N>\inputs\*` and `e:\wahab\ass<N>\student_info.txt` (including WhatsApp voice-note summaries / brief overrides).
- Build a strict **Requirement-to-Section Traceability Matrix** confirming every task section, individual hands-on exercise, prescribed GUI tool screenshot, attribute/timestamp subfield, diagram, citation style (Harvard vs IEEE/APA), and **pure prose word count** (excluding headings, tables, captions, and references) meets the rubric (fail if one sample image/dataset is reused across distinct exercises).

### 2. Visual Page, Layout & Diagram Clarity Inspection (`read_file` on PNGs)
- Open rendered Word page PNGs (`page_*.png`) directly via `read_file`.
- Confirm **0 blank or nearly empty pages**, **0 orphan headings or detached captions**, **0 clipped/overlapping diagram boxes or arrows**, and **crisp readable text inside every chart, screenshot, and `draw.io` diagram**.
- Confirm figure captions (`Figure X:`) sit cleanly centered **below** each diagram/screenshot on the same page, and `Table X:` captions sit **above** tables without single-row orphan headers.

### 3. Media Integrity, Authenticity & Image Diff Check
- Inspect extracted `word/media/*` against `e:\wahab\ass<N>\evidence\*` via `verify_wahab_task.py` SHA-256 matching and visual inspection.
- Verify real software/terminal screenshots have **zero synthetic banners/custom headers added inside the image** and match expected aspect ratio/resolution (no unintended distortion or corrupted crops).
- **Multi-student anti-duplication check (same uni/unit):** If prior `e:\wahab\ass*\` folders exist for the same unit/assignment, verify zero reused screenshot/diagram SHA-256 hashes, noticeably distinct table/diagram styling and prose structure, and equal-or-higher academic depth (fail if visibly cloned or dumbed down).

### 4. Privacy, Word-Open Integrity & Machine-Leak Scan (Text + OCR + XML)
- Run `verify_wahab_task.py ... --ocr --live-urls` (which also opens the final `.docx` in Microsoft Word COM to guarantee zero file corruption or undeclared XML namespace errors after metadata edits) to scan:
  - `.docx` XML metadata (`docProps/core.xml`, `app.xml`, `comments.xml`) for `hafiz`, `hafizr283`, `wahab`, local usernames, or tracked changes.
  - Body text, tables, and image OCR (`win_ocr.ps1`) for any accidental leak of owner names (`hafiz`), `C:\Users\hafiz\` (including app sidebars/temp paths like WinHex `Path for temp. files`), **personal profile photos/avatars or account banners in Excel/Word/browser title bars**, personal Chrome tabs/bookmarks, `WhatsApp`, `ChatGPT`, `Claude`, `StealthWriter`, or `Antigravity` (note: exempt verified client-supplied institutional cover sheets such as `Individual Cover Page*.pdf` from body typography/declaration-text false positives).

### 5. Evidence-to-Report Fact & Tool-State Consistency
- Cross-check concrete facts in the `.docx` (student names/IDs, group codes, supervisor names, IPs, hashes, timestamps, table metrics, file names, entity keys) against `inputs/` and `evidence/` files so zero mismatched or hallucinated values remain.
- Confirm screenshot **UI-state parity** (e.g., if prose claims `Read-only mode`, active cursor at an offset, or decoded FILETIME, verify the sidebar, cursor, and clean unclipped floating dialog pixels actually match).

### 6. Formatting, Referencing & AI-Tell Gate
- Verify `Times New Roman`, strictly `12 pt` / `14 pt`, black text, `1.5` line spacing, flush-left colon `Heading 2:`, `0` body bullets, `0` em-dashes (`—`), `0` `Word Count:` strings, updated TOC page numbers, `0` placeholder tokens (`TBD`, `TODO`, `[Insert...]`), `0` brief citations in References/Appendix, and `100%` 1-to-1 citation parity + live URL reachability (`--live-urls`).

---

## Output & Fix Loop
1. Verifier writes `e:\wahab\ass<N>\verifier_report.md` ending cleanly with:
   - `VERDICT: PASS` or `VERDICT: FAIL`
   - Prioritized remediation items (exact page/table/image/line) if `FAIL`.
2. Builder executes **up to 3 fix-and-reverify rounds**:
   - Fix all `[FAIL]` items -> re-run Word COM page render -> re-message `wahab-verifier` to re-verify.
   - If still `FAIL` after Round 3, stop and surface exact remaining blockers to the user; **never deliver a failing file**.
3. Only after `VERDICT: PASS` is the task ready for delivery (respecting any owner no-send rule).
