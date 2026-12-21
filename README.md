# Buea Power Manager

**Real problem:** during heatwaves in Buea (Cameroon), electricity demand exceeds what the grid can supply, so districts are cut in turn (délestage) and the hospital and vulnerable people are put at risk.

In this turn-based game the player is the grid operator: each hour they choose which districts to cut and which cooling centres to open, to protect the hospital and vulnerable people without causing a blackout. An AI advisor forecasts the coming hour and proposes a plan.

**Who it is for:** students and residents of Buea, to understand why délestage happens and why it is hard to make it fair; and as a training tool for junior grid operators.

HTL Team (Tchoula Houchi Loic Ryan & Nadine Abla) · AI Game Jam 2026/27 · Scenario B – Heatwave & Energy.

**Repository:** https://github.com/loic-houchi/impact-challenge

## Setup and controls

```bash
git clone https://github.com/loic-houchi/impact-challenge.git
cd impact-challenge
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate         # creates the session table
python manage.py runserver
```

Open http://127.0.0.1:8000/.

Controls (mouse only):

- **District card:** click to cut or restore the district (green = powered, red = cut).
- **Cooling centre:** Open / Close button (+5 MW, works only if its district is powered).
- **Next hour:** play the hour with your choices; the real demand is revealed only then.
- **Apply AI plan:** set the districts and centres as the AI advisor proposes.
- **Auto mode:** the AI decides before every hour.
- **New game** (5 days) or **Demo** (1 day, about 1–2 minutes).

Without a browser: `python -m game.engine.play_terminal --demo` (numbers cut/restore districts, `a`/`b` open/close centres, Enter plays the hour).

| Command | Use |
|---|---|
| `python manage.py runserver` | Play the game |
| `python manage.py test game` | Run the tests (engine, AI, baselines, views) |
| `python manage.py evaluate` | AI vs baselines over the same 20 games |
| `LOG_LEVEL=DEBUG` in `.env` | Shows the AI's forecast for every district in the terminal |

## Architecture

![Architecture](docs/architecture.png)

| Module | Role |
|---|---|
| `game/engine/config.py` | All game numbers and data, separated from code |
| `game/engine/simulation.py` | Game state and rules: demand, blackout, score, fairness, cooling centres |
| `game/engine/predictor.py` | AI advisor: demand forecast, cut plan, explanation |
| `game/engine/baseline.py` | Baselines used for comparison: rotation and greedy |
| `game/engine/evaluation.py` | Plays the same games with each strategy, without display |
| `game/engine/play_terminal.py` | Plays the engine in the terminal (testing without a browser) |
| `game/views/game_view.py` | Class-based views of the game loop: read the state from the session, call the engine, render |
| `game/views/ai_view.py` | Views of the AI advisor: apply the AI plan, auto mode |
| `game/urls.py` | Routes of the page and of the player's actions |
| `game/templates/game/` | Game page (HTML + Bootstrap) |
| `game/management/commands/evaluate.py` | `manage.py evaluate`: prints the AI vs baselines table |
| `game/tests/` | Tests of the engine, AI, baselines and views (`manage.py test game`) |
| `config/` | Django settings (including logging) and root URL |
| `.github/workflows/tests.yml` | Continuous integration: GitHub runs the tests and the evaluation on every push |

`game/engine/` is pure Python (no Django import), so it can be tested and evaluated without a browser.

## AI component

The AI advisor (`game/engine/predictor.py`) combines **prediction** and **planning** (requirement M2). It only uses what a real operator knows: the actual demand of the hours already played and the public rules. It never reads the demand of the coming hour.

1. **Forecast (statistical time series).** For each district, the AI learns a demand *level* for the day: each observed demand is divided by the daily profile of its hour, then averaged, so the noise cancels out as the day goes on. Forecast = level × profile of the coming hour. At 12:00 no hour of the day is known yet, so the AI uses yesterday's level × the heatwave trend (yesterday / the day before).
2. **Adaptive safety margin.** Margin = 2 × the mean absolute error of the AI's own past forecasts. When the AI is often wrong, it becomes more careful.
3. **Planning (exhaustive search).** The AI tries every plan: 32 ways to cut the 5 districts × 4 ways to open the 2 cooling centres. It keeps the plan with the most points (population, fairness penalties, cooling bonus) whose forecast load stays under *capacity − margin*. The hospital is never cut. 128 plans take under a millisecond.
4. **Explanation (S2).** The page shows why, for example: *"Forecast 14:00: 93 MW, capacity 87 MW. I cut Mile 17 (20 MW, -20 pts): the cheapest way to stay under 83 MW. I restore Great Soppo for fairness (the penalty grows each hour). Heat hour: I open Molyko school, Buea Town church (+10 pts each)."*

| | |
|---|---|
| Input | History of actual demand per district and hour, current cuts and fairness counters, capacity |
| Output | Forecast (MW), margin (± MW), districts to cut, centres to open, expected points, explanation |
| Interface | `advise(state)` returns the plan; `apply_plan(state, plan)` applies it (button *Apply AI plan* or *Auto mode*) |

**Why this technique.** Little data per game (12 to 60 hours), so a simple statistical model is more reliable than machine learning. Exhaustive search finds the best plan for sure, and every decision can be explained in one sentence. Everything runs offline, with no API key, and 20 games are evaluated in about a second.

**What we tried first.** "Mean of the same hour on previous days + linear trend": with only 1–2 previous days, a line through noisy points made large errors (38 blackouts on 20 games). Learning the level from all hours observed today reduced this to 22, and a margin of 2× the error to 6 (see `AI_MARGIN_FACTOR` in `config.py`).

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
| Loic | Game engine and rules, AI advisor, baselines and evaluation, Django views and URLs, tests, README |
| Nadine | User interface: page layout, district cards, gauge, cooling centres, AI panel, end screen (`game/templates/`, `game/static/`), template tests (`game/tests/test_templates.py`) |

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
| Pre-trained models | – | None: the AI is our own code (statistics + search) |
| Assets (images, sounds) | – | None: the interface uses only Bootstrap and Bootstrap Icons |
| Django documentation | BSD-3-Clause | Tutorial reference for class-based views and sessions |
| Claude Code (Anthropic) | – | AI coding assistant: helped write the engine, AI, tests and documents; every part was reviewed and can be explained by the team |

## Limits, risks, next steps

**Design decisions** (all numbers in `game/engine/config.py`):

- The random noise of demand depends only on (seed, day, hour, district), never on the player's choices, so every strategy can be compared on exactly the same games.
- The −10 heat penalty applies when no cooling centre is *working* (open and powered); otherwise opening a centre in a cut district would avoid the penalty for free.
- The fairness penalty does not apply to the hospital, which already costs −50 per hour.
- During a blackout the fairness counters do not change: the whole city is off, not a choice.
- The game state lives in the Django session (no database tables): a game lasts minutes and does not need to be saved.

**Logging and automation.**

- Logging (`game` logger, settings in `config/settings.py`): every player action, every AI decision with its explanation, and the result of every hour are written to the terminal, so a game can be replayed and debugged from the log.
- Continuous integration (GitHub Actions): on every push, GitHub installs the project, runs the 72 tests and the AI evaluation.

**Limits.**

- The demand model is simplified: fixed hourly factors and ±10 % noise. Real demand also depends on the weather forecast, holidays and events.
- The AI knows the public daily profile (hour factors, market closing). On a real grid this profile would have to be learnt from past data.
- The AI optimises the coming hour only; it does not plan several hours ahead (for example, cutting a district now to keep room for the evening peak).
- It still makes about 1 blackout every 3 games, because a larger margin would cut more people.

**Risks.**

- Real data: load data per district in Buea is not public; the game needs real figures (e.g. from the utility) to be more than a training tool.
- Fairness: an AI that optimises points could always cut the same districts; the fairness penalty limits this, but the weights are a political choice, not a technical one.
- Over-trust: an operator could follow the AI blindly; the explanation is there so the human stays in control.

**Next steps.**

- Plan several hours ahead (search over the evening), and learn the daily profile from history instead of using the rules.
- Use a real weather forecast (temperature) as an input of the forecast.
- Interfaces to other systems (S5): send the planned cuts of the next hour by SMS or Telegram to the residents of the districts concerned.
- A multiplayer mode where each player manages one district and must negotiate the cuts.
