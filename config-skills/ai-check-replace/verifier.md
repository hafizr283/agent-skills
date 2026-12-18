# Final Submission Verifier (`ai-check-replace`)

Run this full verification gate on the downloaded `.docx` **before** uploading to `academi.cx` (Step 5). Do not skip any item; if any check fails, fix it first and re-verify.

---

## 1. Screenshots, Media & Evidence Integrity
- **No personal / machine leaks in screenshots:** Inspect all screenshots (`word/media/*` or rendered pages) — verify there is NO personal name or local machine path (e.g., `hafiz`, `hafizr283`, `C:\Users\hafiz\...`, personal WhatsApp/Chrome tabs, or unrelated student names) unless it is the actual client/student name on the brief.
- **No messed-up or missing screenshots:** Compare against the original `.docx` and the task folder's evidence — verify every screenshot is intact, readable, properly cropped, in the exact right section, and paired with the correct caption.
- **Evidence matches report:** Verify numbers, IPs, hashes, timestamps, and findings in the prose/tables match the actual evidence in the workspace (e.g., PCAP, scripts, logs, screenshots).

## 2. Structure & Formatting (`make_humanize_text.txt`)
- **Cover Page:** University logo/image spot present; correct student name, student ID, module/tutor details.
- **Order:** `Executive Summary` appears **before** `Table of Contents`; `Table of Contents` is present and updated.
- **Typography & Spacing:**
  - `1.5` line spacing throughout.
  - `Times New Roman` (or formal MS Word font) strictly in two sizes: **14 pt bold** for main headings; **12 pt bold** for subheadings; **12 pt regular** for body text.
  - **Subheadings:** Flush-left (no bullet dots or list indentation), ending with a colon `:` (no full stop `.`).
  - **Body Alignment & Color:** Justified alignment; no colored body text.
- **Tables:** Basic bluish MS Word table styling, intact, properly aligned, no blank tables.
- **Punctuation:** **0** em-dashes (`—`); replace with commas (`,`) if found.
- **Word Count:** Check against the assignment brief limit (target **200–300 words lower** than the brief limit, unless minimal-change rule prevents inflating).

## 3. References & Appendices
- **New Page:** `References` starts on a new page (`page break`).
- **Harvard Style & Validity:** All in-text citations match the reference list in Harvard style; references are real/verifiable (no broken fields, no `date_unavailable`, no `[insert...]` or missing authors/years).
- **No Brief Leaks:** The university assignment brief / coursework brief is **never** cited in References or included in Appendices.

## 4. AI-Tell, Language & Submission Artifacts
- **No AI-flag phrasing or robotic tells:** Scan for meta-AI phrases (`as an AI`, `delve into`, `tapestry of`, `ever-changing landscape`, `underscores the importance`, etc.).
- **No StealthWriter garbles or broken transitions:** Check for awkward/nonsensical word swaps (e.g., wrong nouns/verbs, stray quotes, broken sentences) and fix using ONLY minimal surgical edits (delete a few words/sentence or swap 1–2 words; never rewrite paragraphs).
- **No submission artifacts:** Remove any embedded word counts (`Word count: ...`), placeholders (`TODO`, `TBD`, `[Insert...]`), `date_unavailable`, or author/creator metadata leaks in `.docx` properties.

## 5. Quick Automated Pre-Check (Optional Helper)
You may run the local script as a fast first pass, then complete the visual/content checks above manually:
```powershell
python C:\Users\hafiz\.gemini\config\skills\ai-check-replace\verifier.py "<final.docx>" --orig "<original.docx>"
```
