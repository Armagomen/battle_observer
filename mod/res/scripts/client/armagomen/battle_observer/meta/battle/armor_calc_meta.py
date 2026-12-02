from armagomen.battle_observer.meta.battle.base_mod_meta import BaseModMeta
from armagomen._constants import GLOBAL

class ArmorCalcMeta(BaseModMeta):

    def __init__(self):
        super(ArmorCalcMeta, self).__init__()

    def as_armorCalcS(self, text):
        if self._isDAAPIInited():
            self.flashObject.as_armorCalc(text)

    def as_clearMessage(self):
        self.as_armorCalcS(GLOBAL.EMPTY_LINE)

    def as_updateColor(self, color):
        if self._isDAAPIInited():
            self.flashObject.as_updateColor(color)
