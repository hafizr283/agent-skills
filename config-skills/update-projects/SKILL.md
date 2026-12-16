---
name: update-projects
description: >-
  Audit and update E:\coach\projects.json from Hafizur Rahman's GitHub repositories
  using source-level evidence, repository metadata, tests, deployment checks, and explicit caveats.
  Use when asked to refresh, verify, or maintain the project registry.
---

# Update Projects

Maintain `E:\coach\projects.json` as the structured, evidence-backed registry of Hafizur Rahman's GitHub projects.

## Permissions and Boundaries

- `projects.json` is the primary output this skill updates.
- Treat `cv-data.json`, master CVs, tailored CVs, `profile.json`, and coaching state as read-only references unless the user explicitly requests another workflow.
- Never delete prior verified evidence. Preserve old values in `verification_history` when a refresh changes them.
- Do not treat README text, repository descriptions, star counts, or language labels as proof of implementation claims.

## Verification Workflow

1. Read `PROJECT_CONTEXT.md`, `cv-data.json`, and the existing `projects.json` before editing.
2. Discover repositories from GitHub API (`hafizr283`) or an explicitly supplied repository list.
3. For each project, inspect the repository tree and source files: entrypoints, controllers/routes, models/schema/migrations, tests, build/deployment files, and security/fix logs. Do not rely on README-only evidence.
4. Verify live URLs only when present and record check date, status code, and endpoint. Never infer deployment from repository files alone.
5. Reconcile claims individually with statuses:
   - `verified`
   - `partially_verified`
   - `unsupported`
   - `stale`
6. Preserve unsupported or stale claims with an explanation instead of silently removing them. Add `verification_history` entries for changed claims.
7. Keep metrics scoped and reproducible. Do not convert file counts into platform achievement totals or invent usage/scale.
8. Validate JSON syntax and report changed projects, stale sources, failed checks, and claims that remain unsupported.

## Helper Script

Use the bundled `scripts/update_projects.py` for metadata/tree collection and deterministic merging:

```powershell
python .agents/skills/update-projects/scripts/update_projects.py --registry E:\coach\projects.json
```

The script refreshes GitHub metadata and source-tree fingerprints while preserving hand-written claims and evidence. Source-level claim verification still requires inspecting the referenced files or recording a reproducible check; do not mark a claim verified merely because the script found a filename.

## Reporting

Report the registry path, refresh timestamp, projects audited, metadata/API failures, live-check results, and any claims downgraded or left unsupported.
