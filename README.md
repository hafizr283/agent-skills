# Agent Skills & Global Rules (`hafizr283/agent-skills`)

Personal collection of Antigravity / AI coding agent skills, global instructions (`GEMINI.md`), and a Windows PowerShell sync script.

## Structure

- `GEMINI.md` — Global rules synced with `~/.gemini/GEMINI.md` (auto-persist skill/rule fixes and sync changes here).
- `config-skills/` — Skills synced with `~/.gemini/config/skills/`:
  - `computer-use` — Native Windows UI automation helper (`desktop.ps1`, `AntigravityDesktop.cs`)
  - `tailor-cv` — Tailors Hafizur Rahman's LaTeX CV to target roles (`E:\coach`)
  - `update` — Audits and updates existing CVs from verified repository evidence
  - `update-projects` — Audits and updates `E:\coach\projects.json` from GitHub repositories
  - `wacli` — WhatsApp CLI workflow (sync, search, send)
- `agents-skills/` — Skills synced with `~/.agents/skills/`:
  - `agent-browser` — Browser & Figma automation via `agent-browser` CLI (including Windows WMI/CDP notes)
  - `remotion-best-practices` — Remotion video framework guidelines
  - `reverse-engineer-anything` — Software analysis & reverse-engineering workflows
- `sync.ps1` — Mirrors local skills and `GEMINI.md` to this repo (and restores them on a new machine).

## Usage

### Sync local updates to GitHub

```powershell
powershell -ExecutionPolicy Bypass -File "E:\agent-skills\sync.ps1"
```

### Restore skills on a new Windows setup

```powershell
git clone https://github.com/hafizr283/agent-skills.git E:\agent-skills
powershell -ExecutionPolicy Bypass -File "E:\agent-skills\sync.ps1" -Mode Restore
```
