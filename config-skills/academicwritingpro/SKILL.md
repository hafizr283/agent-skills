---
name: academicwritingpro
description: >-
  End-to-end autonomous academic assignment workflow for Nazmul Huda /
  AcademicWritingPro WhatsApp tasks: fetch client messages & attachments via
  wacli, build verified evidence/screenshots locally (evidence only), draft
  report via Claude using the agent-browser skill (persistent WMI daemon), run ai-check-replace (StealthWriter
  Level 10 / Ghost 5.2 Pro), hard-replace in the same Claude chat, run
  verifier.py & format/audit per make_humanize_text.txt, verify <10% AI score
  on academi.cx, and send final submission deliverables to owner WhatsApp
  (self_jid).
---

# AcademicWritingPro Workflow

Use this skill when a WhatsApp task arrives from Nazmul Huda or an AcademicWritingPro client. Work **fully autonomously** from start to finish:
- **Never** end your turn with a question or pause waiting for clarification. If a minor detail is missing, pick the most reasonable default and record the assumption.
- **Never** send WhatsApp messages directly to the **client**. Final submission deliverables are sent **only** to the **owner's `self_jid`** (`8801995465031@s.whatsapp.net`).
- **Role boundary:** Antigravity builds **evidence only** in Step 1. **Never** skip Claude drafting (Step 2), StealthWriter `ai-check-replace` (Step 3), same-chat Claude replacement (Step 4), or `verifier.py` (Step 5) by drafting/finishing the `.docx` silently on your own.

## Step 0: Intake via `wacli`
1. Fetch the client's recent messages and download any attachments (brief PDF, `.docx`, `.zip`/`.rar`, voice notes, images) using the `wacli` skill (`wacli messages list --chat <JID> --read-only` and `wacli media download`). Note any client-specific instructions (e.g., referencing style such as **IEEE** vs **Harvard**, deadline, or student details).
2. Always organize tasks into `E:\insight\academicwritingpro\all works\<task_folder>\` (for AcademicWritingPro tasks) or `E:\insight\all works\<task_folder>\` (for direct Nazmul Huda / Insight projects), never inside `e:\wahab\`, using strictly **4 top-level folders**:
   - `requirement/` — client brief, student details, class docs, voice notes, images, and WhatsApp instructions
   - `evidence/` — all locally built technical files, code, databases, simulations, screenshots, and `SUMMARY.md`
   - `submit/` — **only** final ready-to-submit deliverables (`.docx`, `.pdf`, `.accdb`, `.wbpz`, etc.)
   - `verifier_checklist/` — concise `checklist.md` (requirements, writing/formatting, `verifier.py`, and AI-check status), AI reports, and intermediate files (`work/drafts/`, `work/after_ai_remove/`)

## Step 1: Technical Work & Evidence ONLY (Antigravity Local)
1. Read the assignment brief, rubric, word limit, and requirements carefully.
2. **Real Software & Non-Headless GUI Rule:** If any required software (e.g., MS Access, CAD, CFD, Figma, Packet Tracer) is missing on the machine, install it properly before building evidence instead of faking outputs. Always prefer **visible, real GUI workflows** over headless/synthetic mockups — operate the actual software window and capture clean, natural screenshots just as a real user would (never fabricate fake GUI plots via matplotlib/HTML when real software screenshots are expected).
3. Execute all required technical work locally (databases, scripts, analysis, simulations, real GUI screenshots, charts, tables, verified real academic references matching the client-requested style or Harvard by default).
4. Save all artifacts and screenshots in `evidence/` and write `evidence/SUMMARY.md` (see `build_local_evidence_prompt` in `E:\insight\academicwritingpro\automation\prompts.py`).
5. Do **not** substitute a locally scripted `.docx` for Step 2 (Claude drafting).

## Step 2: Mandatory Draft Report via Claude (`claude.ai`)
1. Always use the **`agent-browser` skill** (`C:\Users\hafiz\.agents\skills\agent-browser\SKILL.md`) instead of the `browser` subagent (`chrome_devtools` MCP can stall on remote debugging handshakes). Start/attach a persistent WMI daemon (`--session claude-live --cdp $ws --pin-tab --idle-timeout 0`) using `DevToolsActivePort` so live Chrome sessions stay authenticated without repeated popups.
2. Open a new chat on `https://claude.ai` via `agent-browser` and send the `build_claude_draft_prompt` structure (from `E:\insight\academicwritingpro\automation\prompts.py`) with the brief summary, `evidence/SUMMARY.md`, student details, client-requested citation style (**IEEE** if requested, otherwise **Harvard**), and `C:\Users\hafiz\OneDrive\Desktop\make_humanize_text.txt` rules (100–200 words below brief limit, Times New Roman 14pt/12pt, 1.5 spacing, colon subheadings, no em-dashes `—`, References on a new page).
3. Download/save the generated draft `.docx` into `verifier_checklist/work/drafts/`.
4. **Light Post-Claude Draft Verification (before Step 3):** Do a quick sanity check on the downloaded draft `.docx` (structure/TOC, all required sections/objectives, SQL/code blocks, table/query accuracy against `evidence/SUMMARY.md`, figure anchors/images, and real citations) before investing time in StealthWriter:
   - If the draft is mostly solid (0–2 minor slips fixable later in Step 5), proceed immediately to Step 3.
   - If major sections, code/SQL outputs, or required evidence anchors are missing or broken, fix or regenerate in the same Claude chat *before* running StealthWriter so the pipeline does not have to be repeated.
5. If login/CAPTCHA or Chrome `"Allow remote debugging?"` blocks `agent-browser`, STOP only that browser step, report the exact blocker honestly (never click/bypass permission/security prompts or CAPTCHAs), and never fabricate completion.

## Step 3: Mandatory `ai-check-replace` — Humanize via StealthWriter
1. Always load and follow `C:\Users\hafiz\.gemini\config\skills\ai-check-replace\SKILL.md` using `agent-browser` (`--session claude-live`).
2. Extract narrative prose blocks (keeping Cover, TOC, Code, References, Appendices untouched; see `E:\insight\academicwritingpro\automation\docx_engine.py`).
3. Open `https://stealthwriter.ai` via `agent-browser`, select **`Level 10`** and **`Ghost 5.2 Pro`** (or best available Ghost model), paste the prose batches, and capture the exact verbatim humanized output + StealthWriter human score.

## Step 4: Hard Replace in the Same Claude Chat
1. Return to the **same** `claude.ai` chat from Step 2.
2. **Neutral copy-paste rule:** **Never** mention `StealthWriter`, `humanize`/`humanized`, `AI removal`, `AI detector`, or detection scores in the Claude prompt, file header, or filename. Use neutral filenames (e.g., `revised_text.md`, `*_Revised.docx`) and paste/attach the replacement text directly with `build_claude_replace_prompt` (`1. replace the docx with the text in required place. don't correct anything...` + `make_humanize_text.txt` formatting rules). Do **not** rewrite or paraphrase the replacement prose.
3. Download the updated `.docx` into `verifier_checklist/work/after_ai_remove/`.

## Step 5: Local Formatting, Word COM Finalization & `verifier.py` Gate (`make_humanize_text.txt`)
1. Audit formatting (`1.5` line spacing throughout including figure captions, Times New Roman `14 pt` bold / `12 pt` bold flush-left colon subheadings / `12 pt` justified body, basic bluish MS Word tables, 0 em-dashes, no placeholders/word counts, no assignment brief in References/Appendix, word count below brief limit, requested citation style exact 1:1 match). Fix any StealthWriter garbles with minimal 1–2 word surgical edits only.
2. **Word COM Finalization (mandatory before `STATUS: DONE`):** Never leave automatable Word steps pending for the user. Run PowerShell MS Word COM (`$word.Visible = $false; $word.DisplayAlerts = 0; $word.AutomationSecurity = 3`) to run `$doc.Repaginate()`, `$doc.TablesOfContents.Item(1).Update()`, `$doc.Fields.Update()`, `$doc.TablesOfContents.Item(1).UpdatePageNumbers()`, save the `.docx`, and export the required **final `.pdf`** (`ExportAsFixedFormat(..., 17, ...)`) into `submit/` whenever the brief requires PDF (or as the submission-ready export). Visually inspect key rendered PDF pages (cover, TOC, equations/tables, figures, References, Appendix).
3. Run:
   ```powershell
   python C:\Users\hafiz\.gemini\config\skills\ai-check-replace\verifier.py "<final.docx>" --orig "<original.docx>"
   ```
   *(Note: if Word COM merges adjacent 1-row equation layout tables or inserts 1 blank paragraph after the TOC, verify visually in the exported PDF that all equations, tables, and screenshots are intact.)*
4. Fix every real `[FAIL]` before proceeding to Step 6.

## Step 6: `academi.cx` AI Check (`< 10%` Gate)
1. Open `https://academi.cx` via `agent-browser` (`--session claude-live`) and upload the final `.docx`, saving the report and short `checklist.md` inside `verifier_checklist/`.
2. **Strict `STATUS: DONE` Ready-to-Submit Gate:** Copy **only** the final deliverables (`.docx` + required `.pdf`/exports) to `submit/`. You may mark **`STATUS: DONE` ONLY** when every brief requirement is complete and ready to submit (only client-supplied **Student Name / Student ID** may remain blank). If **any** automatable step (TOC Update Field, final PDF export, required formatting/plots) is unfinished, finish it first. If an external dependency cannot be completed due to missing client/university login or credentials (e.g., university **SharePoint** link, `academi.cx` login/free-tier limit, or AI score >= 10%), do NOT fabricate it or leak personal accounts (e.g., owner's personal OneDrive/email) — report the exact blocker honestly and mark **`STATUS: PARTIAL`**.

## Step 7: Deliver Final Submission Files to Owner (`self_jid`)
1. Always send the final submission deliverables (`.docx` + any required export such as `.png`, `.pdf`, or Figma share link — **never** raw `.html`, `.css`, or `.py` source files unless requested) directly to the **owner's WhatsApp `self_jid`** (`8801995465031@s.whatsapp.net`) via `wacli send file` (spaced 10–15 s apart) so the owner can inspect and verify the work immediately.
2. **Never** send any message or file to the client JID.

## Final Output Format
End your response with a concise summary for the owner:
- Client & task folder path
- Output `.docx` (and export) paths + confirmation they were sent to owner WhatsApp (`self_jid`)
- StealthWriter score, `verifier.py` result, and `academi.cx` AI percentage (or exact blocker)
- Any assumptions made (including whether Claude drafting was blocked or completed)
- `STATUS: DONE | PARTIAL | BLOCKED`
