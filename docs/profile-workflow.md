# Profile Refresh & Asset Workflow

Repeatable procedure to refresh open-source receipts, regenerate the dual-theme animated SVGs, preview locally, and ship cleanly to `main`.

## 1. Refresh Contribution Inventory
Requires authenticated `gh` and `glab` CLIs plus internet access for PyPI JSON metadata:

```bash
python scripts/collect_contributions.py
python scripts/collect_contributions.py --check
```

Outputs:
- `data/contributions.json` (canonical inventory snapshot)
- `docs/contributions.md` (full verified ledger linked from `README.md`)

To add curated upstream exceptions (e.g. off-search issues, CLs, or archived 404 forks), edit `data/contributions_config.json` and re-run `python scripts/collect_contributions.py --render-only`.

## 2. Refresh Physical Test Counts & Profile Data
1. Run native test suites across active repositories and record only observed pass counts and `-race` status (exclude archived projects such as `blind-llm-eyes` from active totals).
2. Update `data/profile.json`:
   - `tests` breakdown and matching `tests_total_label` / `go_race_total_label`
   - `systems`, `libraries`, `upstream`, `dock_slots`, `benchmarks`
   - `verified_date`

PyPI versions (`PYPI <ver>`) and upstream summary counts (`merged_upstream_prs_mrs`, `accepted_issues`, `code_reviews`, `open_upstream_prs_mrs`) hydrate automatically from `data/contributions.json`.

## 3. Architectural Plate Specs (Hero Backdrop)
Dark and light plates live at `assets/plates/hero-dark.jpg` and `assets/plates/hero-light.jpg`:
- Resolution: `1440x518` (`~2.78:1` framing for the `1200x432` stage)
- Format: progressive or standard JPEG `< 100 KB` so each embedded SVG stays well under `300 KB`
- Pure architectural concrete photography with zero baked text

## 4. Build, Live Preview & Verify

```bash
python scripts/gen_assets.py
python scripts/gen_assets.py --preview
python scripts/gen_assets.py --check
python scripts/collect_contributions.py --check
python -m unittest discover -s tests -v
python scripts/verify_rendering.py
python scripts/verify_profile.py README.md
python -B scripts/check_repo_hygiene.py
python -B scripts/check_repo_structure.py
```

`--preview` writes an untracked, self-contained HTML file at `.dfs/preview.html` (all 6 SVGs embedded inline with Dark/Light and `FIT`/`896PX` controls) for visual review before committing.

## 5. Commit & Ship

```bash
git status --short
git add <changed-files>
git commit -m "feat(profile): ..."
git fetch origin
git checkout main && git merge --ff-only <feature-branch>
git push origin main
```

Never skip `.githooks/pre-commit` (`--no-verify`), never commit `.dfs/` files, and always keep linear fast-forward history on `main`.
