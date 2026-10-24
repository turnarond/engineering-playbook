# Review Checklist

A review record must contain:

1. **验证了什么** — commands/tests/device checks actually run, or code paths actually read. Not “looked at it”.
2. **风险点** — at least one concrete risk or improvement. If truly none, say “无” and why.
3. **结论与整改** — 通过 / 有条件通过（list conditions）/ 返工（reason）.

Process timing (freeze the evidence, not just birth/mtimes):

- **Immediately after creating the change card and before any source/test edit**, freeze it: `freeze_baseline.py --baseline <json> <card>`. At review run `check_baseline_order.py --baseline <json> --source src tests` (use `--source web` for UI). The check proves an implementation file was written after the freeze and the frozen card mtime is older; it cannot detect code written before the freeze. A later freeze is not evidence.
- **Before the first component file**, freeze the design plan + token contract. A late rewrite does not make the run design-first; the frozen baseline is the evidence. Birth/mtime alone resets when an editor rewrites a file.
- The design plan and token contract must predate the first component file; a final rewrite after implementation does not make the run design-first.

Evidence fields (not just non-empty):

- `发布/部署影响` must state device verification or an explicit `未部署：原因`; bare `无` is not enough.
- `文档影响` may be `无`, but must say why.

Test teeth (check before accepting a green run):

- Assert the exit code, not only a log substring; a passing regex must not mask a non-zero exit.
- Match whole log lines (or an exact sequence) where order/duplication matters; substring-only checks miss split, reordered, or duplicated output.
- Mutation check: break the behavior once (return non-zero, remove the route, reorder the steps) and confirm the test goes red. A test that stays green proves nothing.
- Prefer a permanent test over a one-off harness; record the command and result.
- Bugfix iterations may run only the target tests; before commit ask the user whether to run the full suite, and record the decision and result. "Only related tests" is not a substitute for regression.
- If the card claims `tdd:浅/中/深/免`, the evidence must show a RED observation (the failing command/output) before GREEN; a post-hoc green suite is not TDD evidence. `tdd:深` with no saved RED is an overclaim.

Second signature (version-branch merge):

- Author self-review does **not** count.
- Second signature = independent-context AI reviewer (`reviewer_type: ai-independent`) or human.
- Reviewer context must be independent; a same-session pass is not a second signature.
- Record in `doc/03-设计/reviews/<id>.md` and run `check_review_evidence.py --require-second`.
- Backfill the change card with the review result and rerun `check_change_card.py`; placeholder text or a conclusion outside `- 结论:` means not done.
