---
name: tailor-cv
description: >-
  Tailor Hafizur Rahman's CV to a company job circular, vacancy URL, pasted requirements,
  or requested CV updates. Use when asked to create, revise, or compile a targeted CV/resume,
  including explicit /tailor-cv, $tailor-cv, or job application requests.
---

# Tailor CV

Create an evidence-based, ATS-readable CV targeted to the supplied job or update request.

## Local Sources & Boundaries

When working in the `E:\coach` workspace:

- **Fact Bank**: Treat `cv-data.json` as the primary durable fact bank for projects, education, research, and verified claims.
- **Live Metrics**: `profile.json` is the timestamped live-profile snapshot for competitive programming and GitHub metrics (Codeforces, LeetCode, CodeChef, GitHub).
- **Master CVs**:
  - The default structural master is `cv/Hafizur_Rahman_Default_CV.tex` (based on the user-approved MISL trainee/backend CV).
  - The legacy SWE master `cv/Hafizur_Rahman_SWE_CV_v2.tex` remains available only when explicitly requested.
  - **Read-Only Master Protection**: Master CV files are strictly read-only references. Never edit, overwrite, rename, move, or delete master CV files when producing or revising a tailored CV.
- **Output Isolation**:
  - Every new tailored CV must be created in a new company-named folder under `cv/` (e.g. `cv/<Company_Name>/`).
  - If the company is unknown, use a clear role-based folder (e.g. `cv/<Role_Name>/`). Never invent a company name.
  - Keep the `.tex` source, `.pdf`, log, and application artifacts together in that folder.
- **Identity Handle**: Use the exact profile handle `hafizr283` unless the user explicitly changes it.
- **Reference Context**: Read `PROJECT_CONTEXT.md` before tailoring to review the workspace data model and refresh rules.

## Step-by-Step Workflow

### 1. Profile Refresh
Before drafting, run:
```powershell
python scripts/refresh_profile.py
```
- Each enabled source refreshes only when its `fetched_at` is missing or older than 24 hours.
- If a source fails, retain its last successful value, mark it stale/failed in `profile.json`, and report that limitation in the handoff.
- Overlay successful current metrics from `profile.json` onto the CV's headline metrics.

### 2. Parse & Analyze the Input
The input may be a vacancy URL, pasted circular, local file, or update notes.
1. Extract company name, role title, required skills, preferred technologies, responsibilities, constraints, and ATS keywords.
2. Distinguish hard requirements from nice-to-haves. Never imply the candidate meets an unsupported hard requirement.
3. Map requirements to verified evidence in `cv-data.json`, `projects.json`, repositories, and public profiles.
4. Select the best project order and thematic emphasis for the target role.

### 3. Draft the Tailored CV
1. Copy `cv/Hafizur_Rahman_Default_CV.tex` into the new `cv/<Company_or_Role>/` directory with a standard filename: `Hafizur_Rahman_<Company>_<Role>_CV.tex`.
2. Keep the line immediately below the candidate's name blank unless the user explicitly requests a role subtitle (do not add "Software Developer" or "AI Engineer" by default).
3. Lead with the most relevant, defensible experience and projects for the target role.
4. Keep the CGPA (2.99/4.00) omitted unless explicitly requested by the user.
5. Default to one page for early-career software roles. Use two pages only when explicitly requested or clearly justified.
6. For game roles, prioritize playable games and graphics work before general web systems, and write in clear, simple English.

### 4. Build & Verify
1. Compile LaTeX twice to resolve labels and layout:
   ```powershell
   pdflatex -interaction=nonstopmode -halt-on-error Hafizur_Rahman_<Company>_<Role>_CV.tex
   pdflatex -interaction=nonstopmode -halt-on-error Hafizur_Rahman_<Company>_<Role>_CV.tex
   ```
2. Check the `.log` for compilation errors, overfull `\hbox` warnings, and final page count.
3. Inspect the rendered PDF layout if needed to verify clean margins and single-page constraint.

### 5. Application Email Default
If the application includes an email submission, generate a concise `mail.txt` in the same company/role folder containing:
```text
From: <Applicant Email>
To: <Recipient Email>
Subject: Application for <Role> - Hafizur Rahman

Dear <Hiring Manager / Team>,

... [Concise body stating application context, top 2-3 matching strengths, and naming the attached CV] ...

Best regards,
Hafizur Rahman
```

## Evidence & Honesty Rules

- Never invent experience, metrics, technologies, responsibilities, employment dates, or project outcomes.
- Do not list tools like Docker, CI/CD, Firebase, Kubernetes, VR/AR, or analytics unless verified by codebase or project evidence.
- Avoid aggregating overlapping judge totals (e.g. do not combine distinct platform problem counts into a misleading single total).
- If the circular requires skills the candidate lacks, highlight adjacent verified strengths honestly and note the gap in the final summary.
