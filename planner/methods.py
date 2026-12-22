"""Ways of predicting a dish's sales. Each one learns a day at a time and only ever looks back."""

from django.utils.translation import gettext_lazy as _


def blend(old, new, weight):
    return new if old is None else old + weight * (new - old)


class SameDayLastWeek:
    label = _('Same day last week')

    def __init__(self):
        self.last = [None] * 7

    def predict(self, weekday):
        return self.last[weekday]

    def learn(self, weekday, sold):
        self.last[weekday] = sold


class WeekdayAverage:
    label = _('Average for the weekday')

    def __init__(self):
        self.average = [None] * 7

    def predict(self, weekday):
        return self.average[weekday]

    def learn(self, weekday, sold):
        self.average[weekday] = blend(self.average[weekday], sold, 0.3)


class RecentAverage:
    label = _('Recent average')

    def __init__(self):
        self.average = None

    def predict(self, weekday):
        return self.average

    def learn(self, weekday, sold):
        self.average = blend(self.average, sold, 0.15)


class LevelAndWeekday:
    """Tracks how busy the dish is overall, and how each weekday differs from that."""

    label = _('Trend and weekday')

    def __init__(self):
        self.level = None
        self.shape = [1.0] * 7

    def predict(self, weekday):
        return None if self.level is None else self.level * self.shape[weekday]

    def learn(self, weekday, sold):
        if self.level is None:
            self.level = sold
            return
        if self.level > 0:
            self.shape[weekday] = blend(self.shape[weekday], min(sold / self.level, 5), 0.25)
        self.level = blend(self.level, sold / max(self.shape[weekday], 0.2), 0.15)


METHODS = [WeekdayAverage, LevelAndWeekday, RecentAverage, SameDayLastWeek]
