# Suggestion Router

Routes inline writing suggestions by quality, preference, latency, and cost, then measures accept rate, annoyance, and suppression quality.

Status: Working prototype. Stack: Python, SQLite, FastAPI optional.

## System Architecture

```text
Writing Context Plus Preference Profile
  |
  v
Small Tier Candidate     Large Tier Candidate
  |                              |
  +--------------+---------------+
                 |
                 v
     Protected Term Guardrail
                 |
                 v
 Preference Memory Plus Utility Score
                 |
                 v
   Latency Budget Plus Cost Budget
                 |
                 v
       Show or Suppress or Defer
                 |
                 v
  Decision Trace Plus Preference Events
                 |
                 v
 Preference Pairs Plus Regression Evals
```

The router treats showing a suggestion as a product decision with a cost. A correct edit can still fail when it arrives late, breaks a protected term, fights the user tone, or interrupts typing for a low value nit.

## Core Capabilities

* **Tier routing**: A small fast tier and a large slow tier compete on quality estimate, confidence, latency, and cost for every case.
* **Protected term guardrail**: Candidates that alter protected names, numbers, legal wording, code terms, or technical terms get blocked before scoring wins.
* **Preference memory**: Tone match and per profile accept and dismiss history shift utility for each edit type.
* **Show suppress defer**: Strong chat suggestions that break the latency budget defer until a typing pause, while stale and low value cases suppress.
* **Sensitive context bar**: Code, legal wording, numbers, and names require higher confidence and quality before a suggestion can show.
* **Preference pair export**: Accepted versus dismissed suggestions become chosen and rejected pairs with quality filters, deduplication, and a train validation split.
* **Regression suite**: Baselines and ablations report accept rate, annoyance rate, violation rate, quality, latency, cost, and suppression precision.

## Tech Stack

| Layer | Choice | Reason |
|---|---|---|
| Language | Python 3.11 plus | Standard library core keeps runs reproducible |
| Routing | Deterministic utility score | Every decision carries readable reasons |
| Storage | SQLite | Decisions and preference events persist with zero setup |
| API | FastAPI optional extra | Typed request models for service use |
| Tests | unittest | Eighteen tests run with no downloads |
| Data | Synthetic fixtures | Planted edge cases carry known outcome labels |

## Quickstart

### Prerequisites

Python 3.11 or later. No API key and no network access are required for the core system, tests, or benchmark.

### Local Setup

```bash
git clone https://github.com/stack-overflow-survivor/suggestion-router-evals.git
cd suggestion-router-evals
python3 data/generate_fixtures.py
PYTHONPATH=src python3 -m unittest discover -s tests
python3 evals/run_benchmark.py
PYTHONPATH=src python3 -m suggestion_router.cli --case-id case_0020
```

### API Server

```bash
pip install -e ".[api]"
PYTHONPATH=src uvicorn suggestion_router.api:app --reload
```

## Benchmarks and Evaluation

The synthetic fixture holds 360 writing cases across email, docs, and chat, with 6 preference profiles and 720 tier candidates. Categories cover high value corrections, low value nits, protected term risk, tone conflict, stale context, and sensitive context with code, legal wording, numbers, or names.

Preference pair export produced 97 pairs from accepted versus dismissed outcomes, split into 80 train pairs and 17 validation pairs. No model was fine tuned in this repo. The export only prepares clean data for a later post training run.

| Variant | Shown | Accept Rate | Annoyance Rate | Violation Rate | Quality | Suppression Precision | p50 Latency | p95 Latency | Cost per 1000 |
|---|---|---|---|---|---|---|---|---|---|
| Always large | 360 | 73.9 percent | 23.9 percent | 8.6 percent | 0.848 | 0.0 percent | 440 ms | 625 ms | 3.47 USD |
| Always small | 360 | 38.1 percent | 54.4 percent | 17.5 percent | 0.721 | 0.0 percent | 68 ms | 96 ms | 0.40 USD |
| Confidence threshold | 335 | 72.5 percent | 23.9 percent | 11.0 percent | 0.848 | 32.0 percent | 356 ms | 617 ms | 2.62 USD |
| Full with no preference | 224 | 83.0 percent | 10.7 percent | 0.0 percent | 0.826 | 48.2 percent | 78 ms | 585 ms | 1.57 USD |
| Full with no guardrail | 260 | 70.8 percent | 26.2 percent | 15.0 percent | 0.815 | 44.7 percent | 90 ms | 586 ms | 1.61 USD |
| Full with no budget | 243 | 86.0 percent | 9.5 percent | 0.0 percent | 0.839 | 44.4 percent | 90 ms | 596 ms | 1.67 USD |
| Full router | 212 | 83.5 percent | 12.7 percent | 0.0 percent | 0.826 | 41.6 percent | 65 ms | 585 ms | 1.46 USD |

Against always large, the full router lifts accept rate by 9.6 points, cuts annoyance by 11.2 points, removes protected term violations, cuts p50 latency from 440 ms to 65 ms, and cuts cost per 1000 suggestions from 3.47 USD to 1.46 USD. The trade off is real. Mean shown quality drops from 0.848 to 0.826 because the router often picks the small tier and suppresses borderline cases.

Ablations keep the story honest. Removing the guardrail brings back a 15.0 percent violation rate. Removing budgets improves accept rate and annoyance on this fixture while raising cost and p50 latency. Preference memory does not clearly win here, since the no preference variant matches accept rate with lower annoyance at higher cost.

* **Honest limit**: Outcome labels come from a synthetic rule with planted categories, so results prove routing logic on known edge cases rather than real user impact.
* **Honest limit**: Suppression precision stays near 42 percent, which means many suppressed cases had an acceptable candidate that the router judged too risky or too costly.
* **Honest limit**: Candidate text is templated, latency and cost are simulated profiles, and no model was fine tuned or served in this repo.
* **Next test**: Replay logged accept and dismiss events, calibrate utility weights per surface, and gate releases on annoyance and violation regressions before accept rate gains count.

Full machine readable results live in `evals/report.json`. Sample input and output live in `examples/sample_query.json` and `examples/sample_response.json`.

## Project Structure

```text
suggestion_router_evals/
  README.md
  pyproject.toml
  src/
    suggestion_router/
      agent.py
      api.py
      cli.py
      dataset.py
      guardrails.py
      pairs.py
      preferences.py
      router.py
      schemas.py
      store.py
  data/
    generate_fixtures.py
    fixtures/
  evals/
    baselines.py
    report.json
    run_benchmark.py
  examples/
    sample_query.json
    sample_response.json
  tests/
```
