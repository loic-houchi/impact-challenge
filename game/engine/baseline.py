"""Baselines: simple strategies without prediction, to compare with the AI (requirement M3).
Owner: Loic.

Each strategy is a function `play(state)` that sets the districts and cooling
centres for the coming hour, exactly like the AI's apply_plan(state, advise(state)).
"""
from . import config

# Order in which districts are cut in turn (the hospital is never cut).
ROTATION_ORDER = [d["key"] for d in config.DISTRICTS if not d["critical"]]


def turn_number(state):
    """Hours played so far: the rotation moves one step each hour."""
    return len(state.history)


def open_one_centre_in_heat(state):
    """Both baselines open Molyko school during heat hours (a fixed rule)."""
    for key in state.centres_open:
        state.centres_open[key] = state.hour in config.HEAT_HOURS and key == "school"


def rotation(state):
    """Today's délestage: cut a different district each hour, in a fixed order.

    Input: nothing (no demand data). This is how the cuts work in Buea today.
    """
    cut = ROTATION_ORDER[turn_number(state) % len(ROTATION_ORDER)]
    for key in state.powered:
        state.powered[key] = key != cut
    open_one_centre_in_heat(state)


def greedy_last_hour(state):
    """Greedy: assume the coming hour will be like the last one, and cut districts
    in rotation order until that demand fits under capacity. No forecast, no margin.
    """
    for key in state.powered:
        state.powered[key] = True
    open_one_centre_in_heat(state)
    if not state.last_demand:
        return  # first hour of the game: no data
    load = sum(state.last_demand.values()) + config.CENTRE_MW * len(state.working_centres())
    start = turn_number(state)
    for i in range(len(ROTATION_ORDER)):
        if load <= state.capacity():
            break
        key = ROTATION_ORDER[(start + i) % len(ROTATION_ORDER)]
        state.powered[key] = False
        load -= state.last_demand[key]


STRATEGIES = {"Rotation (today)": rotation, "Greedy (last hour)": greedy_last_hour}
