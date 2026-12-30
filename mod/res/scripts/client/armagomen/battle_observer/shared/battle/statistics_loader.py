import json
from collections import defaultdict

from armagomen._constants import API_KEY
from armagomen.logger import IALogger
from armagomen.battle_observer.shared.interface import IStatisticsDataLoader
from armagomen.utils.async_request import async_url_request
from armagomen.utils.common import addCallback, safe_int
from datetime import datetime, timedelta
from Event import SafeEvent
from helpers import dependency
from skeletons.gui.battle_session import IBattleSessionProvider
from uilogging.core.core_constants import HTTP_OK_STATUS
from wg_async import wg_async


def get_urls():
    from realm import CURRENT_REALM
    realm_to_domain = {"EU": "eu", "ASIA": "asia", "NA": "com"}
    domain = realm_to_domain.get(CURRENT_REALM)
    if not domain:
        return None, None
    main = "https://api.worldoftanks.%s/wot/account/" % domain
    info_url = (
        main + ("info/?application_id=%s&account_id={}&extra=statistics.random&"
                "fields=statistics.random.wins,statistics.random.battles") % API_KEY
    )
    wtr_url = main + "wtr/?application_id=%s&account_id={}&fields=rating" % API_KEY
    return info_url, wtr_url


INFO_URL, WTR_URL = get_urls()
SEPARATOR = ","


class StatisticsDataLoader(IStatisticsDataLoader):
    sessionProvider = dependency.descriptor(IBattleSessionProvider)
    logger = dependency.descriptor(IALogger)

    def __init__(self):
        super(StatisticsDataLoader, self).__init__()
        self.logger.logInfo("Initializing StatisticsDataLoader")
        self.onDataResponse = SafeEvent()
        self.timeDelta = datetime.now() + timedelta(hours=4)
        self._load_try = 0
        self.__cached_players = defaultdict(dict)

    @property
    def enabled(self):
        return INFO_URL is not None

    def fini(self):
        self.__cached_players.clear()
        self.onDataResponse.clear()
        self.logger.logInfo("Finished StatisticsDataLoader")

    def getPlayerCache(self, databaseID):
        return self.__cached_players[str(databaseID)]

    def __onInfoResponse(self, response, DBIDs):
        if response.responseCode == HTTP_OK_STATUS:
            try:
                body = json.loads(response.body)
            except (TypeError, ValueError):
                body = {}
            response_data = body.get("data", {})
            if not response_data:
                self.delayedLoad(response.responseCode, self.requestInfo, DBIDs)
                return
            for k, v in response_data.iteritems():
                if not isinstance(v, dict):
                    continue
                statistics = v.get("statistics")
                if not isinstance(statistics, dict):
                    continue
                random_stats = statistics.get("random")
                if isinstance(random_stats, dict) and random_stats:
                    self.__cached_players[k].update((key, safe_int(val)) for key, val in random_stats.iteritems())
            self.logger.logDebug("StatisticsDataLoader/__onInfoResponse: FINISH request INFO data={}", response_data)
            self.requestWTR(DBIDs)
        else:
            self.delayedLoad(response.responseCode, self.requestInfo, DBIDs)

    def __onWTRResponse(self, response, DBIDs):
        if response.responseCode == HTTP_OK_STATUS:
            try:
                body = json.loads(response.body)
            except (TypeError, ValueError):
                body = {}
            response_data = body.get("data", {})
            if not response_data:
                self.delayedLoad(response.responseCode, self.requestInfo, DBIDs)
                return
            for k, v in response_data.iteritems():
                if not isinstance(v, dict):
                    continue
                self.__cached_players[k].update((key, safe_int(val)) for key, val in v.iteritems())
            self.logger.logDebug("StatisticsDataLoader/__onWTRResponse: FINISH request WTR data={}", response_data)
            self.onResponse(DBIDs)
        else:
            self.delayedLoad(response.responseCode, self.requestWTR, DBIDs)

    def onResponse(self, DBIDs):
        arenaDP = self.sessionProvider.getArenaDP()
        self.onDataResponse({arenaDP.getVehIDByAccDBID(safe_int(accountDBID)): self.__cached_players[accountDBID] for accountDBID in DBIDs})
        self._load_try = 0

    def delayedLoad(self, code, method, DBIDs):
        if self._load_try < 10:
            self._load_try += 1
            self.logger.logError("StatisticsDataLoader: error loading statistic data - {}/{}", self._load_try, code)
            addCallback(5.0, method, DBIDs)

    def requestStatisticsFromApi(self, DBIDs):
        current_time = datetime.now()
        if current_time >= self.timeDelta:
            self.timeDelta = current_time + timedelta(hours=4)
            self.__cached_players.clear()
        loaded = set()
        to_request = set()
        for accountDBID in DBIDs:
            if len(self.__cached_players[accountDBID]) != 3:
                to_request.add(accountDBID)
            else:
                loaded.add(accountDBID)
        if loaded:
            self.onResponse(loaded)
        if to_request:
            self.logger.logInfo("requestStatisticsFromApi: request data for {} players, cached {}", len(to_request), len(loaded))
            self.logger.logDebug("requestStatisticsFromApi: request data: ids={}", to_request)
            self.requestInfo(to_request)

    @wg_async
    def requestWTR(self, DBIDs):
        response = yield async_url_request(WTR_URL.format(SEPARATOR.join(DBIDs)))
        self.__onWTRResponse(response, DBIDs)

    @wg_async
    def requestInfo(self, DBIDs):
        response = yield async_url_request(INFO_URL.format(SEPARATOR.join(DBIDs)))
        self.__onInfoResponse(response, DBIDs)
