## Self-Improving Skills & Rules

When you resolve a recurring failure, missing prerequisite, or non-obvious quirk in a user skill, tool, or project workflow—and the fix is verified and broadly reusable—proactively persist it without waiting to be asked:

- **Target the right user-editable file**: update `~/.gemini/config/skills/<name>/SKILL.md`, `~/.agents/skills/<name>/SKILL.md`, or workspace `.agents/` rules/skills. Never edit read-only `builtin/` files; put global overrides in `~/.gemini/config/` if needed.
- **Keep additions minimal and general**: add only a few concise lines of verified commands, flags, or gotchas—never bloat context or record one-off task data.
- **Sync to GitHub (`hafizr283/agent-skills`)**: whenever any global skill (`~/.gemini/config/skills/`, `~/.agents/skills/`) or `~/.gemini/GEMINI.md` is created, updated, or deleted, run `powershell -ExecutionPolicy Bypass -File "E:\agent-skills\sync.ps1"` after verifying no secrets or credentials exist in the diff. If `E:\agent-skills` is missing on a machine, clone `https://github.com/hafizr283/agent-skills.git` first; if `hafizr283` auth is unavailable, report it cleanly without bypassing auth.
- **Report briefly** in your response which skill or rule file changed and whether `hafizr283/agent-skills` was updated.

## Assignment Workspace Routing (Wahab vs Insight / AcademicWritingPro)

- **Abdul Wahab tasks**: always create sequential folders in `e:\wahab\ass<N>\` and follow `~/.gemini/config/skills/wahab-workflow/SKILL.md` and `C:\Users\hafiz\OneDrive\Desktop\make_humanize_text.txt` (with `wahab-workflow` overrides taking precedence).
- **Insight / AcademicWritingPro tasks** (Nazmul Huda, AcademicWritingPro, or Insight freelance work): create `<task_folder>` inside `E:\insight\academicwritingpro\all works\<task_folder>\` (for AcademicWritingPro tasks) or `E:\insight\all works\<task_folder>\` (for Nazmul Huda / Insight projects) with strictly 4 folders: `requirement\`, `evidence\`, `submit\`, and `verifier_checklist\`. Never use `e:\wahab\`. Follow `~/.gemini/config/skills/academicwritingpro/SKILL.md`.

## Zayed Form & Job Application Routing

- **Md. Al Zayed (জায়েদ) tasks**: whenever a task involves filling forms or job applications for Zayed, first read `E:\zayed\CONTEXT.md` and use the structured profile data, fast-fill browser workflow, and assets (photo, signature, documents) stored in `E:\zayed\`. Never copy personal PII or credentials into global skills or `GEMINI.md`.
