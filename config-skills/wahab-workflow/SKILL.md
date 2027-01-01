---
name: wahab-workflow
description: Workflow for Abdul Wahab's academic freelance assignments — WhatsApp intake (texts, PDFs, voice notes), evidence-first builds, MS Word COM formatting, referencing rules, delivery, and payment sheet updates in e:\wahab\Wahab_Payment_Sheet.xlsx.
---

# Wahab Assignment Workflow

## 1. Intake & Workspace
- Sync WhatsApp with `wacli sync --once --download-media --idle-exit 5s` and find Wahab's chat via `wacli chats list --query "wahab"`.
- Inspect all messages, PDFs, screenshots, AND voice notes (`.oga`/`.ogg` via `read_file`) to catch hidden brief overrides, referencing styles, student details, and payment rates. Always run one fresh `wacli messages list --chat <jid> --limit 10` check right before generating the final `.docx` in case the client sent a cover sheet, Name/ID, or late override while evidence tasks were running.
- Create sequential task folders in `e:\wahab\ass<N>\` (strictly for Abdul Wahab tasks; Insight / AcademicWritingPro / Nazmul Huda tasks must go into a separate dedicated folder under `E:\insight\academicwritingpro\<client_or_id>\`) with `inputs/`, `evidence/`, `submit/`, and `student_info.txt`.

## 2. Evidence-First Build
- Analyze real datasets or run actual code/browser checks before drafting; generate verified 200-DPI charts, summary tables, and plenty of distinct software/evidence screenshots (**5–7+ real screenshots** covering boards, detail views, summary charts, and verification — never skimp with just 1–3 screenshots) in `evidence/`.
- **Real, readable screenshots only:** Every screenshot must be an authentic capture (real browser/app UI or real terminal window) with **no synthetic banners, custom headers, or extra explanatory titles added inside the image** — put titles and context strictly in the Word figure caption. Split tall or dense terminal/log outputs into separate, compact, focused screenshots (~15–25 lines each) so every line remains sharp and clearly legible inside the Word document.
- Build companion `.xlsx` workbooks in `submit/` whenever Excel analysis is part of the task.
- Include an **Appendix** after References containing the dataset link and real verification screenshot(s) when datasets or live tools are used.
- **Technical diagrams (`draw.io` over `matplotlib`/Word shapes):** Whenever an IT/engineering report needs **System Architecture diagrams, Crow's Foot ERDs (`shape=table` + `ERmandOne`/`ERoneToMany`/`ERzeroToMany`/`ERzeroToOne`), flowcharts, or roadmaps**, generate genuine `.drawio` XML (`mxGraphModel`), render cleanly via `viewer.diagrams.net/?lightbox=1` in `agent-browser`, save both the editable `.drawio` source and cropped crisp PNG in `evidence/`, and embed in `.docx` with the `Figure X:` caption **centered below** the diagram (`keep_with_next=True` on the image paragraph). Use native Word Drawing Canvas (`AddCanvas`) only when a client explicitly prefers editable Word shapes.
- **Visual clarity & redesign loop inside `.docx`:** When visually inspecting rendered Word pages (`EnhMetaFileBits` PNGs), check every diagram, screenshot, and embedded text label for crisp legibility at document scale — zero clipped text, zero cramped fonts, zero overlapping arrows or boxes. If any figure or screenshot text is hard to read or visually cluttered inside the Word page, adjust box dimensions, shape spacing, font size/wrapping, or redesign the diagram/capture layout and re-render until cleanly readable.
- Skip StealthWriter or Claude browser automation unless the user explicitly asks for them.

## 3. Word `.docx` Formatting & Word COM Finalization
- Follow `C:\Users\hafiz\OneDrive\Desktop\make_humanize_text.txt` plus user rules: **no university logo** on cover page (unless the client/Wahab explicitly sends an official institution cover sheet PDF/template to replicate, in which case reproduce that cover sheet accurately with the supplied logo/declaration and filled student/unit fields), **no Executive Summary** unless requested, fill verified student Name/IDs or leave clean blank gaps (never dummy placeholders).
- Typography & layout: `Times New Roman`, black text, `1.5` line spacing, **strictly two font sizes across the entire document** — 14 pt bold for `Heading 1` (and cover title lines), and 12 pt for everything else (including flush-left `Heading 2` ending with `:`, 12 pt justified body, all table cells, table/figure captions, TOC, references, and footers); zero bullet points or list indentation in body prose, bluish MS Word tables, Australian English/context, **~8–10% below** the brief's word limit (staying safely inside the `-10%` floor), zero em-dashes (`—`), zero `Word Count:` lines.
- Add native MS Word TOC field (dotted leaders + real page numbers) and `PAGE` footer hidden on Page 1 (`different_first_page_header_footer = True`).
- **Finalize & preview directly via PowerShell Microsoft Word COM (no PDF needed for visual inspection)**: attach via `[Runtime.InteropServices.Marshal]::GetActiveObject("Word.Application")` if Word is already open (or spawn hidden `$word.Visible = $false; $word.DisplayAlerts = 0; $word.AutomationSecurity = 3` and quit only if spawned here). Update TOC/fields, save `.docx`, then call `$doc.Repaginate()` and render every page directly from Word's layout engine (`$doc.ActiveWindow.Panes.Item(1).Pages.Item($i).EnhMetaFileBits`) scaled to `1100` px wide PNG in `scratch/` (~1–2s, avoids `ExportAsFixedFormat` hangs when Word is busy/open). Always wrap Word COM in a 15–20s watchdog and close/quit with `[ref]0`.
- Visually inspect every rendered page PNG via `read_file` and add `keep_with_next` or spacing tweaks to eliminate orphan headings/captions, awkward page splits, or missing TOC numbers before delivery.

## 3B. Mandatory Verifier Subagent Gate (`wahab-verifier`, Up to 3 Auto-Fix Rounds)
- **Always** invoke the independent `wahab-verifier` subagent (follow [VERIFIER.md](file:///C:/Users/hafiz/.gemini/config/skills/wahab-workflow/VERIFIER.md)) **after** building and Word-COM-rendering the `.docx`, before delivery or final user report:
  1. Register `wahab-verifier` via `define_subagent` (`EnableWriteTools=true`) if not yet defined in the conversation, then launch via `invoke_subagent`.
  2. The verifier runs `python C:\Users\hafiz\.gemini\config\skills\wahab-workflow\scripts\verify_wahab_task.py --task-dir <e:\wahab\assN> --pages-dir <rendered_png_dir> --live-urls --ocr`, visually inspects rendered PNGs and `word/media/*` images via `read_file`, audits brief/rubric requirements and evidence-to-report facts, and writes `e:\wahab\ass<N>\verifier_report.md` with `VERDICT: PASS | FAIL`.
  3. If `VERDICT: FAIL`, fix every reported defect, re-render via Word COM, and message the same `wahab-verifier` subagent via `send_message` to re-verify (**max 3 rounds total**). If still `FAIL` after Round 3, stop and report exact blockers without sending.
  4. Proceed to Section 5 Delivery **only after** `e:\wahab\ass<N>\verifier_report.md` passes (`VERDICT: PASS`).

## 4. Referencing Policy
- Default to **Harvard** style (`(Author, Year)` in-text + alphabetical References on a new page).
- **Override immediately** whenever the brief or Wahab specifies another style (e.g., IEEE `[1], [2]` in order of first appearance, APA 7th).
- Enforce 100% 1-to-1 match between in-text citations and References, authentic specific plain `https://...` URLs (zero tracking params like `utm_source=chatgpt.com`), and never cite the assessment brief in References or Appendix.

## 5. Delivery & Payment Tracking
- Send final files via `wacli send file` (with `--post-send-wait 5s`) only after user confirmation (space multiple files ~15s apart). Send **only** the required submission file(s) with a brief identifying caption — no extra commentary or unnecessary follow-up text. Before sending, verify sync: if `wacli sync --follow` is already running, let it handle sync (`wacli send` works alongside `--lock-wait`); otherwise run `wacli sync --once --download-media --idle-exit 5s` first and after sending.
- After every delivered task, update `e:\wahab\Wahab_Payment_Sheet.xlsx`: add the next SL row above the Total row (preserving styles, borders, yellow TBD fills, and shifting the Total row `A..E` merged range down instead of leaving it on the new row), update the Total `=SUM(F3:F<last>)` formula and Confirmed/TBD counts, and verify with `openpyxl`.
