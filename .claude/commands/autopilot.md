---
description: Brainstorm and test N ideas back to back without stopping for approval
argument-hint: <number of ideas, e.g. 5> [optional theme]
---

Autopilot run: $ARGUMENTS

1. Use the idea-agent to brainstorm that many ideas (default 5) and pick the most promising ones itself. Do NOT ask the human to approve specs - each spec and its pass bar are still written and saved before any code.
2. Run each idea through the full /cycle steps one after another (build test first, stop that idea if it fails). Never run --final (holdout) on autopilot.
3. If something breaks (data download, code error after 3 review rounds), journal it as broken and move on.
4. At the end - or if you're about to hit the usage limit - write lab/autopilot_report.md with one line per idea (name, stage reached, profit factor, verdict) and show the human a short summary.
