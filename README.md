# Neer Nokku (நீர் நோக்கு) — Chennai flood susceptibility map

> "Neer Nokku" (நீர் நோக்கு, roughly "watching the water") is a **flood
> SUSCEPTIBILITY estimate for awareness**, not a forecast, not an official
> hazard map, and not a safety certificate. See [What this map is
> not](#what-this-is-and-is-not).

The product name lives in exactly one place: [`config/app.config.json`](config/app.config.json).
Both the Python pipeline and the Next.js app read it, so renaming the
product is a one-file edit.

## What's in this repo

```
config/app.config.json   <- single source of truth for the app name & shared constants
data/sources.json        <- every data layer: source, licence, date, real-vs-synthetic status
data/raw/                <- (gitignored) downloaded real data lands here
data/processed/          <- pipeline output (also copied into app/public/data)
pipeline/                 <- reproducible Python geospatial pipeline
app/                      <- Next.js 16 PWA (map, ward cards, rain mode, reports, downloads)
```

## Quick start

**Pipeline** (Python 3.11+, Windows or Linux):

```bash
cd pipeline
python -m venv .venv && source .venv/bin/activate   # .venv\Scripts\activate on Windows
pip install -r requirements.txt
pip install -e .
python -m neer_nokku.cli all
```

That one command rebuilds the synthetic seed data, runs the full terrain →
multi-criteria index → ML evaluation → uncertainty → ward roll-up
pipeline, and writes GeoJSON/JSON into `data/processed/` and
`app/public/data/`. It takes well under a minute.

Optional: pull a **real** OpenStreetMap water/drainage layer for the demo
area (no API key, ODbL licence):

```bash
python -m neer_nokku.fetch_osm_water
```

Run it before `cli all` and the pipeline will pick up the real layer
automatically (`app/public/data/osm_water.geojson`); otherwise that layer
is simply absent and its toggle is hidden in the app.

**App** (Node 20+):

```bash
cd app
npm install
npm run dev      # http://localhost:3000
```

The app reads `app/public/data/*.geojson|json`, which are already seeded
in the repo, so it works on first run without the pipeline step.

Run the test suites:

```bash
cd pipeline && pytest -q            # 31 tests: terrain math, spatial-CV leakage, privacy, roll-up
cd app && npm run lint && npx tsc --noEmit
```

## What this is, and is not

This map combines terrain (elevation, slope, flow accumulation, HAND,
TWI), drainage and water bodies, land cover/imperviousness, rainfall, past
flood evidence, and citizen reports into a **susceptibility score with
uncertainty**, shown at the ~100 m cell level and rolled up to wards with
the within-ward spread always visible (a single ward number hides
street-level variation — the modifiable areal unit problem).

It is **not**:
- a flood forecast for any date or storm,
- an official government hazard map,
- a safety certificate for any property or route,
- based on real-time sensors unless a layer is explicitly labelled
  real-time (only Rain Mode's current/forecast precipitation, from
  Open-Meteo, is).

This framing is enforced in the code and copy, not just this README: see
`app/app/method/page.tsx`, the disclaimer banner in every page, and the
"synthetic demo" labels in `data/sources.json`.

## Real data vs. seed/demo data — be honest about this

This build ships over a **small synthetic demo area** (a patch of the
Adyar basin, not the full city) so it runs end-to-end on first checkout.
**Almost every layer in the shipped data is synthetic**, generated
deterministically by `pipeline/src/neer_nokku/seed_data.py` — fake DEM,
fake rainfall totals, fake "SAR-style" flood labels, fake ward boundaries.
`data/sources.json` marks every layer's status (`demo_synthetic` vs
`fetchable_live`) and the app's Downloads page renders that table with a
coloured badge per layer so nobody mistakes demo output for the real
city.

Two things in this build are **real**, not synthetic:
1. **OpenStreetMap water/drainage** for the demo bounding box, via
   `pipeline/src/neer_nokku/fetch_osm_water.py` (Overpass API, no key,
   ODbL licence).
2. **Rain Mode's weather data**, via `app/app/api/rain/route.ts`, a live
   proxy to Open-Meteo (free, non-commercial use, CC BY 4.0, attribution
   shown in the UI).

To move from demo to real: replace `pipeline/src/neer_nokku/seed_data.py`'s
outputs with real rasters/vectors (GLO-30/FABDEM DEM, ESA WorldCover,
IMERG/ERA5-Land, Sentinel-1 SAR extents, real GCC ward boundaries once
their licence is confirmed — see the note in `data/sources.json`, the
dataset we found returned HTTP 403 when checked automatically) feeding the
exact same `terrain.py` / `mci.py` / `ml.py` / `rollup.py` functions. The
method doesn't change; only the inputs do.

## Methodology (summary)

- **Terrain hydrology** (`pipeline/src/neer_nokku/terrain.py`): priority-flood
  depression filling, D8 flow direction/accumulation, slope, TWI, HAND
  (height above nearest drainage), distance-to-water, and a windowed local
  relative-elevation percentile — all written from scratch in numpy/scipy
  (the role the spec assigns to WhiteboxTools/GRASS/PySheds) and unit
  tested against hand-checked tiny grids.
- **Multi-criteria index** (`mci.py`): a documented, adjustable weighted
  sum over normalized features, with an `EXPERT_AHP_WEIGHTS` set and a
  `PUBLISHED_BASELINE_WEIGHTS` set (the typical parameter mix in existing
  Chennai flood-susceptibility studies) for an honest side-by-side
  comparison, plus elevation-only/TWI-only/HAND-only single-feature
  baselines.
- **ML models** (`ml.py`): logistic regression and random forest, with
  **leakage-safe spatial block cross-validation** (GroupKFold over coarse
  spatial blocks — tested in `tests/test_spatial_cv.py` to confirm no
  block ever splits across train/test) and **event-based hold-out**
  (train on some flood events, test on a withheld one).
- **Uncertainty** (`uncertainty.py`): combines (a) a DEM-choice ensemble —
  the index recomputed under several DEM realizations perturbed to match
  literature-reported ~1–2 m vertical error in built-up terrain, (b) MCI
  weight-set sensitivity, and (c) model disagreement (MCI vs. logistic
  regression vs. random forest) into a per-cell confidence band.
- **DEM comparison** (`dem_compare.py`): benchmarks candidate DEMs against
  reference points and reports both vertical error (RMSE/MAE) and the
  downstream impact of DEM choice — rank correlation and % of cells that
  change susceptibility band.
- **Roll-up** (`rollup.py`): area- and population-weighted ward
  aggregation, always alongside the within-ward min/p25/median/p75/max so
  the single number is never presented without its spread.
- **Citizen reports** (`citizen_reports.py`): CSV/GeoJSON/Open311 import,
  validation, text sanitization, duplicate-cluster detection, and location
  generalization to the ~100 m grid cell **before anything public is
  produced** — there is no code path that exports an exact reported
  coordinate.

## Evaluation — read this before citing any number

`data/processed/evaluation.json` (and the app's **Method & limits** page)
report AUC, PR-AUC, Brier score, and top-10/20/30% capture for every model
and baseline, an event-based hold-out, and the DEM comparison. **These
numbers are computed on this build's synthetic seed data.** They
demonstrate the evaluation *method* — spatial block CV, event hold-out,
DEM sensitivity, baseline comparison — end-to-end and correctly, not
real-world Chennai flood-prediction performance. Re-run the pipeline
against real DEM/SAR/rainfall data before treating any number here as a
result about Chennai.

Evaluation work not yet done in this build (tracked honestly, not
hidden): comparison against the JICA flood hazard maps and published
academic inundation models; the 15-resident ground-truth check; the
8-person communication test on ward-card wording; a HEC-RAS/SWMM scenario
model for the Adyar basin. These are exactly the tasks the original brief
calls for beyond a single build session — the architecture (methodology
JSON, evaluation JSON, Method & limits page) is built to receive their
results without any redesign.

## The app

Next.js 16 (App Router, TypeScript, Tailwind, MapLibre GL for the map),
installable as a PWA (manifest + a small hand-written service worker —
`app/public/sw.js` — doing stale-while-revalidate for `/data/*` and
cache-first for the app shell, so previously-loaded wards/cells keep
working on a weak or dropped connection), fully bilingual (English/Tamil,
`app/messages/en.json` and `ta.json`, toggled client-side and persisted in
`localStorage`).

Pages: map with layer toggles and an equity/exposure overlay, ward detail
cards (score band, confidence, top reasons, within-ward spread, evidence,
"what's unknown", share-as-image for WhatsApp with the disclaimer baked
into the image), ward compare, Rain Mode (live Open-Meteo + "pay attention
here" + official alert links — it never states a place will or won't
flood), a monsoon preparedness checklist, a citizen waterlogging report
form (geolocation → generalized server-side, depth category, notes;
**photo upload is present in the UI but not yet persisted** — no
face/number-plate redaction pipeline is wired up, so this build does not
store or publish photos rather than make a privacy promise it can't
keep), data downloads (GeoJSON + a combined GeoPackage + methodology +
evaluation JSON, each licence shown), and Method & limits.

No payments, no ads, no telemetry.

### Known app-level limitations

- **Citizen report persistence**: `app/app/api/report/route.ts` writes to
  a local JSON file for the demo. On a stateless/serverless deployment
  (e.g. Vercel Functions) that file does **not** persist across
  invocations — a real deployment needs a real moderated datastore. The
  validation/generalization/rate-limiting logic is production-shaped; the
  storage is not.
- **OSM basemap tiles**: the map uses `tile.openstreetmap.org` directly,
  which OSM's own tile usage policy scopes to light/dev use. Before any
  real production traffic, point `app/lib/mapStyle.ts` at a dedicated
  provider instead.
- **Tamil translations** have not yet been through the spec's 8-person
  communication test or native-speaker review — they're structurally
  complete (every English key has a Tamil counterpart) but should be
  checked by Tamil speakers before this is put in front of the public.
- **Ward boundaries are synthetic/schematic**, not the official 2022 GCC
  delimitation — see `data/sources.json`.

## Ethics & privacy

- Exposure (who's near water, how dense) and vulnerability context are
  shown as a separate, optional overlay, not folded into the headline
  score, and the UI avoids stigmatizing language about neighbourhoods.
- Citizen report locations are generalized to the ~100 m grid before
  anything is shown publicly; no exact coordinate is ever stored
  server-side past the point of generalization in the pipeline's own
  import path (`citizen_reports.py`).
- No personal data is collected by default; no account is required to
  view the map; no analytics/telemetry are wired into this build.
- Every output is labelled with its uncertainty and data vintage; the
  word "safe" is deliberately absent from this codebase's user-facing
  copy.

## Licence

Code in this repository: MIT (add a LICENSE file with your organisation's
preferred licence before publishing). Data: each layer's own licence, as
listed in `data/sources.json` and surfaced in the app's Downloads page —
this project does not claim ownership of upstream data and does not
redistribute any dataset whose licence wasn't verifiable (see the GCC
ward-boundary note above).
