import math
from collections import deque
from dataclasses import dataclass

from .methods import METHODS, SameDayLastWeek

MIN_DAYS = 14
REVIEW_DAYS = 28
FORGET = 0.95
UPLIFT_PRIOR = 2


@dataclass
class Day:
    date: object
    sold: dict
    holiday: str = ''

    @property
    def is_open(self):
        return any(self.sold.values())


def quantile(values, share):
    ordered = sorted(values)
    position = share * (len(ordered) - 1)
    low = math.floor(position)
    high = math.ceil(position)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


class Dish:
    """Runs every method side by side and trusts the one with the smallest recent errors."""

    def __init__(self):
        self.methods = [method() for method in METHODS]
        self.errors = [None] * len(METHODS)
        self.misses = deque(maxlen=REVIEW_DAYS * 2)
        self.days = 0

    def best(self, weekday):
        """The predicted sales and the method behind them, or None when it is too early to tell."""
        ready = [
            (self.errors[index] if self.errors[index] is not None else math.inf, index, method.predict(weekday))
            for index, method in enumerate(self.methods) if method.predict(weekday) is not None
        ]
        if not ready:
            return None
        _error, index, value = min(ready)
        return value, self.methods[index]

    def learn(self, weekday, sold):
        for index, method in enumerate(self.methods):
            guess = method.predict(weekday)
            if guess is not None:
                old = self.errors[index]
                self.errors[index] = abs(guess - sold) if old is None else FORGET * old + (1 - FORGET) * abs(guess - sold)
            method.learn(weekday, sold)

    def prepare(self, expected, aim):
        return max(0, math.ceil(expected + quantile(self.misses, aim) - 1e-9)) if self.misses else math.ceil(expected)


@dataclass
class Past:
    date: object
    dish: object
    sold: int
    expected: float
    last_week: float | None
    prepared: int


@dataclass
class Plan:
    dish: object
    expected: float
    low: int
    high: int
    prepare: int
    method: str
    usual_miss: float


class Forecast:
    """Replays past days in order. Each day is predicted before its sales are seen, so the score is a fair one."""

    def __init__(self, days, aim=0.75):
        self.aim = aim
        self.dishes = {}
        self.past = []
        self.open_days = {weekday: deque(maxlen=3) for weekday in range(7)}
        self.holidays_open = []
        self.uplift_logs = []
        self.last_week = SameDayLastWeekByDish()
        for day in days:
            self._replay(day)

    @property
    def uplift(self):
        """How much busier public holidays are. Starts at no change and needs evidence to move away from it."""
        return math.exp(sum(self.uplift_logs) / (len(self.uplift_logs) + UPLIFT_PRIOR))

    def is_ready(self, dish):
        return dish in self.dishes and self.dishes[dish].days >= MIN_DAYS

    def usually_closed(self, date, holiday=''):
        if holiday and len(self.holidays_open) >= 2 and not any(self.holidays_open[-3:]):
            return True
        recent = self.open_days[date.weekday()]
        return len(recent) == 3 and not any(recent)

    def plan(self, dish, date, holiday=''):
        state = self.dishes[dish]
        expected, method = state.best(date.weekday())
        if holiday:
            expected *= self.uplift
        return Plan(
            dish=dish,
            expected=expected,
            low=max(0, math.floor(expected + quantile(state.misses, 0.1))),
            high=max(0, math.ceil(expected + quantile(state.misses, 0.9))),
            prepare=state.prepare(expected, self.aim),
            method=method.label,
            usual_miss=sum(map(abs, state.misses)) / len(state.misses),
        )

    @property
    def review(self):
        return Review(self.past)

    def _replay(self, day):
        weekday = day.date.weekday()
        if day.holiday:
            self.holidays_open.append(day.is_open)
        else:
            self.open_days[weekday].append(day.is_open)
        if not day.is_open:
            return

        uplift = self.uplift if day.holiday else 1
        plain_total = sold_total = 0
        for name in day.sold.keys() - self.dishes.keys():
            if day.sold[name]:
                self.dishes[name] = Dish()

        for name, dish in self.dishes.items():
            sold = day.sold.get(name, 0)
            guess = dish.best(weekday)
            if guess:
                expected = guess[0] * uplift
                plain_total += guess[0]
                sold_total += sold
                if dish.days >= MIN_DAYS:
                    self.past.append(Past(
                        day.date, name, sold, expected, self.last_week.predict(name, weekday), dish.prepare(expected, self.aim),
                    ))
                dish.misses.append(sold - expected)
            if not day.holiday:
                dish.learn(weekday, sold)
            dish.days += 1
            self.last_week.learn(name, weekday, sold)

        if day.holiday and plain_total > 0 and sold_total > 0:
            self.uplift_logs.append(math.log(min(max(sold_total / plain_total, 0.2), 5)))


class SameDayLastWeekByDish:
    """What a cook without a plan would do: make what sold on this weekday last time."""

    def __init__(self):
        self.dishes = {}

    def predict(self, dish, weekday):
        return self.dishes[dish].predict(weekday) if dish in self.dishes else None

    def learn(self, dish, weekday, sold):
        self.dishes.setdefault(dish, SameDayLastWeek()).learn(weekday, sold)


class Review:
    """How the plan would have done over the last few weeks."""

    def __init__(self, past):
        dates = sorted({row.date for row in past})[-REVIEW_DAYS:]
        self.days = len(dates)
        recent = set(dates)
        self.rows = [row for row in past if row.date in recent]

    def by_day(self):
        totals = {}
        for row in self.rows:
            total = totals.setdefault(row.date, [0, 0])
            total[0] += row.expected
            total[1] += row.sold
        return [(date, *totals[date]) for date in sorted(totals)]

    def off_by(self, field='expected'):
        """Total error as a share of what was sold, on the rows where both guesses exist."""
        rows = [row for row in self.rows if row.last_week is not None]
        sold = sum(row.sold for row in rows)
        return sum(abs(getattr(row, field) - row.sold) for row in rows) / sold if sold else None

    @property
    def ran_out(self):
        return sum(row.sold > row.prepared for row in self.rows) / len(self.rows) if self.rows else None

    @property
    def left_over(self):
        return sum(max(0, row.prepared - row.sold) for row in self.rows) / self.days if self.days else None
