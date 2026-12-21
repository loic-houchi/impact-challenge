"""All game numbers and data (rules in docs/game_rules.pdf). Owner: Loic.

No logic here: change a number in this file to rebalance the game,
the rest of the code reads everything from here.
"""

# --- Randomness and length -------------------------------------------------

# Default seed: the same seed always gives the same demand, so games are reproducible.
DEFAULT_SEED = 42

NUM_DAYS = 5    # full game
DEMO_DAYS = 1   # short game for the live demo

# A day is played from 12:00 to 23:00, one turn per hour. Night is automatic.
FIRST_HOUR = 12
LAST_HOUR = 23

# --- Districts --------------------------------------------------------------
# key: short id used in the code and the URLs
# population: gives population / 100 points per hour when the district is powered
# base_mw: base demand in megawatts
# critical: True for the hospital (never to be cut)
# closes_at / closed_factor: after this hour, demand is multiplied by closed_factor

DISTRICTS = [
    {"key": "hospital", "name": "Regional Hospital", "population": 0, "base_mw": 10, "critical": True},
    {"key": "molyko", "name": "Molyko (University)", "population": 3000, "base_mw": 30, "critical": False},
    {"key": "mile17", "name": "Mile 17", "population": 2000, "base_mw": 20, "critical": False},
    {"key": "soppo", "name": "Great Soppo", "population": 1500, "base_mw": 15, "critical": False},
    {"key": "muea", "name": "Muea (market)", "population": 1000, "base_mw": 10, "critical": False,
     "closes_at": 19, "closed_factor": 0.3},
    {"key": "town", "name": "Buea Town", "population": 1000, "base_mw": 10, "critical": False},
]

# --- Demand -------------------------------------------------------------------
# Demand = base_mw x hour factor x heatwave factor of the day x random noise

HOUR_FACTORS = {
    12: 0.80, 13: 0.85, 14: 0.95, 15: 1.00, 16: 0.95, 17: 0.90,
    18: 1.00, 19: 1.10, 20: 1.15, 21: 1.10, 22: 0.90, 23: 0.75,
}

# Index 0 = day 1. The heatwave gets worse while the grid capacity drops.
HEATWAVE_FACTORS = [1.00, 1.05, 1.10, 1.15, 1.20]
CAPACITY_MW = [90, 87, 84, 81, 78]

NOISE = 0.10  # random noise of +-10 %

# --- Score --------------------------------------------------------------------

PEOPLE_PER_POINT = 100        # +1 point per 100 people powered, per hour
HOSPITAL_CUT_PENALTY = -50    # per hour the hospital is cut
BLACKOUT_PENALTY = -100       # and 0 other points for that hour
MAX_BLACKOUTS = 3             # 3 blackouts = game over

# Fairness: penalty by number of consecutive hours a district has been cut.
# 1st hour 0, 2nd -5, 3rd -10, 4th and more -20 (+ protest message).
FAIRNESS_PENALTIES = [0, -5, -10, -20]
PROTEST_FROM_HOUR = 4

# Stars at the end of a won game: share of the maximum possible score.
# 1 star = won, 2 stars >= 60 %, 3 stars >= 80 %.
STAR_THRESHOLDS = [0.60, 0.80]

# --- Cooling centres ------------------------------------------------------------

COOLING_CENTRES = [
    {"key": "school", "name": "Molyko school", "district": "molyko"},
    {"key": "church", "name": "Buea Town church", "district": "town"},
]
CENTRE_MW = 5                  # load of an open centre (only if its district is powered)
HEAT_HOURS = range(13, 18)     # 13:00 to 17:00 included
CENTRE_BONUS = 10              # per working centre, per heat hour
NO_CENTRE_PENALTY = -10        # heat hour with no working centre

# --- AI advisor ---------------------------------------------------------------

# Safety margin = AI_MARGIN_FACTOR x mean absolute error of the AI's past forecasts.
AI_MARGIN_FACTOR = 2.0  # tuned with `manage.py evaluate`: 1.5 -> 22 blackouts, 2.0 -> 6, 2.5 -> 3 (lower score)
# Margin before the AI has any past forecast: share of the forecast total.
AI_DEFAULT_MARGIN_SHARE = 0.05
