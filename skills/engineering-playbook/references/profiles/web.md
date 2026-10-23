# Web Profile

- **Design first**: invoke `/frontend-design:frontend-design` before UI implementation. If unavailable, use this checklist and mark `design:fallback`.
- Framework-agnostic: design tokens (CSS custom properties) + headless behavior + a small reference implementation. No React/Vue requirement in the template.
- Modular/componentized: each component has anatomy, states, ARIA, keyboard behavior, and a documented contract.
- Style: follow the project's existing palette/typography; do not introduce a new theme without explicit approval.
- Accessibility floor: semantic landmarks, focus-visible, keyboard paths, labels/errors, reduced motion, AA contrast.
- Focus lifecycle: async actions and dialogs must return focus to the trigger; never remove a focused element (toast close) without moving focus; a disabled control must not silently drop focus to BODY.
- Keyboard scroll: a scrollable dialog body must be focusable (`tabindex="0"` + accessible name, or focus inside) so PageDown works without scrolling the background.
- Tokens are the contract: no off-scale font sizes/spacing where a token exists; the structure test must fail on raw values, not only check colors.
- Design-first is observable: before the first component file, freeze the design plan + token contract: `freeze_baseline.py --baseline doc/03-设计/design-baseline.json doc/03-设计/*.md`; at review run `check_baseline_order.py --baseline ... --source web`. A late rewrite does not make the run design-first. Preserve the original file and append revision notes; delete/recreate resets birth time.
- No dead links to review evidence; if not independently reviewed, write “待评审” and remove the link.
- Golden sample only: a few components + a static page; do not build a full application for a rule/demo.
- Tests: component/behavior tests + a browser smoke when available; assert `document.activeElement` after dialogs/async actions, and state what was not verified (axe, screen reader, browsers).
