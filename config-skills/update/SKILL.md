---
name: update
description: >-
  Audit and update an existing Hafizur Rahman CV from a supplied CV name or path using
  current public profiles and verified repository source. Use for refreshing stale metrics,
  project technologies, features, tests, deployment facts, links, or other evidence-backed
  CV claims without retargeting it to a new job.
---

# Update CV

Refresh an existing CV while preserving its target role, structure, and positioning.

## Input & Safety Rules

- Accept a CV filename or path plus optional repository URLs or facts to investigate.
- Resolve names under `E:\coach\cv` and `E:\coach\cv-build`. If multiple files match, ask the user to clarify.
- **Backup First**: Before editing the `.tex` file in place, create a timestamped backup copy:
  `<filename>.bak-YYYYMMDD-HHMMSS`
  Preserve master files and existing PDFs.
- Read `PROJECT_CONTEXT.md`, `cv-data.json`, `profile.json`, and the target CV before making changes.
- Scope boundary: This skill updates evidence, metrics, and wording for an existing CV. Use `tailor-cv` when adapting to a new job circular.

## Step-by-Step Workflow

### 1. Refresh Live Profile Metrics
1. Run public profile refresh:
   ```powershell
   python scripts/refresh_profile.py
   ```
   (Per-source 24-hour cache prevents unnecessary API calls.)
2. Audit existing CV metrics against the fresh snapshot:
   ```powershell
   python scripts/audit_cv_metrics.py <cv-path>
   ```
3. Replace recognized profile metrics only with successful values from `profile.json`. If a source failed, retain its last known good value and disclose the timestamp/status.
4. Never aggregate overlapping problem counts across different online judges.

### 2. Verify Project & Codebase Evidence
For every project claim being added or updated, inspect repository evidence directly. A README is orientation only, never sufficient proof.
1. Prefer the local repository when up to date; otherwise inspect the remote GitHub repository.
2. Check manifests, dependency locks, entrypoints, routes/controllers, models/schemas, test suites, and recent commits.
3. For numerical claims (e.g. test counts, endpoints, throughput), derive numbers directly from source or test runs. Do not infer users, scale, or business impact without evidence.
4. Verify live/demo URLs and distinguish deployed, locally runnable, coursework, and production projects.
5. Update reusable verified facts in `cv-data.json` with a verification date and evidence note. (Transient live profile numbers remain in `profile.json`).

### 3. Apply Changes & Rebuild
1. Change only stale, inaccurate, or newly verified facts.
2. Preserve the CV's original role focus, project ordering, and layout unless evidence makes the current order factually inaccurate.
3. Compile LaTeX twice:
   ```powershell
   pdflatex -interaction=nonstopmode -halt-on-error <cv-file>.tex
   pdflatex -interaction=nonstopmode -halt-on-error <cv-file>.tex
   ```
4. Verify the compilation log for errors, overfull boxes, and page count.

### 4. Report
In the final response, report:
- Backup path created.
- Updated `.tex` and `.pdf` paths.
- Profile sources refreshed or cached.
- Repository files and commits inspected.
- Facts changed in the CV and `cv-data.json`.
- Any claims that could not be verified.
