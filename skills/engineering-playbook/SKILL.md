---
name: engineering-playbook
description: Use when starting a new product/project, adding a feature or fix, preparing a release, deploying to SylixOS or Linux devices, or doing UI work — before writing code or claiming done.
---

# Engineering Playbook

## Overview

No artifact, no gate. No evidence, no done. It never creates projects; adopt installs governance files only.

## Startup guard

Read `<repo>/.engineering-playbook.json` first.

- **Missing**: don't enforce; offer `playbook.py adopt`; if declined, work normally.
- **Present**: check `skillVersion`; mismatch → ask for `playbook.py upgrade`. Then follow this skill.

Never push/deploy/change rules without user confirmation.

## Choose the path

| Situation | First artifact | Then |
|---|---|---|
| New product/project | requirements one-pager + design one-pager + plan | approval → one vertical slice → TDD |
| Small change/fix | `doc/02-需求分析/changes/<id>.md` change card | TDD → `check_change_card.py` → review |
| Release/deploy | fresh build + artifact marker | `release_gate.py` → deploy → device verify/rollback |
| UI work | frontend-design plan + tokens/component contract | implement → a11y/visual verify |

## Gates

1. **New project**: requirements/design/plan approved before code; first milestone is a slice.
2. **Change**: card before code; freeze it (`freeze_baseline.py`), check order at review. `tdd:浅/中/深/免` needs a durable test or exemption; a harness is not evidence.
3. **Review**: author self-review is not a signature; second = independent AI (`ai-independent`) or human. Record verified, ≥1 risk, conclusion. Backfill the card, rerun `check_change_card.py`; placeholders or a conclusion outside `- 结论:` = not done.
4. **Release**: rebuild; `release_gate.py --marker <feature>`; if old build contains it, add `--absent-marker <old-text>`. Code changes: pass `--change-card`/`--review-evidence`; stale/placeholder = STOP. Deploy via approved process; verify on device; record md5.
5. **Docs**: update the doc or state "no doc impact" in the card. Docs/code disagree = defect.
6. **UI**: run `/frontend-design:frontend-design` first; freeze design docs before the first component; check order at review. Framework-agnostic tokens/components; keep palette; no full app.

## Commands

- `python3 "$CLAUDE_PLUGIN_ROOT/skills/engineering-playbook/scripts/playbook.py" adopt|upgrade|doctor --dir <existing-project>`
- `python3 scripts/check_change_card.py <card> --json`
- `python3 scripts/check_review_evidence.py <evidence> --json --require-second`
- `python3 scripts/release_gate.py <artifact> --marker <text> [--absent-marker <old-text>] [--md5 <hash>] [--change-card <card>] [--review-evidence <file>] --json`
- `python3 scripts/freeze_baseline.py --baseline <json> <files>`
- `python3 scripts/check_baseline_order.py --baseline <json> --source <dir> --json`

## Red flags

| Excuse | Reality |
|---|---|
| “今天先出个 demo，正式流程以后补” | Design/plan before code; demo code is still code. |
| “5 行改动不成比例” | One page; a durable test or exemption is still required. |
| “文档一行是噪音” | Record doc impact; “no impact” is valid, silence is not. |
| “我已经自审了” | Author self-review is not the second signature. |
| “先写代码再补卡” | Card before first source edit; a backfilled card is not a gate. |
| “评审完就结束了” | Backfill the card, rerun the checker; a placeholder is not done. |
| “标记能搜到就行” | If the old build contains it, add `--absent-marker`. |
| “旧构建也能跑” | Run the gate; a stale artifact means stop. |

## References

- `references/templates/change-card.md`, `references/templates/review-evidence.md`
- `references/checklists/review.md`, `references/checklists/release.md`
- `references/profiles/cpp.md`, `web.md`, `sylixos.md`, `linux.md`
- `03-可移植模板/ENGINEERING-PLAYBOOK.md` (rules authority)
