from armagomen._logger import IALogger
from armagomen.battle_observer.hangar_gf.date_times import DateTimesView
from armagomen.battle_observer.hangar_gf.efficiency import HangarEfficiencyView
from armagomen.battle_observer.hangar_gf.haeder import HeaderView
from armagomen.utils.common import safe_import
from armagomen.utils.override import toggleOverride
from helpers import dependency


class HangarGamefaceInject(object):
    logger = dependency.descriptor(IALogger)
    headers_packages = {
        "holiday_ops.gui.impl.lobby.page.lobby_header": "LobbyHeader",
        "gui.impl.lobby.page.lobby_header": "LobbyHeader",
    }

    base_headers = safe_import(headers_packages.iteritems())

    def __init__(self):
        self.toggleHeaders(True)

    def fini(self):
        self.toggleHeaders(False)

    def toggleHeaders(self, enable):
        for header in self.base_headers:
            toggleOverride(header, '_initChildren', self.hooked_initChildren, enable)

    def _registerChild(self, child, baseView):
        try:
            baseView._registerChild(child.viewLayoutID(), child())
        except Exception as error:
            self.logger.logError(error)

    def hooked_initChildren(self, baseMethod, baseView):
        baseMethod(baseView)
        self._registerChild(DateTimesView, baseView)
        self._registerChild(HeaderView, baseView)
        module_name = getattr(baseView, '__module__', '')
        if module_name not in self.headers_packages:
            return
        self._registerChild(HangarEfficiencyView, baseView)
