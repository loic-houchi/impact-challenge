"""Play Buea Power Manager in the terminal (to test the engine without Django).

Run from the project root:  python -m game.engine.play_terminal [--demo] [--seed 42]
"""
import argparse

from . import config
from .simulation import CENTRES_BY_KEY, DISTRICTS_BY_KEY, GameState


def show(state):
    """Print the situation before the player decides."""
    print(f"\n=== Day {state.day}/{state.num_days} · {state.hour}:00 · "
          f"capacity {state.capacity()} MW · score {state.score} · blackouts {state.blackouts} ===")
    for number, key in enumerate(state.powered, start=1):
        seen = state.last_demand[key] if state.last_demand else "?"
        status = "ON " if state.powered[key] else "CUT"
        print(f"  {number}. [{status}] {DISTRICTS_BY_KEY[key]['name']:<20} last hour: {seen} MW")
    for letter, key in zip("ab", state.centres_open):
        status = "OPEN  " if state.centres_open[key] else "closed"
        print(f"  {letter}. [{status}] {CENTRES_BY_KEY[key]['name']} (+{config.CENTRE_MW} MW)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="play 1 day instead of 5")
    parser.add_argument("--seed", type=int, default=config.DEFAULT_SEED)
    args = parser.parse_args()

    state = GameState.new(seed=args.seed, num_days=config.DEMO_DAYS if args.demo else config.NUM_DAYS)
    district_keys = list(state.powered)
    centre_keys = list(state.centres_open)

    while not state.finished:
        show(state)
        choice = input("Number = cut/restore district, a/b = open/close centre, Enter = next hour, q = quit: ").strip()
        if choice == "q":
            return
        if choice.isdigit() and 1 <= int(choice) <= len(district_keys):
            state.toggle_district(district_keys[int(choice) - 1])
        elif choice in ("a", "b"):
            state.toggle_centre(centre_keys["ab".index(choice)])
        elif choice == "":
            result = state.next_hour()
            print(f"--> {result['hour']}:00 demand {result['load']} MW / {result['capacity']} MW, "
                  f"points {result['points']:+d}")
            for message in result["messages"]:
                print("    " + message)

    print(f"\nFinal score: {state.score} · stars: {'*' * state.stars() or 'none'}")


if __name__ == "__main__":
    main()
