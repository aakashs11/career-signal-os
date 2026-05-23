# Council Guide

## What `llm-council` means
`llm-council` is an optional second-opinion system.

Instead of asking one model to review a role, it lets multiple models review the same role and compare their judgments.

Think of it as:
- default review = one reviewer
- council review = a small review panel

## Do you need it to use the app?
No.

The normal pasted-link flow works with:
- `OPENAI_API_KEY`

That is the default path now.

## When to ignore it
Ignore council when:
- you just want a quick role review
- you are doing normal day-to-day tracking
- you want lower cost and less setup

## When to use it later
Council is useful when:
- a role feels high-stakes
- the fit is ambiguous
- you want a stronger second opinion
- you want to compare different model judgments

## Where it lives
- backend only
- local council bridge service
- not part of the normal daily UI flow

You do not need to operate it manually for normal use.

## Keys needed for advanced council use
Optional:
- `OPENAI_API_KEY`
- `GEMINI_API_KEY`
- `ANTHROPIC_API_KEY`

If all are present, the council can use a more diverse set of models.

## Why it is optional
The core product goal is simple local job tracking.

That means:
- trust first
- low cognitive load
- no heavy setup for the main workflow

So the app now defaults to a single-model review and keeps council as advanced functionality.

## How to enable it later
1. In `.env`, set:
   - `START_COUNCIL_BRIDGE=true`
   - `REVIEW_MODE_DEFAULT=council`
2. Add any optional provider keys you want.
3. Start the app with:
   - `./scripts/run_local.sh dev`

If you do nothing, the app stays in the simpler single-model mode.
