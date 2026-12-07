---
description: Run the full research loop on one idea (spec → code → review → gauntlet → analysis → skeptic → sizing → paper plan)
argument-hint: <idea id, or a description of a new idea>
---

Run one full cycle of the Backtest Lab on: $ARGUMENTS

Follow CLAUDE.md exactly. Steps:
1. If this is new text (not an existing id), use the **idea-agent** subagent to write the spec. Show the human the rules +
   pass bar in ≤ 10 lines and ask "Test this? (yes / change X)". Wait for the answer.
2. **coder** → strategy.py.
3. **code-reviewer** → review.md. On FAIL, loop coder ↔ reviewer up to 3 times; still failing = journal as `broken` and stop.
4. **backtest-runner** → results/ (build first; stop if rejected at build). Never `--final` unless the human said "final exam".
5. **analyst** → analysis.md.
6. **skeptic** → skeptic.md. On REJECT: journal it, tell the human why in 3 lines, stop.
7. On SURVIVES: **risk-sizer** → sizing.md, then **forward-tester** → forward.md.
8. Update `lab/journal.csv` (status, stage reached, key numbers) and give the human a 5-line summary with the next decision.
