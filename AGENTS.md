# Project Guidelines

Stable repository rules, visual invariants, and verification commands for `ROM4n2/ROM4n2`.

## Visual & Layout Invariants
- Zero Markdown tables in `README.md`; express structured receipts via animated SVGs and compact colophon links.
- Strict `0px` Harbor x Swiss geometry in `assets/*.svg`: no `rx`/`ry` rounded corners, no `feGaussianBlur`, no `clip-path`, no `<script>`, no external HTTP URLs, no emojis/dingbats, `< 300 KB` per SVG.
- Phased-out projects (`blind-llm-eyes`) stay folded in `<details>` and are excluded from active SVGs and active test totals.
- `README.md` uses `<picture>` dual-theme sources; keep HTML strictly within the `verify_rendering.py` / `verify_profile.py` allowlists.

## Single-Source Pipeline
- Refresh upstream/repo inventory: `python scripts/collect_contributions.py` -> `data/contributions.json` + `docs/contributions.md`.
- Render 6 dual-theme animated plates (`hero`, `monograph`, `trace`): `python scripts/gen_assets.py` (reads `data/profile.json`, `data/contributions.json`, `assets/plates/hero-{dark,light}.jpg`).
- Local interactive HTML preview (untracked): `python scripts/gen_assets.py --preview`.
- Detailed repeatable runbook: `docs/profile-workflow.md`.

## Verification Gates (Run Before Every Commit / Merge)
- `python scripts/gen_assets.py --check`
- `python scripts/collect_contributions.py --check`
- `python -m unittest discover -s tests -v`
- `python scripts/verify_rendering.py`
- `python scripts/verify_profile.py README.md`
- `python -B scripts/check_repo_hygiene.py`
- `python -B scripts/check_repo_structure.py`

## Git & Hook Rules
- Keep `.githooks/**` normalized to LF line endings; never bypass `.githooks/pre-commit`.
- Host enforces `merge.ff=only`: integrate via rebase + fast-forward merge, never merge directly with `--no-ff`.
