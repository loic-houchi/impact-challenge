"""AI advisor: forecasts next-hour demand and proposes a plan with an explanation.
Owner: Loic.

Two AI techniques, both explainable:
  1. PREDICTION (statistical time series): learn each district's demand level from
     the hours observed, follow the heatwave trend from day to day, and add a safety
     margin learnt from the AI's own past errors.
  2. PLANNING (exhaustive search): try every possible plan (which districts to cut,
     which cooling centres to open) and keep the one with the most points that
     stays under capacity. Only 32 x 4 = 128 plans, so trying them all is instant.

The AI only reads what a real operator knows: the history of actual demand
(state.history) and the public rules (base demand, daily profile, capacity, points).
It never reads the demand of the coming hour.
"""
import logging
from itertools import product

from . import config
from .simulation import CENTRES_BY_KEY, DISTRICTS_BY_KEY, fairness_penalty

log = logging.getLogger(__name__)  # "game.engine.predictor"

CUTTABLE = [d["key"] for d in config.DISTRICTS if not d["critical"]]  # never the hospital


# --- 1. Prediction --------------------------------------------------------------

def daily_profile(key, hour):
    """Shape of a district's demand during the day (public rule: hour factor, market closing)."""
    district = DISTRICTS_BY_KEY[key]
    factor = config.HOUR_FACTORS[hour]
    if "closes_at" in district and hour >= district["closes_at"]:
        factor *= district["closed_factor"]
    return factor


def daily_level(history, day, key):
    """Demand level of a district on one day, learnt from the hours already observed.

    Each observed demand is divided by the daily profile of its hour, so 12:00 and
    20:00 become comparable; the level is their mean (averaging removes the noise).
    Returns None if no hour of that day has been observed yet.
    """
    levels = [r["demand"][key] / daily_profile(key, r["hour"]) for r in history if r["day"] == day]
    return sum(levels) / len(levels) if levels else None


def forecast_district(history, day, hour, key):
    """Forecast the demand (MW) of one district at (day, hour), using only `history`.

    forecast = level of the day x daily profile of the hour, where the level is:
      - today's level, once at least one hour of today has been observed;
      - otherwise (12:00) yesterday's level x the heatwave trend
        (yesterday's level / the day before's level);
      - on the very first hour of the game: the base demand (no data yet).
    """
    level = daily_level(history, day, key)
    if level is None:
        yesterday = daily_level(history, day - 1, key)
        before = daily_level(history, day - 2, key)
        if yesterday is None:
            level = DISTRICTS_BY_KEY[key]["base_mw"]
        elif before is None:
            level = yesterday
        else:
            level = yesterday * yesterday / before  # the heatwave keeps growing
    return level * daily_profile(key, hour)


def forecast(history, day, hour):
    """Forecast of every district for (day, hour): {key: MW}."""
    return {key: forecast_district(history, day, hour, key) for key in DISTRICTS_BY_KEY}


def safety_margin(history, current_forecast_total):
    """Margin (MW) = factor x mean absolute error of the AI's past forecasts of the total.

    The past forecasts are recomputed from the history (each one using only the
    hours before it), so the AI needs no extra memory: it learns from its errors.
    """
    errors = []
    for i, past in enumerate(history):
        predicted = sum(forecast(history[:i], past["day"], past["hour"]).values())
        errors.append(abs(sum(past["demand"].values()) - predicted))
    if not errors:
        return config.AI_DEFAULT_MARGIN_SHARE * current_forecast_total
    return config.AI_MARGIN_FACTOR * sum(errors) / len(errors)


# --- 2. Planning ------------------------------------------------------------------

def plan_value(state, powered, centres):
    """Points the plan would earn this hour if there is no blackout (same rules as the engine)."""
    points = 0
    for key, on in powered.items():
        district = DISTRICTS_BY_KEY[key]
        if on:
            points += district["population"] // config.PEOPLE_PER_POINT
        else:
            points += fairness_penalty(state.hours_cut[key] + 1)
    if state.hour in config.HEAT_HOURS:
        points += config.CENTRE_BONUS * len(centres) if centres else config.NO_CENTRE_PENALTY
    return points


def advise(state):
    """Best plan for the coming hour + a human-readable explanation."""
    demand = forecast(state.history, state.day, state.hour)
    total = sum(demand.values())
    margin = safety_margin(state.history, total)
    limit = state.capacity() - margin  # the AI keeps this much room for its own error

    best = None
    for cut_choice in product([True, False], repeat=len(CUTTABLE)):          # 32 ways to cut
        powered = {"hospital": True, **dict(zip(CUTTABLE, cut_choice))}
        for centre_choice in product([False, True], repeat=len(CENTRES_BY_KEY)):  # 4 ways to open centres
            centres = [key for key, is_open in zip(CENTRES_BY_KEY, centre_choice)
                       if is_open and powered[CENTRES_BY_KEY[key]["district"]]]
            if len(centres) < sum(centre_choice):
                continue  # a centre in a cut district does nothing: skip the duplicate plan
            load = sum(demand[k] for k, on in powered.items() if on) + config.CENTRE_MW * len(centres)
            safe = load <= limit
            # Best = safe first, then most points, then lowest load (more room for surprises).
            rank = (safe, plan_value(state, powered, centres), -load)
            if best is None or rank > best["rank"]:
                best = {"rank": rank, "powered": powered, "centres": centres, "load": load, "safe": safe}

    cut_keys = [k for k, on in best["powered"].items() if not on]
    log.debug("forecast day %s %s:00 per district: %s", state.day, state.hour,
              {k: round(v, 1) for k, v in demand.items()})
    log.debug("plan: forecast %.1f ± %.1f MW, cut=%s, centres=%s, load %.1f, expected %+d pts",
              total, margin, cut_keys or "-", best["centres"] or "-", best["load"], best["rank"][1])
    return {
        "hour": state.hour,
        "forecast": round(total, 1),
        "margin": round(margin, 1),
        "capacity": state.capacity(),
        "planned_load": round(best["load"], 1),
        "expected_points": best["rank"][1],
        "powered": best["powered"],
        "centres": best["centres"],
        "cut_keys": cut_keys,
        "cuts": [DISTRICTS_BY_KEY[k]["name"] for k in cut_keys],
        "explanation": explain(state, demand, total, margin, best, cut_keys),
    }


def apply_plan(state, plan):
    """Set the districts and cooling centres as the plan says."""
    log.info("AI plan applied for %s:00: %s", plan["hour"], plan["explanation"])
    for key, on in plan["powered"].items():
        state.powered[key] = on
    for key in state.centres_open:
        state.centres_open[key] = key in plan["centres"]


# --- 3. Explanation (requirement S2: show WHY the AI decided) ------------------------

def explain(state, demand, total, margin, best, cut_keys):
    capacity = state.capacity()
    lines = [f"Forecast {state.hour}:00: {total:.0f} MW ± {margin:.1f}, capacity {capacity} MW."]

    if not cut_keys:
        lines.append("No cut needed: everything fits under capacity.")
    else:
        details = ", ".join(
            f"{DISTRICTS_BY_KEY[k]['name']} ({demand[k]:.0f} MW, "
            f"-{DISTRICTS_BY_KEY[k]['population'] // config.PEOPLE_PER_POINT} pts)"
            for k in cut_keys)
        lines.append(f"I cut {details}: the cheapest way to stay under {capacity - margin:.0f} MW.")

    restored = [DISTRICTS_BY_KEY[k]["name"] for k, n in state.hours_cut.items()
                if n >= 1 and best["powered"][k]]
    if restored:
        lines.append(f"I restore {', '.join(restored)} for fairness (the penalty grows each hour).")

    if state.hour in config.HEAT_HOURS:
        if best["centres"]:
            names = ", ".join(CENTRES_BY_KEY[k]["name"] for k in best["centres"])
            lines.append(f"Heat hour: I open {names} (+{config.CENTRE_BONUS} pts each).")
        else:
            lines.append("Heat hour, but no room for a cooling centre.")

    if not best["safe"]:
        lines.append("Warning: even the lightest plan may exceed capacity.")
    lines.append(f"Planned load: {best['load']:.0f} MW.")
    return " ".join(lines)
