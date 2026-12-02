from __future__ import absolute_import


def register_services():
    from helpers.dependency import _g_manager, DependencyManager

    from armagomen.battle_observer.shared.battle.keys_listener import KeysListener, IBOKeysListener
    from armagomen.battle_observer.shared.battle.shot_result_helper import ShotResultHelper, IShotResultHelper
    from armagomen.battle_observer.shared.battle.players_damage import PlayersDamageController, IBOPlayersDamageController
    from armagomen.battle_observer.shared.battle.view_settings import ViewSettingsAS, IViewSettings
    from armagomen.battle_observer.shared.current_vehicle_data import CurrentVehicleCachedData, IBOCurrentVehicleCachedData
    from armagomen.battle_observer.shared.online import Online, IBOOnline
    from armagomen.battle_observer.shared.battle.statistics_loader import StatisticsDataLoader, IStatisticsDataLoader

    services = ((IBOOnline, Online),
                (IBOPlayersDamageController, PlayersDamageController),
                (IBOCurrentVehicleCachedData, CurrentVehicleCachedData),
                (IBOKeysListener, KeysListener),
                (IShotResultHelper, ShotResultHelper),
                (IViewSettings, ViewSettingsAS),
                (IStatisticsDataLoader, StatisticsDataLoader))

    manager = _g_manager  # type: DependencyManager

    for interface, service in services:
        manager.addInstance(interface, service(), finalizer='fini')
