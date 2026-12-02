from __future__ import absolute_import, division

from aih_constants import SHOT_RESULT
from armagomen._constants import ARMOR_CALC, GLOBAL
from armagomen.battle_observer.settings.interface import IBOSettingsLoader
from armagomen.battle_observer.shared.interface import IShotResultHelper
from armagomen.utils.override import overrideMethod
from AvatarInputHandler.gun_marker_ctrl import _CrosshairShotResults, computePiercingPowerAtDist
from constants import SHELL_MECHANICS_TYPE, SHELL_TYPES
from DestructibleEntity import DestructibleEntity
from gui.battle_control import avatar_getter
from gui.Scaleform.daapi.view.battle.shared.crosshair import plugins
from gui.Scaleform.genConsts.CROSSHAIR_VIEW_ID import CROSSHAIR_VIEW_ID
from helpers import dependency
from items.components.component_constants import MODERN_HE_PIERCING_POWER_REDUCTION_FACTOR_FOR_SHIELDS
from Vehicle import Vehicle


class _ShotResult(_CrosshairShotResults):
    UNDEFINED_RESULT = (SHOT_RESULT.UNDEFINED, None)
    shotResultHelper = dependency.instance(IShotResultHelper)

    @classmethod
    def _collisionIsBad(cls, collision):
        return collision is None or collision.entity is None or not isinstance(collision.entity, (Vehicle, DestructibleEntity)) or \
            collision.entity.health <= 0

    @classmethod
    def _isDestructibleComponent(cls, entity, componentID):
        return entity.isDestructibleComponent(componentID) if isinstance(entity, DestructibleEntity) else True

    @classmethod
    def _getShotResult(cls, gunMarker, multiplier, player):
        collision = gunMarker.collData
        if player is None or cls._collisionIsBad(collision) or collision.entity.publicInfo['team'] == player.team:
            return cls.UNDEFINED_RESULT
        return cls._result(gunMarker, multiplier, player)

    @classmethod
    def _result(cls, gunMarker, multiplier, player):
        entity = gunMarker.collData.entity
        collision_details = cls._getAllCollisionDetails(gunMarker.position, gunMarker.direction, entity)
        if collision_details is None:
            return cls.UNDEFINED_RESULT
        vDesc = player.getVehicleDescriptor()
        gunInstallationSlot = vDesc.gunInstallations[gunMarker.gunInstallationIndex]
        shot = vDesc.shot if gunInstallationSlot.isMainInstallation() else gunInstallationSlot.gun.shots[0]
        shell = shot.shell
        distance = player.position.flatDistTo(gunMarker.position)
        piercing_power = computePiercingPowerAtDist(shot.piercingPower, distance, shot.maxDistance, multiplier)
        if piercing_power == 0.0:
            return cls.UNDEFINED_RESULT
        if shell.kind == SHELL_TYPES.HIGH_EXPLOSIVE and shell.type.mechanics == SHELL_MECHANICS_TYPE.MODERN:
            return cls.__computeArmorModernHE(collision_details, shell, piercing_power, entity)
        elif cls._SHELL_EXTRA_DATA[shell.kind].hasPenetrationLoss:
            return cls.__computeArmorJetLoss(collision_details, shell, piercing_power, entity)
        else:
            return cls.__computeArmorDefault(collision_details, shell, piercing_power, entity)

    @classmethod
    def _checkShotResult(cls, armor, piercing_power, no_damage):
        if no_damage:
            return SHOT_RESULT.UNDEFINED, 0.0
        pp_min, pp_max = cls.shotResultHelper.getMinMaxPiercingPower(piercing_power)
        if armor <= pp_min:
            return SHOT_RESULT.GREAT_PIERCED, 1.0
        elif armor > pp_max:
            return SHOT_RESULT.NOT_PIERCED, 0.0
        else:
            return SHOT_RESULT.LITTLE_PIERCED, (pp_max - armor) / (pp_max - pp_min)

    @classmethod
    def __computeArmorDefault(cls, collision_details, shell, piercing_power, entity):
        full_armor = 0.0
        ignored_materials = set()
        no_damage = True
        ricochet = False

        for detail in collision_details:
            comp_name = detail.compName
            mat_info = detail.matInfo
            if not mat_info or not cls._isDestructibleComponent(entity, comp_name):
                continue
            mat_key = (comp_name, mat_info.kind)
            if mat_key in ignored_materials:
                continue
            hit_angle_cos = detail.hitAngleCos if mat_info.useHitAngle else 1.0
            if cls._shouldRicochet(shell, hit_angle_cos, mat_info):
                ricochet = True
                break
            full_armor += cls._computePenetrationArmor(shell, hit_angle_cos, mat_info)
            if mat_info.vehicleDamageFactor:
                no_damage = False
                break
            if mat_info.collideOnceOnly:
                ignored_materials.add(mat_key)
        result, chance = cls._checkShotResult(full_armor, piercing_power, ricochet or no_damage)
        data = (full_armor, piercing_power, shell.caliber, ricochet, no_damage, chance)
        return result, data

    @classmethod
    def __computeArmorJetLoss(cls, collision_details, shell, piercing_power, entity):
        full_armor = 0.0
        jet_start_dist = 0.0
        ignored_materials = set()
        no_damage = True
        ricochet = False

        for detail in collision_details:
            comp_name = detail.compName
            mat_info = detail.matInfo
            if not mat_info or not cls._isDestructibleComponent(entity, comp_name):
                continue
            mat_key = (comp_name, mat_info.kind)
            if mat_key in ignored_materials:
                continue
            hit_angle_cos = detail.hitAngleCos if mat_info.useHitAngle else 1.0
            if jet_start_dist > 0.0:
                jet_dist = detail.dist - jet_start_dist
                if jet_dist > 0.0:
                    loss = 1.0 - jet_dist * shell.type.piercingPowerLossFactorByDistance
                    if loss <= 0.0:
                        break
                    piercing_power *= loss
            else:
                ricochet = cls._shouldRicochet(shell, hit_angle_cos, mat_info)
                if ricochet:
                    break
            armor = cls._computePenetrationArmor(shell, hit_angle_cos, mat_info)
            full_armor += armor
            if mat_info.vehicleDamageFactor:
                no_damage = False
                break
            jet_start_dist = detail.dist + armor * 0.001
            if mat_info.collideOnceOnly:
                ignored_materials.add(mat_key)

        result, chance = cls._checkShotResult(full_armor, piercing_power, ricochet or no_damage)
        data = (full_armor, piercing_power, shell.caliber, ricochet, no_damage, chance)
        return result, data

    @classmethod
    def __computeArmorModernHE(cls, collision_details, shell, piercing_power, entity):
        full_armor = 0.0
        ignored_materials = set()
        no_damage = True
        shield_penetration = shell.type.shieldPenetration

        for detail in collision_details:
            comp_name = detail.compName
            mat_info = detail.matInfo
            if not mat_info or not cls._isDestructibleComponent(entity, comp_name):
                continue
            mat_key = (comp_name, mat_info.kind)
            if mat_key in ignored_materials:
                continue
            hit_angle_cos = detail.hitAngleCos if mat_info.useHitAngle else 1.0
            armor = cls._computePenetrationArmor(shell, hit_angle_cos, mat_info)
            full_armor += armor
            if mat_info.vehicleDamageFactor:
                no_damage = False
                break
            if shield_penetration:
                piercing_power -= armor * MODERN_HE_PIERCING_POWER_REDUCTION_FACTOR_FOR_SHIELDS
                if piercing_power <= 0.0:
                    break
            if mat_info.collideOnceOnly:
                ignored_materials.add(mat_key)

        result, chance = cls._checkShotResult(full_armor, piercing_power, no_damage)
        data = (full_armor, piercing_power, shell.caliber, False, no_damage, chance)
        return result, data


class _ShotResultAll(_ShotResult):

    @classmethod
    def _getShotResult(cls, gunMarker, multiplier, player):
        if player is None or cls._collisionIsBad(gunMarker.collData):
            return cls.UNDEFINED_RESULT
        return cls._result(gunMarker, multiplier, player)


class ShotResultIndicatorPlugin(plugins.ShotResultIndicatorPlugin):
    settingsLoader = dependency.descriptor(IBOSettingsLoader)

    def __init__(self, parentObj):
        self._avatar = None
        self.__has_armor_data = False
        super(ShotResultIndicatorPlugin, self).__init__(parentObj)
        self.__resolver = _ShotResultAll if self.settingsLoader.getSetting(ARMOR_CALC.NAME, ARMOR_CALC.ON_ALLY) else _ShotResult

    def __onGunMarkerStateChanged(self, markerType, gunMarkerState, supportMarkersInfo):
        if not self.__isEnabled:
            return
        shot_result, armor_data = self.__resolver._getShotResult(gunMarkerState, self.__piercingMultiplier, self._avatar)
        if shot_result in self.__colors:
            color = self.__colors[shot_result]
            if self.__cache[markerType] != shot_result and self._parentObj.setGunMarkerColor(markerType, color):
                self.__cache[markerType] = shot_result
                self.__resolver.shotResultHelper.onMarkerColorChanged(color)
            has_data = armor_data is not None
            if has_data or self.__has_armor_data:
                self.__has_armor_data = has_data
                self.__resolver.shotResultHelper.onArmorChanged(armor_data)

    def start(self):
        import BigWorld
        self._avatar = BigWorld.player()
        super(ShotResultIndicatorPlugin, self).start()
        prebattleCtrl = self.sessionProvider.dynamic.prebattleSetup
        if prebattleCtrl is not None:
            prebattleCtrl.onVehicleChanged += self.__updateCurrVehicleInfo
        self.__mapping[CROSSHAIR_VIEW_ID.STRATEGIC] = True

    def stop(self):
        self._avatar = None
        super(ShotResultIndicatorPlugin, self).stop()
        prebattleCtrl = self.sessionProvider.dynamic.prebattleSetup
        if prebattleCtrl is not None:
            prebattleCtrl.onVehicleChanged -= self.__updateCurrVehicleInfo
        self.__resolver = None

    def __updateCurrVehicleInfo(self, vehicle):
        if not avatar_getter.isObserver() and self.__resolver is not None:
            self.__resolver.shotResultHelper.updateRandomization(vehicle)


@overrideMethod(plugins, 'createPlugins')
def createPlugins(base, *args):
    _plugins = base(*args)
    settingsLoader = dependency.instance(IBOSettingsLoader)
    if settingsLoader.getSetting(ARMOR_CALC.NAME, GLOBAL.ENABLED):
        _plugins['shotResultIndicator'] = ShotResultIndicatorPlugin
    return _plugins


def fini():
    pass
