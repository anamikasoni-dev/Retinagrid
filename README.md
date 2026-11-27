# RetinaGrid

A working Flask + OpenCV **prototype** for screening fundus (retina) photos for
diabetic retinopathy (DR) risk — image capture, automated quality gating,
explainable heuristic triage grading, doctor review, a passwordless doctor
profile, passwordless patient lookup (by Patient ID / Case Code, e.g.
`RG-10245`), a live programme dashboard, simulated resource telemetry, and
an animated 3D hero background.

> **Important framing.** The triage grading here is a transparent, rule-based
> heuristic (lesion-blob density → severity level), **not** a trained/validated
> deep-learning model. This is a triage-support prototype, not a diagnostic
> device — every result must be confirmed by a qualified ophthalmologist.

---

## Quick start

```bash
pip install -r requirements.txt
cp .env.example .env      # then edit .env — SECRET_KEY etc. Never commit .env.
python3 run.py
```

Open **http://127.0.0.1:5000**. No external services, API keys, or internet
connection are needed.

---

## Project structure (modular package)

```
retinagrid-3/
├── run.py                      Dev-server entry point
├── requirements.txt
├── requirements-dev.txt          Adds pytest for running tests/
├── .env.example                  Template for local secrets — copy to .env
├── .gitignore                     Keeps secrets/DB/images/model weights out of git
├── data/                          Created automatically — SQLite DB + images/ (git-ignored)
├── tests/
│   ├── conftest.py                 Per-test app fixture (isolated temp DB/image dir)
│   ├── test_image_pipeline.py       Unit tests for the OpenCV pipeline
│   └── test_api.py                  End-to-end API tests (screen → list → detail → report, doctors, benchmarks)
└── app/
    ├── __init__.py                Application factory (create_app)
    ├── config.py                   Development/Production/Testing config classes
    ├── routes/                     API + page routes, one Blueprint module per resource
    │   ├── screening.py, cases.py, reports.py, patients.py, stats.py
    │   └── doctors.py, benchmarks.py, telemetry.py
    ├── models/
    │   ├── __init__.py
    │   └── database.py              SQLite persistence (cases, doctors, benchmark_entries)
    ├── storage/
    │   ├── __init__.py
    │   └── image_store.py            Writes/reads case images to/from disk (data/images/<case>/)
    ├── services/
    │   ├── __init__.py
    │   ├── image_pipeline.py        OpenCV image analysis pipeline
    │   ├── report_pdf.py            PDF report generator (reportlab)
    │   └── telemetry.py             Simulated resource-telemetry generator
    ├── templates/
    │   └── index.html               Single-page frontend shell
    └── static/
        ├── css/style.css            Styling incl. 3D-clinical visual layer
        ├── img/logo.svg              Placeholder brand mark (swap with your real logo)
        └── js/
            ├── bg-canvas.js           Hero motion canvas — vascular node network
            ├── bg.js                   Cursor parallax for the ambient glow layer
            ├── tilt.js                 3D pointer-tilt effect for image cards
            └── app.js                  All frontend logic
```

---

## What's in this version

### 1. Hero motion canvas (animated 3D background)
`app/static/js/bg-canvas.js` — a fixed, full-viewport HTML5 `<canvas>`
rendering a continuously drifting node/edge network styled like a retinal
vascular grid: glowing nodes, thin connecting "vessel" lines between nearby
nodes, a soft trailing motion-blur (achieved by a low-alpha fill each frame
instead of a hard clear), and pointer interactivity — nodes gently bend away
from the cursor. It's layered above an ambient CSS gradient-orb wash
(`bg.js` gives those orbs their own cursor-parallax) for extra depth.
Respects `prefers-reduced-motion` (falls back to a single static frame).

### 2. Doctor profile — sign in, add patients, and a personal mini-dashboard
Clicking the **Doctor profile** tab now asks for the doctor's name first
(passwordless sign-in), then reveals: a mini-dashboard of that doctor's own
stats (total patients, referred, borderline, awaiting review), an **"Add a
patient to my roster"** form right there in the tab (name, ID, age, eye,
screening centre, image — runs the same `/api/screen` pipeline, doctor
pre-filled), and the existing patient list with thumbnails below it.

### 3. 3D pointer-tilt on image cards
`app/static/js/tilt.js` — wrap any image in a `.tilt-stage` container and
call `RetinaTilt.attach(imgEl)`. Used on the capture preview, AI analysis
image, and doctor-review image: `perspective(900px) rotateX() rotateY()`
tracking the cursor position over the image.

### 4. Modular backend package, environment-based config, and a real test suite
Routes, data access, and image/report/telemetry services are separated into
their own modules under `app/` (routes now split one-Blueprint-per-resource
under `app/routes/`), wired together by an application factory
(`create_app(config_object=None)` in `app/__init__.py`). `app/config.py`
provides `DevelopmentConfig` / `ProductionConfig` / `TestingConfig`, so
tests run against a fully isolated temp DB and image folder
(`tests/conftest.py`) instead of the real `data/` directory — run them with
`pip install -r requirements-dev.txt && pytest`.

### 5. Passwordless profiles
- **Patient**: `GET /api/patients/<id>/cases` — Patient ID or Case Code only
  (e.g. `RG-10245`), no login.
- **Doctor**: `POST /api/doctors` (get-or-create by name, case-insensitive)
  + `GET /api/doctors/<id>/patients` for their full roster with images.

### 6. Resource telemetry (simulated — clearly labeled)
`GET /api/telemetry` returns a simulated bandwidth / processing-latency /
queue-load / throughput snapshot, generated by `app/services/telemetry.py`.
It scales loosely with real case volume so a demo run looks organic, but
every response carries `"simulated": true` and a note field, and the UI
shows a **Simulated** badge — this is for capacity-planning demos, not a
real infrastructure measurement.

### 7. Programme benchmark widget — user-entered and cited, not fabricated
`GET/POST/DELETE /api/benchmarks`. Deliberately **not** pre-filled with
figures for real institutions (e.g. Aravind Eye Hospital, Sankara
Nethralaya): RetinaGrid's grading engine is an unvalidated heuristic, so an
invented accuracy comparison against a named hospital would misrepresent
both. Instead, the dashboard has an editable form — you add your own
published, cited reference figures (source, metric, value, citation/URL) if
you want a comparison point, and can remove them just as easily.

### 8. "Please upload a clear image" flow
Both a server-side authoritative quality gate (`image_pipeline.quality_check`,
returns a `reasons` list) and an instant client-side canvas-based pre-check
(before the file is even uploaded) drive a modal popup telling the operator
exactly what's wrong (blurry / too dark / low contrast / out of frame).

### 9. Secrets hygiene
`SECRET_KEY` and `MAX_UPLOAD_MB` are read from the environment (`.env` via
`python-dotenv`, optional — the app still boots without it). `.gitignore`
excludes `.env`, `*.db` (patient photos + IDs live here), `uploads/`,
common model-weight file extensions (`*.pt`, `*.pth`, `*.onnx`, `*.h5`,
`*.weights`), and caches/editor junk.

---

## Logo

`app/static/img/logo-icon.png` (square mark, sidebar top-left) and
`app/static/img/logo-full.png` (icon + wordmark, doctor sign-in card) are
your real supplied logo, background-removed and cropped. Replace either
file (same filename) if you want to update the branding later.

---

## The image analysis pipeline (`app/services/image_pipeline.py`)

1. **Quality check** — Laplacian variance (sharpness), mean brightness
   (illumination), std dev (contrast), non-zero pixel ratio (field of view).
2. **Enhancement** — CLAHE (adaptive histogram equalization) + denoising.
3. **Lesion detection** — Sobel-gradient blob candidates classified as
   microaneurysm-/haemorrhage-/exudate-like.
4. **Severity grading** — weighted lesion score → ICDR-style Level 0–4,
   3-tier triage (`no_dr` / `borderline` / `refer`), heuristic (non-calibrated)
   confidence. Isolated behind one call so a future trained/validated model
   can be swapped in without touching the rest of the pipeline.
5. **Segmentation overlay** + **JET-colormap heatmap** for explainability.

## Data & image storage (`app/models/database.py`, `app/storage/image_store.py`)

SQLite (path configurable via `RETINAGRID_DB_PATH` / `RETINAGRID_DATA_DIR`,
defaults to `data/retinagrid.db`), three tables: `cases`, `doctors`,
`benchmark_entries`. Case rows store only small relative *paths* to each
image — the actual PNG bytes live on disk under `data/images/<case_code>/`
(`RETINAGRID_IMAGE_DIR` to override), one file per original/enhanced/
segmented/heatmap image. This keeps the DB file small and fast regardless
of image resolution or case volume, and mirrors how a real deployment would
work if that folder were swapped for a mounted volume or object storage
later. `app/storage/image_store.py` is the only place that touches image
bytes on disk; everywhere else in the app deals in the same base64
data-URL shape the frontend has always used.

## API endpoints

| Method | Route | Purpose |
|---|---|---|
| POST | `/api/screen` | Upload image + metadata, run pipeline, store case |
| GET | `/api/cases` | List all cases (lightweight) |
| GET | `/api/cases/<id>` | Full case detail incl. images |
| POST | `/api/cases/<id>/review` | `{"action": "approve"\|"override"}` |
| GET | `/api/cases/<id>/report` | Download PDF report |
| GET | `/api/patients/<id>/cases` | Passwordless patient history |
| GET | `/api/stats` | Programme-wide totals |
| GET | `/api/stats/centres` | Per-centre volume/rejection rate |
| GET | `/api/telemetry` | Simulated resource telemetry |
| POST | `/api/doctors` | Get-or-create a passwordless doctor profile |
| GET | `/api/doctors` | List all doctor profiles |
| GET | `/api/doctors/<id>/patients` | A doctor's patient roster, with images |
| GET/POST | `/api/benchmarks` | List / add user-entered, cited benchmark figures |
| DELETE | `/api/benchmarks/<id>` | Remove a benchmark entry |

---

## Terminology & branding

**RetinaGrid** throughout; **"Screening Centre"** everywhere (never "Field
Site" — the underlying DB column is still named `phc` internally, cosmetic
only). Palette: Deep Forest Teal `#0B4F4A`, Obsidian Teal `#083935`, Linen
`#F3F4EE`, Dark Slate text `#152420`; triage colours No DR `#2F7D4F`,
Borderline `#C97A2B`, Refer `#B23A2E`. No blue anywhere in the theme.

## Not yet done / next steps toward real deployment

This is a prototype. Before any real patient use: swap the heuristic grader
for a trained/validated model, add authentication/access control, encrypt
the database at rest, and get the appropriate regulatory review.
