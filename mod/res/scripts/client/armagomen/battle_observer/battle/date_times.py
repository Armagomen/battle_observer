from armagomen._constants import CLOCK, CLOCK_STYLES
from armagomen.battle_observer.meta.battle.date_times_meta import DateTimesMeta
from armagomen.utils.common import unicodeTime
from gui.battle_control.controllers.period_ctrl import IAbstractPeriodView


class DateTimes(DateTimesMeta, IAbstractPeriodView):

    def setTotalTime(self, totalTime):
        self.as_setDateTimeS(unicodeTime(self.settings[CLOCK.FORMAT]))
