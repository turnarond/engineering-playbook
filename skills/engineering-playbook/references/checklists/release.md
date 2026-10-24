# Release / Deploy Checklist

1. **Rebuild** from the current source; never reuse an old build directory blindly.
2. **Artifact identity**: run `release_gate.py <artifact> --marker <current feature marker> [--absent-marker <old-build text>] [--md5 <hash>] [--change-card <card>] [--review-evidence <file>] --json`.
   - Missing marker, an old-build marker still present, or md5 mismatch = STOP; do not deploy.
   - Choose a marker that cannot match the old build. If the feature text is also in the old binary (e.g. “OLD BUILD: no version endpoint”), add `--absent-marker "OLD BUILD"`; a weak positive marker alone is a false pass.
   - `build_time` is only auxiliary; md5 + runtime marker is the identity.
   - Gate the artifact you will deploy (`dist/service` or equivalent), not only the `bin/` input. A stale `dist` left from an earlier run is STOP.
3. **Change/review evidence**: if the release contains code changes, pass the change card and independent review evidence to the same gate (`--change-card`, `--review-evidence`). Missing/placeholder review = STOP; do not rely on a manual reminder.
4. **Deploy**: use the project's approved adapter. Prefer server_mgr; `kill-wait` is an explicit fallback and must be recorded.
5. **Verify on device**: version, endpoint/auth, key behavior, logs; capture response and md5.
6. **Rollback**: keep the previous artifact and verify it is runnable (`file`, `--version`). A text marker or a renamed non-executable file is not a rollback artifact. If verification fails, restore and re-verify.
7. **Record**: artifact path, md5, device, commands, responses, rollback path. Test evidence must name the artifact actually tested; if that path was replaced, record the backup path and timestamp.
