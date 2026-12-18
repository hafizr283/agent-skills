---
name: academicwritingpro
description: >-
  End-to-end autonomous academic assignment workflow for Nazmul Huda /
  AcademicWritingPro WhatsApp tasks: fetch client messages & attachments via
  wacli, build verified evidence/screenshots locally, draft report via Claude
  (agent-browser), humanize via StealthWriter, replace in same Claude chat,
  format/audit per make_humanize_text.txt, and verify <10% AI score on academi.cx.
---

# AcademicWritingPro Workflow

Use this skill when a WhatsApp task arrives from Nazmul Huda or an AcademicWritingPro client. Work **fully autonomously** from start to finish:
- **Never** end your turn with a question or pause waiting for clarification. If a minor detail is missing, pick the most reasonable default and record the assumption.
- **Never** send WhatsApp messages directly to the client. `wa_remote_agent` will forward your final summary to the owner (`self_jid`).

## Step 0: Intake via `wacli`
1. Fetch the client's recent messages and download any attachments (brief PDF, `.docx`, `.zip`/`.rar`, voice notes, images) using the `wacli` skill (`wacli messages list --chat <JID>` and `wacli media download`).
2. Create a clean task folder under `E:\insight\academicwritingpro\` (or work in the active task folder) with `brief/`, `evidence/`, `drafts/`, `after_ai_remove/`, `academi_cx_reports/`, and `submission_pack/`.

## Step 1: Technical Work & Evidence (Antigravity Local)
1. Read the assignment brief, rubric, word limit, and requirements carefully.
2. Execute all required technical work locally (scripts, analysis, simulations, screenshots, charts, tables, verified Harvard references).
3. Save all artifacts and screenshots in `evidence/` and write `evidence/SUMMARY.md` (see `build_local_evidence_prompt` in `E:\insight\academicwritingpro\automation\prompts.py`).

## Step 2: Draft Report via Claude (`agent-browser`)
1. Connect to live Chrome using the `agent-browser` skill (`--session claude-live` via `DevToolsActivePort`).
2. Open a new chat on `https://claude.ai` and send the `build_claude_draft_prompt` structure (from `E:\insight\academicwritingpro\automation\prompts.py`) with the brief summary, `evidence/SUMMARY.md`, student details, and `C:\Users\hafiz\OneDrive\Desktop\make_humanize_text.txt` rules (100–200 words below brief limit, Times New Roman 14pt/12pt, 1.5 spacing, colon subheadings, no em-dashes `—`, Harvard references on a new page).
3. Download or save the generated draft `.docx` into `drafts/`.

## Step 3: Humanize via StealthWriter (`agent-browser`)
1. Extract narrative prose blocks (keeping Cover, TOC, Code, References, Appendices untouched; see `E:\insight\academicwritingpro\automation\docx_engine.py`).
2. Open `https://stealthwriter.ai` in `agent-browser`, select `Level 10` / `Ghost 5.2 Pro` (or best available humanizer mode), paste the prose batches, and capture the humanized output.

## Step 4: Replace & Format in Same Claude Chat (`agent-browser`)
1. Return to the **same** `claude.ai` chat from Step 2.
2. Send the `build_claude_replace_prompt` instruction (`1. replace the docx with the text in required place. don't correct anything...` + `make_humanize_text.txt` formatting rules) with the StealthWriter humanized blocks.
3. Download the updated `.docx` into `after_ai_remove/`.

## Step 5: Local Formatting & Audit (`make_humanize_text.txt`)
1. Verify formatting, references (no assignment brief in References/Appendix, no placeholders, no em-dashes), and word count (100–300 words under brief limit). Use `E:\insight\academicwritingpro\automation\docx_engine.py` helpers if helpful.

## Step 6: `academi.cx` AI Check (`< 10%` Gate)
1. Upload/check the final `.docx` on `https://academi.cx` using `agent-browser` and save the report in `academi_cx_reports/`.
2. **If AI score < 10%:** copy the final `.docx` to `submission_pack/` and mark `STATUS: DONE`.
3. **If AI score >= 10%:** do NOT loop endlessly; report the exact AI percentage achieved, the report path, and `STATUS: PARTIAL` in your final summary so the owner can review.

## Final Output Format
End your response with a concise summary for the owner:
- Client & task folder path
- Output `.docx` path
- `academi.cx` AI percentage (and whether `< 10%` passed)
- Any assumptions made
- `STATUS: DONE | PARTIAL | BLOCKED`
