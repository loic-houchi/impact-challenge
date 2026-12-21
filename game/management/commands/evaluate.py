"""`python manage.py evaluate`: compare the AI with the baselines on the same games (M3).
Owner: Loic.
"""
import logging
import time

from django.core.management.base import BaseCommand

from game.engine import config
from game.engine.evaluation import evaluate


class Command(BaseCommand):
    help = "Compare the AI advisor with the rotation and greedy baselines over the same games."

    def add_arguments(self, parser):
        parser.add_argument("--games", type=int, default=20)
        parser.add_argument("--days", type=int, default=config.NUM_DAYS)

    def handle(self, *args, **options):
        # 3 strategies x 20 games x 60 hours: hide the per-hour logs, keep the table.
        logging.getLogger("game.engine").setLevel(logging.ERROR)
        games, days = options["games"], options["days"]
        start = time.time()
        results = evaluate(games, days)
        hours = days * (config.LAST_HOUR - config.FIRST_HOUR + 1)

        self.stdout.write(f"\n{games} games of {days} day(s), seeds 1-{games}, same demand for every strategy\n")
        self.stdout.write(f"{'Strategy':<20}{'Blackouts':>10}{'Mean score':>12}{'Games won':>11}"
                          f"{'Hours survived':>16}{'Hospital cut':>14}")
        for name, r in results.items():
            self.stdout.write(f"{name:<20}{r['blackouts']:>10}{r['mean_score']:>12.0f}"
                              f"{r['won']:>8}/{games:<2}{r['mean_hours']:>12.1f}/{hours:<3}{r['hospital_cuts']:>12}")
        self.stdout.write(f"\nDone in {time.time() - start:.1f} s.")
