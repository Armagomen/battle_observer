import gc
from armagomen._constants import BATTLE_ALIASES
from armagomen._logger import IALogger
from armagomen.battle_observer.shared.interface import IViewSettings
from armagomen.utils.common import addCallback, safe_import_module
from frameworks.wulf import WindowLayer
from gui.app_loader.settings import APP_NAME_SPACE
from gui.Scaleform.framework import ComponentSettings, ScopeTemplates
from gui.Scaleform.framework.package_layout import PackageBusinessHandler
from gui.shared import EVENT_BUS_SCOPE
from helpers import dependency

__all__ = ()

ALIAS_TO_VIEW = (
    (BATTLE_ALIASES.STATISTICS, safe_import_module("armagomen.battle_observer.battle.statistics", "Statistics")),
    (BATTLE_ALIASES.PANELS, safe_import_module("armagomen.battle_observer.battle.players_panels", "PlayersPanels")),
    (BATTLE_ALIASES.ARMOR_CALC, safe_import_module("armagomen.battle_observer.battle.armor_calculator", "ArmorCalculator")),
    (BATTLE_ALIASES.TIMER, safe_import_module("armagomen.battle_observer.battle.battle_timer", "BattleTimer")),
    (BATTLE_ALIASES.DAMAGE_LOG, safe_import_module("armagomen.battle_observer.battle.damage_log", "DamageLog")),
    (BATTLE_ALIASES.DAMAGE_LOG_EXT, safe_import_module("armagomen.battle_observer.battle.extended_damage_logs", "ExtendedDamageLogs")),
    (BATTLE_ALIASES.DATE_TIME, safe_import_module("armagomen.battle_observer.battle.date_times", "DateTimes")),
    (BATTLE_ALIASES.DEBUG, safe_import_module("armagomen.battle_observer.battle.debug_panel", "_DebugPanel")),
    (BATTLE_ALIASES.DISPERSION_TIMER, safe_import_module("armagomen.battle_observer.battle.dispersion_timer", "DispersionTimer")),
    (BATTLE_ALIASES.DISTANCE, safe_import_module("armagomen.battle_observer.battle.distance_to_enemy", "Distance")),
    (BATTLE_ALIASES.FLIGHT_TIME, safe_import_module("armagomen.battle_observer.battle.flight_time", "FlightTime")),
    (BATTLE_ALIASES.MAIN_GUN, safe_import_module("armagomen.battle_observer.battle.main_gun", "MainGun")),
    (BATTLE_ALIASES.OWN_HEALTH, safe_import_module("armagomen.battle_observer.battle.own_health", "OwnHealth")),
    (BATTLE_ALIASES.SIXTH_SENSE, safe_import_module("armagomen.battle_observer.battle.sixth_sense", "SixthSense")),
    (BATTLE_ALIASES.TEAM_BASES, safe_import_module("armagomen.battle_observer.battle.team_bases", "TeamBases")),
    (BATTLE_ALIASES.HP_BARS, safe_import_module("armagomen.battle_observer.battle.teams_hp", "TeamsHP")),
    (BATTLE_ALIASES.MAP, safe_import_module("armagomen.battle_observer.battle.minimap", "MinimapZoomPlugin")),
    (BATTLE_ALIASES.COLORED_ICONS, safe_import_module("armagomen.battle_observer.battle.colored_icons", "ColoredIcons")),
)


def getViewSettings():
    viewSettings = dependency.instance(IViewSettings)
    components = viewSettings.getActiveComponents()
    return tuple(
        ComponentSettings(alias, view, ScopeTemplates.DEFAULT_SCOPE)
            for alias, view in ALIAS_TO_VIEW
            if view is not None and alias in components
    )


def getBusinessHandlers():
    return ViewHandlerBattle(),


def getContextMenuHandlers():
    return ()


class ViewHandlerBattle(PackageBusinessHandler):
    viewSettings = dependency.descriptor(IViewSettings)
    logger = dependency.descriptor(IALogger)

    def __init__(self):
        listeners = tuple((alias, self.eventListener) for alias in self.viewSettings.battlePages)
        super(ViewHandlerBattle, self).__init__(listeners, appNS=APP_NAME_SPACE.SF_BATTLE, scope=EVENT_BUS_SCOPE.BATTLE)
        self.__counter = 0

    def fini(self):
        self.viewSettings.clear()
        self.__counter = 0
        super(ViewHandlerBattle, self).fini()
        gc.collect()

    def eventListener(self, event):
        components = self.viewSettings.getActiveComponents()
        if components:
            self.viewSettings.registerViewComponents()
            self.__findView(event.alias)
            self.logger.logInfo("ViewHandlerBattle: Register components for view: {}: {}", event.alias, components)

    def onViewFounded(self, view):
        self.__counter = 0
        components = self.viewSettings.getActiveComponents()
        if components:
            view._blToggling.update(components)
            view.flashObject.as_BattleObserverCreate(components)

    def __try_load(self):
        self.__counter += 1
        return self.__counter < 80

    def __findView(self, alias):
        if not self.__try_load():
            return
        view = self.findViewByAlias(WindowLayer.VIEW, alias)
        if view and view._isDAAPIInited() and hasattr(view.flashObject, self.viewSettings.AS_ATTRIBUTE_NAME):
            self.onViewFounded(view)
        else:
            self.logger.logDebug("_getView: {} not found in {} or view is None", self.viewSettings.AS_ATTRIBUTE_NAME, str(view))
            addCallback(0.1, self.__findView, alias)
