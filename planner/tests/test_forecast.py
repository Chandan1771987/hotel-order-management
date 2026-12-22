import random
from datetime import date, timedelta
from unittest import TestCase

from planner.forecast import MIN_DAYS, Day, Forecast, quantile

MONDAY = date(2026, 3, 2)
WEEK = [4, 5, 6, 7, 12, 20, 16]


def days(count, sold, holidays=()):
    dates = [MONDAY + timedelta(days=offset) for offset in range(count)]
    return [Day(day, sold(day), 'Festival' if day in holidays else '') for day in dates]


def noisy(count, seed=1, **options):
    rng = random.Random(seed)
    return days(count, lambda day: {
        'dosa': max(0, round(rng.gauss(WEEK[day.weekday()], 2.5))), 'naan': max(0, round(rng.gauss(15, 4))),
    }, **options)


class ForecastTests(TestCase):
    def test_a_regular_week_is_learned_exactly(self):
        forecast = Forecast(days(42, lambda day: {'dosa': WEEK[day.weekday()]}))
        for offset in range(7):
            day = MONDAY + timedelta(days=42 + offset)
            plan = forecast.plan('dosa', day)
            self.assertAlmostEqual(plan.expected, WEEK[day.weekday()])
            self.assertEqual(plan.prepare, WEEK[day.weekday()])
        self.assertEqual(forecast.review.off_by(), 0)

    def test_past_predictions_never_use_later_sales(self):
        history = noisy(90)
        early, full = Forecast(history[:60]).past, Forecast(history).past
        self.assertEqual(early, full[:len(early)])
        changed = history[:60] + days(1, lambda day: {'dosa': 500, 'naan': 500})
        changed[60].date = history[60].date
        surprised = [row for row in Forecast(changed).past if row.date == history[60].date]
        normal = [row for row in full if row.date == history[60].date]
        self.assertEqual([row.expected for row in surprised], [row.expected for row in normal])

    def test_beats_copying_last_week_on_uneven_sales(self):
        for seed in range(10):
            review = Forecast(noisy(120, seed)).review
            self.assertLess(review.off_by(), review.off_by('last_week'), seed)

    def test_aiming_higher_runs_out_less_and_leaves_more(self):
        history = noisy(180)
        reviews = [Forecast(history, aim).review for aim in (0.5, 0.75, 0.9)]
        self.assertEqual(sorted((review.ran_out for review in reviews), reverse=True), [review.ran_out for review in reviews])
        self.assertEqual(sorted(review.left_over for review in reviews), [review.left_over for review in reviews])
        for review, expected in zip(reviews, (0.5, 0.25, 0.1), strict=True):
            self.assertAlmostEqual(review.ran_out, expected, delta=0.15)

    def test_closed_days_do_not_count_as_no_sales(self):
        history = days(56, lambda day: {} if day.weekday() == 0 else {'dosa': 10})
        forecast = Forecast(history)
        self.assertTrue(forecast.usually_closed(MONDAY))
        self.assertFalse(forecast.usually_closed(MONDAY + timedelta(days=1)))
        self.assertAlmostEqual(forecast.plan('dosa', MONDAY + timedelta(days=57)).expected, 10)
        self.assertFalse([row for row in forecast.past if row.date.weekday() == 0])

    def test_holidays_raise_the_plan_carefully(self):
        festivals = [MONDAY + timedelta(days=offset) for offset in (30, 45, 60, 75)]
        history = days(84, lambda day: {'dosa': 20 if day in festivals else 10}, festivals)
        forecast = Forecast(history)
        self.assertAlmostEqual(forecast.uplift, 2 ** (4 / 6))
        day = MONDAY + timedelta(days=84)
        self.assertAlmostEqual(forecast.plan('dosa', day).expected, 10)
        self.assertAlmostEqual(forecast.plan('dosa', day, 'Festival').expected, 10 * 2 ** (4 / 6))

    def test_closing_on_holidays_is_noticed(self):
        festivals = [MONDAY + timedelta(days=offset) for offset in (10, 24)]
        forecast = Forecast(days(40, lambda day: {} if day in festivals else {'dosa': 10}, festivals))
        self.assertTrue(forecast.usually_closed(MONDAY + timedelta(days=41), 'Festival'))
        self.assertFalse(forecast.usually_closed(MONDAY + timedelta(days=41)))

    def test_new_dishes_wait_for_enough_days(self):
        history = days(30, lambda day: {'dosa': 10, **({'soup': 3} if day >= MONDAY + timedelta(days=30 - MIN_DAYS + 1) else {})})
        forecast = Forecast(history)
        self.assertTrue(forecast.is_ready('dosa'))
        self.assertFalse(forecast.is_ready('soup') or forecast.is_ready('never sold'))

    def test_dishes_that_stop_selling(self):
        history = days(90, lambda day: {'dosa': 10, 'soup': 5 if day < MONDAY + timedelta(days=20) else 0})
        plan = Forecast(history).plan('soup', MONDAY + timedelta(days=90))
        self.assertLess(plan.expected, 0.5)
        self.assertGreaterEqual(plan.low, 0)

    def test_no_history(self):
        review = Forecast([]).review
        self.assertEqual((review.days, review.off_by(), review.ran_out, review.left_over), (0, None, None, None))

    def test_quantile(self):
        self.assertEqual([quantile([3, 1, 2], share) for share in (0, 0.5, 0.75, 1)], [1, 2, 2.5, 3])
