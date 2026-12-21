# Buea Power Manager

During heatwaves in Buea (Cameroon), electricity demand exceeds what the grid can supply and districts are cut in turn (délestage). In this turn-based game the player is the grid operator: each hour they choose which districts to cut and which cooling centres to open, to protect the hospital and vulnerable people without causing a blackout.

HTL Team (Tchoula Houchi Loic Ryan & Nadine Abla) · AI Game Jam 2026/27 · Scenario B – Heatwave & Energy.

## Setup and controls

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate         # creates the session table
python manage.py runserver
```

Open http://127.0.0.1:8000/. Controls: *to be completed (step 2)*.

| Command | Use |
|---|---|
| `python manage.py runserver` | Play the game |
| `python manage.py test game` | Run the engine tests |
| `python manage.py evaluate` | AI vs baselines over the same 20 games |

## Architecture

![Architecture](docs/architecture.png)

| Module | Role |
|---|---|
| `game/engine/config.py` | All game numbers and data, separated from code |
| `game/engine/simulation.py` | Game state and rules: demand, blackout, score, fairness, cooling centres |
| `game/engine/predictor.py` | AI advisor: demand forecast, cut plan, explanation |
| `game/engine/baseline.py` | Baselines used for comparison: rotation and greedy |
| `game/engine/evaluation.py` | Plays the same games with each strategy, without display |
| `game/views/` (`game_view.py`, `ai_view.py`), `game/urls.py` | Class-based Django views: read the state from the session, call the engine, render |
| `game/templates/game/` | Game page (HTML + Bootstrap) |
| `game/management/commands/evaluate.py` | Headless evaluation |

`game/engine/` is pure Python (no Django import), so it can be tested and evaluated without a browser.

## AI component

*To be completed (step 3).*

## Evaluation

We compare the AI advisor with two baselines without prediction, on the **same 20 games** (seeds 1–20, so every strategy faces exactly the same demand). Run it with `python manage.py evaluate` (about 1 s).

- **Rotation (today):** cuts a different district each hour, in a fixed order, like the délestages in Buea today.
- **Greedy (last hour):** assumes the coming hour will be like the last one and cuts districts until that fits under capacity.

| Strategy (20 games × 5 days) | Blackouts | Mean score | Games won | Hours survived (of 60) |
|---|---|---|---|---|
| Rotation (today) | 60 | 654 | 0/20 | 16.8 |
| Greedy (last hour) | 60 | 150 | 0/20 | 9.4 |
| **AI advisor** | **6** | **4054** | **20/20** | **60.0** |

Result: both baselines reach 3 blackouts and lose every game; the AI wins all 20 with 10× fewer blackouts. On the 1-day demo mode the AI makes 1 blackout in 20 games against 34 for the rotation. No strategy ever cuts the hospital.

Why the greedy baseline fails: demand rises during the afternoon and the evening, so "like the last hour" is always one step behind. This is exactly what the AI's forecast fixes.

## Team and roles

| Member | Role |
|---|---|
| Loic | Game engine and AI (`game/engine/`, tests, evaluation) |
| Nadine | Templates and user interface (`game/templates/`, `game/static/`) |

Work rules: one branch per feature, small commits, merge into `main` often. Tell the other person before changing `game/views/`, `urls.py` or `config/settings.py`. Never commit `.env` or `db.sqlite3`.

Detailed requirements and checklist: [docs/requirements.md](docs/requirements.md). Game rules: [docs/game_rules.pdf](docs/game_rules.pdf).

## Reuse

| Resource | Licence | Use |
|---|---|---|
| Python | PSF | Language |
| Django 5.2 | BSD-3-Clause | Web framework (MVT) |
| python-dotenv | BSD-3-Clause | Reads the `.env` file |
| Bootstrap 5.3.3 | MIT | Page layout |
| Bootstrap Icons 1.13.2 | MIT | Icons |
| Claude Code (Anthropic) | – | AI coding assistant |

## Limits, risks, next steps

*To be completed (step 5).*
