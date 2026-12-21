# Buea Power Manager: requirements and work split

Full game rules: [game_rules.pdf](game_rules.pdf). Architecture: [architecture.png](architecture.png).
Challenge brief: `challenge_brief_1.png` to `challenge_brief_4.png`.

Schedule: code freeze **14:45**, README + diagram ready **15:00**, demo = 4 min live + 6 min questions.

## Who codes where

| Folder / file | Owner | Content |
|---|---|---|
| `game/engine/config.py` | Loic | All numbers and data (no logic) |
| `game/engine/simulation.py` | Loic | `GameState`, toggle district/centre, `next_hour()` |
| `game/engine/predictor.py` | Loic | AI advisor: forecast + cuts + explanation |
| `game/engine/baseline.py` | Loic | Rotation strategy (no prediction) |
| `game/management/commands/evaluate.py` | Loic | `python manage.py evaluate` (AI vs baseline, 20 games) |
| `game/tests/` | Loic | Engine tests |
| `game/templates/game/` | Nadine | `base.html` (layout), game page, AI panel, end screen |
| `game/static/game/` | Nadine | CSS (and images) of the game |
| `game/views/` (class-based), `game/urls.py` | Both | Agree before changing |
| `README.md` | Both | Final README (step 5) |

Rule: `game/engine/` is pure Python, never `import django` there.

Until the engine exists, Nadine can build the page with fake data passed from the view
(for example a list of districts with `name`, `demand_mw`, `powered`).

## Work order

1. `engine/config.py` + `engine/simulation.py` + tests (Loic). In parallel: page layout with fake data (Nadine).
2. Views + templates: playable game loop in the browser → **M1**.
3. `engine/predictor.py` + advice panel → **M2**, and showing why the AI decided → **S2**.
4. `engine/baseline.py` + `evaluate` command → **M3**.
5. README following the template → **M5**.

## Checklist from the brief

| Code | Requirement | Status |
|---|---|---|
| M1 | Playable game loop (start, input, goal, win/lose or score), shown live | Engine + views done; waiting for the UI page (Nadine) |
| M2 | AI component that changes the gameplay (prediction + planning) | ☑ `game/engine/predictor.py` |
| M3 | Evaluation: AI vs baseline, one clear number | ☑ `manage.py evaluate`: AI 6 blackouts / 20 games vs 60 for the rotation |
| M4 | Architecture diagram | ☑ `docs/architecture.png` |
| M5 | Short README (setup, AI, evaluation, roles, reuse + licences, AI tools, real problem) | ☑ (update controls if the UI changes) |
| S1 | Clean code, tests for core logic, rising difficulty (days 1→5) | ☑ 39 tests |
| S2 | Game shows why the AI decided | AI explanation done; to display in the AI panel (Nadine) |
| S3 | Config separated from code (`config.py`), logging, design notes | ☑ config.py, logging (`game` logger), design notes in README |
| S4 | Automation tools (Claude Code, Django tests, GitHub Actions CI) | ☑ |
| S5 | Interfaces to other systems | optional |

## Technical spec (summary)

- 1 turn = 1 in-game hour, 12:00–23:00, 5 days (demo mode = 1 day, configurable). Random seed for reproducible games.
- Player sees only the actual demand of the previous hour.
- Blackout if powered demand + open cooling centres > capacity: 0 points that hour and −100. 3 blackouts = game over.
- Score: +population/100 per powered district. Hospital cut −50/hour.
- Fairness: consecutive hours cut 1st 0, 2nd −5, 3rd −10, 4th+ −20 + "<district> is protesting!".
- Cooling centres (Molyko school, Buea Town church): +5 MW, work only if district powered;
  13:00–17:00 +10 each working centre, −10 if none open.
- Game state stored in the Django session (no database).
- AI: forecast = mean of previous days at same hour + trend (day 1: last hours),
  safety margin = mean absolute error of past forecasts, cheapest cuts without blackout,
  respecting fairness, never the hospital. Returns plan + explanation text.
