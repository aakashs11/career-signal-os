# User Guide

## What this app does
This app helps you do one thing simply:

1. paste a job description
2. decide if it is worth effort
3. link a resume
4. track the application locally

It is built for one user on one local machine.

## What you need before starting
- A job description
- Your existing resume in Resume Studio
- `OPENAI_API_KEY` in `.env`

## Main screens
- `/library`
  - your applications queue
- `/resume`
  - your resume library
- `/resume/[id]`
  - edit one resume

## Paste a job description
1. Open `/library`
2. Fill in:
   - company
   - role title
   - job description
3. Add location or source URL only if you want them stored
4. Click `Analyze description`

The app reviews the pasted text directly.

If you still want to import from a public job link, open `More tools`, then use `Import by URL`.

## Review the fit
After the job is added, click the row.

The side panel shows:
- Decision receipt
- Decision
- Risks
- Resume
- Tracker
- Details

Start with `Decision receipt`, then read `Decision` and `Risks`.

You do not need to read `Details` unless you want the extra evidence.

## Link a resume
1. Open the job side panel
2. In `Resume`, choose one of your saved resumes
3. Click `Link resume`
4. If you want to edit it, click `Open in Resume Studio`

The resume link is stored locally with that role.

## Update the role status
In `Tracker`, choose one stage:
- `Review`
- `Tailor`
- `Ready`
- `Applied`
- `Interviewing`
- `Closed`

Also update:
- `Next step`
- `Notes`

When you mark a role as `Applied`, the app stores the applied date automatically.

## Where your data lives
- Job metadata is stored in the local app database
- Resume content stays in your local YAML resume files
- Generated PDFs stay in your local resume output folder

## What is not in v1
- No recruiter CRM
- No one-click applying
- No interview prep generator yet
- No mandatory multi-model debate for every role
