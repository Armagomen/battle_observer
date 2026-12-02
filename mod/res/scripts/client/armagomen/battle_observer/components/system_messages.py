# coding=utf-8

from random import choice

from armagomen._constants import getLogo, IMAGE_DIR, URLS
from armagomen._logger import IALogger
from armagomen.battle_observer.i18n.donate_messages import MESSAGES
from armagomen.battle_observer.shared.interface import IBOOnline
from armagomen.utils.common import delayedCall, openWebBrowser
from armagomen.utils.override import overrideMethod
from datetime import datetime, timedelta
from gui.clans.clan_cache import g_clanCache
from gui.shared import event_dispatcher
from gui.shared.personality import ServicesLocator
from gui.SystemMessages import SM_TYPE
from helpers import dependency, getClientLanguage
from notification.NotificationListView import NotificationListView
from notification.NotificationPopUpViewer import NotificationPopUpViewer
from realm import CURRENT_REALM
from skeletons.gui.app_loader import GuiGlobalSpaceID
from skeletons.gui.system_messages import ISystemMessages
from skeletons.gui.web import IWebController
from wg_async import wg_async

CLAN_ID = 500223690
TIMEOUT = 40


def pushMessage(text):
    dependency.instance(ISystemMessages).pushMessage(text, SM_TYPE.Warning)


class ClanInvite(object):
    logger = dependency.descriptor(IALogger)
    _webCtrl = dependency.descriptor(IWebController)

    def __init__(self):
        self.message = (
            "{logo}<font color='#fafafa'>",
            "<p><b>Запрошуємо тебе до клану.</b></p>",
            "<p><a href='event:{tag}'>{name}</a></p>",
            "<p>Отримуй більше бонусів у грі: бустери, камуфляжі, резерви (за умови наявності та якщо буде кому вмикати) та багато іншого.</p>",
            "<p>Умови вступу: щонайменше 1000 боїв, активність 2–3 рази на тиждень.</p></font>",
        )
        self.show_invite = None
        self.clan_name = ""
        self.tag = ""
        self.showed = False

    def setEnabled(self):
        if CURRENT_REALM == "EU" and getClientLanguage() in ("ru", "uk") and not g_clanCache.isInClan:
            clan_info = self._webCtrl.getClanDossier(clanDbID=CLAN_ID).getClanInfo()
            self.show_invite = clan_info.hasFreePlaces()
            self.clan_name = clan_info.getClanName()
            self.tag = clan_info.getTag()
            self.logger.logDebug("ClanInvite.show_invite: {} - {}", self.show_invite, self.clan_name)
        else:
            self.show_invite = False

    @delayedCall(8.0)
    def pushClanInviteMessage(self):
        if self.show_invite is None and self._webCtrl.isStarted:
            self.setEnabled()

        if self.show_invite and not self.showed:
            pushMessage("\n".join(self.message).format(logo=getLogo(big=False), name=self.clan_name, tag=self.tag))
            self.showed = True


class Donate(object):
    logger = dependency.descriptor(IALogger)
    online = dependency.descriptor(IBOOnline)
    MONEY_ICO = "<img src='{}/donate/money.png' width='16' height='16' vspace='-3'>".format(IMAGE_DIR)

    def __init__(self):
        self.__lastMessage = None
        self.pattern = (
            "{logo}",
            "<p><font color='#ffff29'>{msg}</font></p>",
            "<p>{img} <a href='event:{url}'>DONATE.</a></p>",
            "<p><font color='#fafafa'>{online}</font></p>",
        )

    def getRandomMessage(self):
        message = choice(MESSAGES)
        while message == self.__lastMessage and len(MESSAGES) > 1:
            message = choice(MESSAGES)
        self.__lastMessage = message
        return message.decode("utf-8")

    @wg_async
    def pushDonateMessage(self):
        stats_info = yield self.online.get_stats_by_region()
        message = "\n".join(self.pattern).format(logo=getLogo(big=False), msg=self.getRandomMessage(),
                                                 online=stats_info, url=URLS.DONATE, img=self.MONEY_ICO)

        pushMessage(message)
        self.logger.logInfo("A donation message has been sent to the user. Repeated in {} minutes.", TIMEOUT)


class Listener(object):
    logger = dependency.descriptor(IALogger)

    def __init__(self):
        self.timeDelta = datetime.now() + timedelta(minutes=5)
        self.clan_invite = ClanInvite()
        self.donate = Donate()
        ServicesLocator.appLoader.onGUISpaceEntered += self.onGUISpaceEntered

    def fini(self):
        ServicesLocator.appLoader.onGUISpaceEntered -= self.onGUISpaceEntered

    def onGUISpaceEntered(self, spaceID):
        if spaceID == GuiGlobalSpaceID.LOBBY:
            if "WG" in str(g_clanCache.clanAbbrev):
                return
            current_time = datetime.now()
            if current_time >= self.timeDelta or self.logger.is_debug:
                self.timeDelta = current_time + timedelta(minutes=TIMEOUT)
                self.donate.pushDonateMessage()
                self.clan_invite.pushClanInviteMessage()


listener = Listener()


def fini():
    listener.fini()


@overrideMethod(NotificationListView, "onClickAction")
@overrideMethod(NotificationPopUpViewer, "onClickAction")
def clickAction(base, view, typeID, entityID, action):
    if action in URLS:
        return openWebBrowser(action)
    elif action in listener.clan_invite.tag:
        return event_dispatcher.showClanProfileWindow(CLAN_ID, action)
    return base(view, typeID, entityID, action)
