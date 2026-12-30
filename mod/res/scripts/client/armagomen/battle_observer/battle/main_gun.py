import math

from armagomen._constants import MAIN_GUN
from armagomen.battle_observer.meta.battle.main_gun_meta import MainGunMeta
from armagomen.utils.common import safe_int
from commendations_common.CommendationHelpers import getTeamInfoLiveTagsComponent
from gui.battle_control.battle_constants import FEEDBACK_EVENT_ID
from gui.battle_control.controllers.battle_field_ctrl import IBattleFieldListener
from live_tags_constants import LIVE_TAG_TYPES


class MainGun(MainGunMeta, IBattleFieldListener):

    def __init__(self):
        super(MainGun, self).__init__()
        self._warning = False
        self._isPlayerDeath = False
        self.gunScore = 0
        self.playerDamage = 0
        self.totalEnemiesHP = 0
        self.topDamagerID = 0
        self.teamInfoLiveTagsComponents = None

    def _populate(self):
        super(MainGun, self)._populate()
        feedback = self.sessionProvider.shared.feedback
        if feedback is not None:
            feedback.onPlayerFeedbackReceived += self.onPlayerFeedbackReceived
        arena = self._arenaVisitor.getArenaSubscription()
        if arena is not None:
            arena.onVehicleKilled += self.onVehicleKilled
            if self._arenaVisitor.hasLiveTags():
                self.teamInfoLiveTagsComponents = getTeamInfoLiveTagsComponent(arena.teamInfo)
                if self.teamInfoLiveTagsComponents is not None:
                    self.teamInfoLiveTagsComponents.onStateUpdate += self._updateLiveTags

    def _dispose(self):
        feedback = self.sessionProvider.shared.feedback
        if feedback is not None:
            feedback.onPlayerFeedbackReceived -= self.onPlayerFeedbackReceived
        arena = self._arenaVisitor.getArenaSubscription()
        if arena is not None:
            arena.onVehicleKilled -= self.onVehicleKilled
        if self.teamInfoLiveTagsComponents is not None:
            self.teamInfoLiveTagsComponents.onStateUpdate -= self._updateLiveTags
            self.teamInfoLiveTagsComponents = None
        super(MainGun, self)._dispose()

    def _checkTopDamagerWarning(self):
        if not self.topDamagerID:
            return
        warning = self.topDamagerID != self.playerVehicleID and self.playerDamage > self.gunScore
        if self._warning != warning:
            self._warning = warning
            self.updateMainGun()

    def _updateLiveTags(self):
        if self._isPlayerDeath:
            return
        vehicles = set()
        for tag_info in self.teamInfoLiveTagsComponents.liveTags:
            if tag_info['tag'] == LIVE_TAG_TYPES.TOP_DAMAGE:
                vehicles.update(tag_info['vehicles'])
                break

        if not vehicles:
            return

        top_id = vehicles.pop()
        if vehicles and top_id == self.playerVehicleID:
            top_id = vehicles.pop()

        if top_id != self.topDamagerID:
            self.topDamagerID = top_id
            self._checkTopDamagerWarning()

    def onVehicleKilled(self, targetID, *args, **kwargs):
        if self.playerVehicleID == targetID:
            self._warning = True
            self._isPlayerDeath = True
            self.updateMainGun()

    def updateTeamHealth(self, alliesHP, enemiesHP, totalAlliesHP, totalEnemiesHP):
        if self.totalEnemiesHP != totalEnemiesHP:
            self.totalEnemiesHP = totalEnemiesHP
            self.gunScore = max(MAIN_GUN.MIN_GUN_DAMAGE, safe_int(math.ceil(totalEnemiesHP * MAIN_GUN.DAMAGE_RATE)))
            self.updateMainGun()
        elif not self._warning and enemiesHP < self.gunScore - self.playerDamage:
            self._warning = True
            self.updateMainGun()

    def updateMainGun(self):
        self.as_gunDataS(self.playerDamage, self.gunScore, self._warning)

    def onPlayerFeedbackReceived(self, events):
        if self.isPlayerVehicle:
            for event in events:
                if event.getType() == FEEDBACK_EVENT_ID.PLAYER_DAMAGED_HP_ENEMY:
                    self.playerDamage += safe_int(event.getExtra().getDamage())
                    self.updateMainGun()
