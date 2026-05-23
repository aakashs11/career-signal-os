# Security

Career Signal OS is local-first. Keep credentials and private job-search data out of git.

## Do Not Commit

- `.env` or any `.env.*` file except `.env.example`
- `.local/` databases, resume indexes, generated PDFs, or private resume data
- `apps/api/.venv/`
- `apps/web/node_modules/`
- `apps/web/.next/`
- `vendor/` dependency checkouts

## Before Publishing

Run:

```bash
git ls-files --others --exclude-standard
gitleaks detect --no-git --redact
```

The first command shows what git may add. The second runs a dedicated secret scanner when `gitleaks` is installed.
