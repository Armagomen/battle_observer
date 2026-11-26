from __future__ import absolute_import

from armagomen._logger import IALogger
from armagomen.battle_observer.hangar_gf.date_times import DateTimesView
from armagomen.battle_observer.hangar_gf.efficiency import HangarEfficiencyView
from armagomen.battle_observer.hangar_gf.haeder import HeaderView
from armagomen.utils.common import safe_import, toggleOverride
from helpers import dependency
from skeletons.gui.game_control import IHangarGuiController


class HangarGamefaceInject(object):
    logger = dependency.descriptor(IALogger)
    _hangarGuiCtrl = dependency.descriptor(IHangarGuiController)

    base_headers = safe_import((
        ("holiday_ops.gui.impl.lobby.page.lobby_header", "LobbyHeader"),
        ("gui.impl.lobby.page.lobby_header", "LobbyHeader")
    ))

    headers = safe_import((
        ("comp7.gui.impl.lobby.page.lobby_header", "Comp7LobbyHeader"),
        ("comp7_light.gui.impl.lobby.page.lobby_header", "Comp7LightLobbyHeader"),
        ("last_stand.gui.impl.lobby.page.ls_lobby_header", "LSLobbyHeader")
    ))

    def _getViewType(self):
        controlsHelper = self._hangarGuiCtrl.currentGuiProvider.getLobbyHeaderHelper()
        return controlsHelper.getHeaderType() if controlsHelper is not None else None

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
        if self.headers and isinstance(baseView, self.headers):
            return
        self._registerChild(HangarEfficiencyView, baseView)
