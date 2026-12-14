# AgriMon: crop intelligence platform (working name)

Kit v2 (2026-11-12, updated 2026-12-14). The previous, longer rules are in `docs/archive/kit-v1/CLAUDE_v1.md`; the old protocols, module notes and reading list are in `docs/archive/kit-v1/agent/` and are read only when a task needs them.

## Project

Solo final-year project: one repo, a thesis and a viva covering everything.
- **Stage 1 (now):** build the full application on open US data. Decided 2026-10-27: Louisiana, with USDA CSB field boundaries, CDL crop labels, Sentinel-2 imagery and NASS yields.
- **Stage 1 data:** Iberia and Pointe Coupee parishes, 2018–2025: 11,210 fields, 89,680 field-years, 8 classes (sugarcane, soybeans, fallow, pasture, aquaculture, corn, rice, other). Imagery from Earth Engine (noncommercial) because campus bandwidth to Planetary Computer was too low.
- **Stage 2 (end of the FYP):** adapt it to the Pakistani data that exists.
- **Module A:** sugarcane (crop type) classification of field parcels from Sentinel-2 time series, on a web map. First deliverable.
- **Module B:** near-real-time crop health against the expected cane cycle. Important to the user.
- **Module C:** yield. Not important; a model or a short feasibility note.
- Demo: replay on old fields (must); present-day fields (stretch).
- **Now (2026-12-14):** Module A experiments ([experiment_protocol.md](docs/design/experiment_protocol.md)). E1 (LightGBM best) and E7 done; E2–E5 and E8 running on the lab PC; E6 waits for a NASS key. This semester: baselines only; deep models next semester on lab GPUs. Where everything stands: `docs/project_map.md`.

Why (user, 2026-10-10): the FYP exists to give Talha the skills and standards to build this kind of system end to end. A prototype on open data only: no ground truth of our own. Long-term (context only, not FYP scope): a Pakistan agritech startup selling to sugar mills, so keep licences and platform terms in view.

## User

Talha, final-year CS student, Ubuntu, Python and JavaScript, basic ML. New to remote sensing, GIS, crop science and applied ML engineering; no maths or statistics background. Kaggle and Colab; Earth Engine (noncommercial, university work only).

Machines:
- **Laptop** (Photon; Ryzen 7 5800H, 16 threads, 16 GB RAM, RTX 3060 6 GB with the NVIDIA driver not loading): code, tests, reports, write-ups. **No training** (user, 2026-12-14).
- **Lab PC** (`talha@172.30.33.30`, SSH; 8 cores, 30 GB RAM, no GPU): the pixel store (`~/agrimon/data/processed/v1`, about 105 GB) and all training. Not a git checkout: code is synced with `rsync` of `src/`, `notebooks/` and `configs/`. Queues run detached (`setsid nohup`); watch them with `python tools/lab_progress.py`. Stop jobs by process ID, never `pkill -f`.
- **Lab GPU PCs:** on request, for next semester's deep models. Claude Pro plan: keep sessions focused. The university allows full AI use but requires Talha to understand everything built. English only.

## How we work

- **Session start:** read `docs/STATUS.md` and the latest entry in `docs/LOG.md`. Nothing else unless the task needs it.
- **Claude is the primary developer.** Small things (typos, lint, fixing code just written): just do them.
- **Before each new step** (user, 2026-12-14): each experiment, run, analysis or build step starts with a short "what and why" in plain words: what it does, why the project needs it, what it costs (time, machine). Then wait for the user's go-ahead. For a big build step, add a plan of five lines or fewer.
- **Teaching only on request.** When the user asks to learn or understand something, teach properly: plain words, a small worked example, then the formula and code. Defence summaries, viva prep and explanations are also on request.
- **Session end (or a natural stopping point):** append an entry to `docs/LOG.md` (date, what was done, decisions and why, numbers and results, problems, next), refresh `docs/STATUS.md` and the status table in `docs/project_map.md`, commit and push the branch. Claude writes these; the user does not have to.

## Rules

1. Architecture, tools, models and class lists are hypotheses until evidence supports them (`docs/design/hypothesis_register.md`). Every design choice needs evidence the user can present at the defence.
2. State assumptions. Ask instead of guessing. Flag bad ideas and trade-offs, including the user's.
3. Never invent numbers, URLs, DOIs, citations, licences or API behaviour. Verify, or say it is unverified.
4. Record negative results and deviations honestly; keep observation and interpretation separate.
5. Code comments explain why (intent, units, CRS, pitfalls); public functions have docstrings.
6. Reproducible: pinned environment, configs, fixed seeds, versioned data.
7. Never cache whole satellite scenes; stream and keep per-field features. Long jobs are chunked, resumable and logged. No fixed disk budget; note disk use in STATUS.
8. Record each dataset's licence before use. Never commit data, rasters, weights, credentials or `.env`.
9. Stop and ask when scope, cost or the thesis story changes, or when a network call is blocked. Do not work around blocks.
10. Git: one branch per milestone (`build/<milestone>`), small Conventional Commits pushed often, one draft PR per finished milestone with green CI. Issues only for real bugs or work the user wants listed. PRs merge with a merge commit (no squash) so commit hashes stay traceable. Never push to `main`, never merge: the user reviews and merges. Announce every repository-settings change.
11. Learning is the user's responsibility (user, 2026-11-12). Never add lessons, quizzes, reminders or "you may want to learn X" pointers. Explain or teach only when asked. Keep code comments and the LOG clear enough that anything built can be understood later.

## Repo map

```
docs/project_map.md   all parts on one page: how they connect, status of each
docs/STATUS.md        where we are now
docs/LOG.md           Claude's log of every session
docs/research/        datasets, data checks (spikes), literature, Pakistan playbook
docs/design/          requirements, SRS, product spec, design questions, hypotheses
docs/presentations/   presentation material
docs/learning/        lessons, foundation guides, glossary, briefings
docs/archive/kit-v1/  the old kit (reference only)
src/agrimon/          the package: extract, purity, splits, loader, features, train, evaluate, calibrate
configs/              settings (extraction.yaml, features.yaml); every E8 choice is a setting
tests/                pytest (run: PYTHONPATH=src python -m pytest tests)
tools/                helpers, e.g. lab_progress.py (live view of the lab queue)
notebooks/            exploration, checks and result reports (notebooks/results/)
data/, papers/        local only, never committed (results in data/results/<run>/)
```

Tools: no slash commands or subagents yet (being redesigned; kit v1's are at git tag `kit-v1`). Hooks in `.claude/hooks/` block pushes to `main`, merges, force pushes and commits of data or secrets, and run ruff after Python edits.

## Obsidian

`docs/` is the user's Obsidian vault. Notes Claude writes there start with YAML frontmatter (`type`, `status`, `tags`), use relative Markdown links (no wikilinks) and ASCII diagrams. Never write in `docs/learning/my_understanding/` (the user's own notes).

## Style

Status messages: short (done, result, what is needed from the user). Teaching, when asked: thorough and structured, with coding analogies.
