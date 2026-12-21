"""Game simulation: GameState, toggle district/centre, next_hour(). Owner: Loic.

Pure Python (no Django). The whole state fits in a dict, so Django can keep it
in the session and the evaluation can play games without a browser.
"""
import logging
import random
from dataclasses import asdict, dataclass, field

from . import config

DISTRICTS_BY_KEY = {d["key"]: d for d in config.DISTRICTS}
CENTRES_BY_KEY = {c["key"]: c for c in config.COOLING_CENTRES}

log = logging.getLogger(__name__)  # "game.engine.simulation"

# Best possible points in one hour: every district powered (85 with the default data).
MAX_POINTS_PER_HOUR = sum(d["population"] // config.PEOPLE_PER_POINT for d in config.DISTRICTS)


def district_demand(seed, day, hour, key):
    """Actual demand (MW) of one district at a given day and hour.

    The noise comes from a random generator seeded with (seed, day, hour, district):
    the demand never depends on the player's choices, so the AI and the baseline
    face exactly the same demand when they play with the same seed.
    """
    district = DISTRICTS_BY_KEY[key]
    demand = district["base_mw"] * config.HOUR_FACTORS[hour] * config.HEATWAVE_FACTORS[day - 1]
    if "closes_at" in district and hour >= district["closes_at"]:
        demand *= district["closed_factor"]  # Muea market closed
    noise = random.Random(f"{seed}-{day}-{hour}-{key}").uniform(-config.NOISE, config.NOISE)
    return round(demand * (1 + noise), 1)


def fairness_penalty(hours_cut):
    """Penalty for a district cut for `hours_cut` consecutive hours (1 = first hour)."""
    if hours_cut <= 0:
        return 0
    index = min(hours_cut, len(config.FAIRNESS_PENALTIES)) - 1
    return config.FAIRNESS_PENALTIES[index]


@dataclass
class GameState:
    """Everything about one game. Only simple types, so it converts to a dict."""

    seed: int
    num_days: int
    day: int = 1
    hour: int = config.FIRST_HOUR
    score: int = 0
    blackouts: int = 0
    finished: bool = False
    won: bool = False
    powered: dict = field(default_factory=dict)       # district key -> True/False
    centres_open: dict = field(default_factory=dict)  # centre key -> True/False
    hours_cut: dict = field(default_factory=dict)     # district key -> consecutive hours cut
    last_demand: dict = None                          # actual demand of the previous hour (what the player sees)
    history: list = field(default_factory=list)       # one entry per played hour (used by the AI)

    @classmethod
    def new(cls, seed=config.DEFAULT_SEED, num_days=config.NUM_DAYS):
        """Start a game: every district powered, every cooling centre closed."""
        return cls(
            seed=seed,
            num_days=num_days,
            powered={d["key"]: True for d in config.DISTRICTS},
            centres_open={c["key"]: False for c in config.COOLING_CENTRES},
            hours_cut={d["key"]: 0 for d in config.DISTRICTS},
        )

    # --- Session storage ---------------------------------------------------

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        return cls(**data)

    # --- Player actions ----------------------------------------------------

    def toggle_district(self, key):
        """Cut a powered district, or power a cut one."""
        self.powered[key] = not self.powered[key]

    def toggle_centre(self, key):
        """Open a closed cooling centre, or close an open one."""
        self.centres_open[key] = not self.centres_open[key]

    # --- Information -------------------------------------------------------

    def current_day(self):
        """Day to display: after the last night of a won game, stay on the last day."""
        return min(self.day, self.num_days)

    def capacity(self):
        """Grid capacity (MW) of the current day."""
        return config.CAPACITY_MW[self.current_day() - 1]

    def working_centres(self):
        """Open centres whose district is powered (only those use power and help)."""
        return [key for key, is_open in self.centres_open.items()
                if is_open and self.powered[CENTRES_BY_KEY[key]["district"]]]

    def max_score(self):
        """Best possible score without cooling bonuses (used for the stars)."""
        hours_per_day = config.LAST_HOUR - config.FIRST_HOUR + 1
        return MAX_POINTS_PER_HOUR * hours_per_day * self.num_days

    def stars(self):
        """0 stars if lost, otherwise 1 to 3 depending on the score."""
        if not self.won:
            return 0
        share = self.score / self.max_score()
        return 1 + sum(share >= threshold for threshold in config.STAR_THRESHOLDS)

    # --- One turn ----------------------------------------------------------

    def next_hour(self):
        """Play the current hour with the player's choices, then move to the next hour.

        Returns a dict describing what happened (for the page and the AI).
        """
        if self.finished:
            raise ValueError("The game is over.")

        # 1. The real demand is revealed only now.
        demand = {key: district_demand(self.seed, self.day, self.hour, key) for key in self.powered}
        centres = self.working_centres()
        load = sum(demand[key] for key, on in self.powered.items() if on) + config.CENTRE_MW * len(centres)
        load = round(load, 1)
        capacity = self.capacity()
        blackout = load > capacity

        # 2. Points of the hour.
        points = 0
        messages = []
        if blackout:
            self.blackouts += 1
            points = config.BLACKOUT_PENALTY  # the whole city is off: no other points
            messages.append(f"BLACKOUT! Demand {load} MW > capacity {capacity} MW.")
        else:
            points += self._district_points(messages)
            points += self._cooling_points(centres, messages)
        self.score += points

        # 3. Remember the hour (the player and the AI only see the past).
        result = {
            "day": self.day, "hour": self.hour, "demand": demand, "load": load,
            "capacity": capacity, "blackout": blackout, "points": points, "messages": messages,
            "powered": dict(self.powered), "centres": centres,
        }
        self.history.append(result)
        self.last_demand = demand
        cut = [key for key, on in self.powered.items() if not on]
        log.info("seed %s day %s %s:00 load %.1f/%s MW cut=%s centres=%s points %+d score %d%s",
                 self.seed, self.day, self.hour, load, capacity, cut or "-", centres or "-",
                 points, self.score, " BLACKOUT" if blackout else "")
        for message in messages:
            log.info("  %s", message)

        # 4. Move the clock and check the end of the game.
        self._advance_clock()
        if self.blackouts >= config.MAX_BLACKOUTS:
            self.finished, self.won = True, False
            messages.append("Game over: 3 blackouts.")
            log.warning("seed %s game over: %d blackouts, score %d", self.seed, self.blackouts, self.score)
        elif self.day > self.num_days:
            self.finished, self.won = True, True
            messages.append("You kept Buea running through the heatwave!")
            log.info("seed %s game won: score %d, %d star(s)", self.seed, self.score, self.stars())
        return result

    def _district_points(self, messages):
        """Points for powered districts, penalties for cut ones (updates hours_cut)."""
        points = 0
        for key, on in self.powered.items():
            district = DISTRICTS_BY_KEY[key]
            if on:
                self.hours_cut[key] = 0
                points += district["population"] // config.PEOPLE_PER_POINT
                continue
            self.hours_cut[key] += 1
            if district["critical"]:
                points += config.HOSPITAL_CUT_PENALTY
                messages.append(f"{district['name']} is cut: patients in danger!")
            else:
                points += fairness_penalty(self.hours_cut[key])
                if self.hours_cut[key] >= config.PROTEST_FROM_HOUR:
                    messages.append(f"{district['name']} is protesting!")
        return points

    def _cooling_points(self, centres, messages):
        """Bonus or penalty for cooling centres during heat hours."""
        if self.hour not in config.HEAT_HOURS:
            return 0
        if not centres:
            messages.append("Elderly people are suffering from the heat.")
            return config.NO_CENTRE_PENALTY
        return config.CENTRE_BONUS * len(centres)

    def _advance_clock(self):
        """Next hour; after 23:00 the night powers every district again."""
        self.hour += 1
        if self.hour > config.LAST_HOUR:
            self.day += 1
            self.hour = config.FIRST_HOUR
            self.powered = {key: True for key in self.powered}
            self.hours_cut = {key: 0 for key in self.hours_cut}
