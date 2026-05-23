# Resume Studio Guide

Resume Studio is now designed to work locally without requiring FastAPI for resume editing and PDF generation.

## What you can do
- Load saved YAML resumes from your resume-builder `data/` folder
- Choose template style: `professional`, `classic`, `jake_new`
- Edit resume content and section visibility/order
- Save in-place to the current YAML file
- Save As to create a new YAML variant
- Upload YAML into the editor draft
- Generate PDF using the same `resume_generator.py` pipeline
- Preview PDF in-app and download it

## Required paths
Resume Studio reads these environment variables (with sensible defaults):
- `RESUME_LIBRARY_ROOT`
- `RESUME_DATA_ROOT`
- `RESUME_OUTPUT_ROOT`
- Optional: `PYTHON_BIN` (defaults to `python3`)

By default, resume data stays under `.local/resume-library`, which is ignored by git.

## Standalone resume usage
From `apps/web`:

```bash
npm install
npm run dev
```

Open:
- `http://localhost:3000/resume`

You do not need the API backend for resume-only work.

## Full stack usage (resume + scans/opportunities)
From repository root:

```bash
./scripts/run_local.sh dev
```

This runs frontend + API.

If you later want the optional council bridge too:

```bash
START_COUNCIL_BRIDGE=true REVIEW_MODE_DEFAULT=council ./scripts/run_local.sh dev
```

## Editor workflow
1. Open `/resume` and choose a resume.
2. In `/resume/[id]`, set template style.
3. Edit content tabs.
4. Use **Sections** controls to reorder and show/hide sections.
5. Click **Save**.
6. Use **Save As** to create a new variant file.
7. Click **Generate PDF**.
8. Preview and **Download PDF** from the preview panel.

## Notes
- Resume YAML files remain the source of truth.
- Resume Studio metadata (display/template/link/pdf info) is stored locally in:
  - `.local/resume-studio-index.json`
