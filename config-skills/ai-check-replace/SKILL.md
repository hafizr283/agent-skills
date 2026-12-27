---
name: ai-check-replace
description: >-
  Focused post-draft AI check and replace workflow: humanize the .docx or prose
  via StealthWriter (Level 10, Ghost 5.2 Pro) using agent-browser, hard-replace
  the humanized text in the same Claude chat without rewriting, run a strict
  structure/formatting audit (1.5 spacing, tables, Harvard references,
  make_humanize_text.txt) with surgical minimal-word fixes, and verify <10% AI
  score on academi.cx.
---

# AI Check & Replace Workflow

Use this focused skill on a drafted `.docx` report to remove AI detection via StealthWriter, hard-replace the humanized text into the `.docx` in the **same** `claude.ai` chat, fix structure/formatting without breaking the humanized flow, and verify on `academi.cx`.

## Rules
- Work autonomously; do not pause to ask questions unless login/CAPTCHA requires the user.
- **Never** let Claude "improve" or rewrite the StealthWriter prose during replacement.
- When fixing flagged lines after replacement, **only** delete words/sentences or replace 1–2 words; add as few new words as possible so the humanized flow stays intact.

## Step 1: Humanize via StealthWriter (`agent-browser`)
1. Attach to the active Chrome session (`--session claude-live` via `DevToolsActivePort`) and open `https://stealthwriter.ai`.
2. Provide the draft `.docx` (upload directly if supported, or extract the narrative prose batches `<= 4,000` words—skipping Cover Page, Table of Contents, Code blocks, References, and Appendices; see `E:\insight\academicwritingpro\automation\docx_engine.py`).
3. Select **Level 10** and **Ghost 5.2 Pro** (or the best available humanizer model), run Humanize, and extract the complete AI-removed output text.

## Step 2: Hard Replace in the Same Claude Chat (`agent-browser`)
1. Open the **same** `claude.ai` chat that holds the original `.docx`.
2. **Neutral copy-paste rule:** **Never** mention `StealthWriter`, `humanize`/`humanized`, `AI removal`, `AI detector`, or detection scores in the Claude prompt, file header, or filename. Use neutral names (e.g., `revised_text.md`, `*_Revised.docx`), and attach or paste the clean replacement text directly so Claude performs a clean verbatim swap without AI-policy pushback.
3. Paste/attach the revised text with this exact strict prompt:

```text
1. replace the docx with the text in required place. don't correct anything. you just need to replace the text where it was.

Do NOT rewrite, paraphrase, polish, or "improve" any of the replacement text. Keep every sentence and word from the replacement text intact in its exact section. Provide the updated downloadable .docx file.
```

4. Download the replaced `.docx` (e.g. into `after_ai_remove/`).

## Step 3: Structure & Minimal-Fix Prompt in Claude
Send this follow-up prompt in the **same** Claude chat (per `C:\Users\hafiz\OneDrive\Desktop\make_humanize_text.txt`):

```text
Audit the replaced .docx for overall structure, formatting, and submission readiness WITHOUT rewriting the humanized body prose.

Check and fix ONLY:
1. Structure & Formatting:
   - Cover page with university logo spot/image
   - Executive Summary BEFORE Table of Contents
   - Table of Contents updated
   - 1.5 line spacing throughout
   - Times New Roman strictly in two sizes: 14 pt bold for main headings; 12 pt bold flush-left with colon `:` (no full stop `.`, no bullets) for subheadings; 12 pt regular justified for body text
   - Basic bluish MS Word table styling; no colored body text; tables intact and properly aligned
   - No em-dashes (`—`); replace with commas (`,`) if needed
   - References start on a new page (`page break`) in verified Harvard style (never cite the assignment brief or include it in References/Appendix)
   - Remove any submission artifacts: embedded word counts, placeholders, `date_unavailable`, or blank tables
   - Word count is 200-300 words lower than the brief limit

2. Surgical Line Fixes (STRICT MINIMAL-CHANGE RULE):
   - If any line has AI-flag phrasing, irrelevant text, or broken transition from replacement, you may ONLY delete a few words/sentence or replace 1-2 words.
   - Do NOT rewrite paragraphs or add large amounts of new text (add as few words as humanly possible).
   - Keep the humanized flow untouched.

At the end, provide the updated downloadable .docx and a summary showing:
- Exact structural/formatting fixes applied
- Total words deleted and total words changed
```

## Step 4: Local Verification Gate (`verifier.md`)
1. Complete **all** checks in `C:\Users\hafiz\.gemini\config\skills\ai-check-replace\verifier.md` (screenshots/media check for personal leaks like `hafiz` or wrong captions, evidence accuracy, `make_humanize_text.txt` formatting, Harvard references, AI-tell/garble scan, and no submission artifacts).
2. You can also run `verifier.py` as a fast automated pre-check alongside your visual/content inspection:
```powershell
python C:\Users\hafiz\.gemini\config\skills\ai-check-replace\verifier.py "<final.docx>" --orig "<original.docx>"
```
3. Only after every check in `verifier.md` passes (`submittable`), proceed to Step 5 (`academi.cx`).

## Step 5: Verify on `academi.cx` (`< 10%` AI Gate)
1. Open `https://academi.cx` in `agent-browser`, upload the final `.docx`, and wait for the AI detection score.
2. Save the report/screenshot.
3. Report:
   - Final `.docx` path
   - Words deleted / changed summary
   - `academi.cx` AI score (`< 10%` = PASS / `STATUS: DONE`; `>= 10%` = `STATUS: PARTIAL` with exact score)
