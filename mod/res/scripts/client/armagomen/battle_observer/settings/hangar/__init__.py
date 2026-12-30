import copy
from math import ceil

from Keys import KEY_LALT, KEY_RALT
from armagomen._constants import (
    ANOTHER, ARCADE, CLOCK, CLOCK_STYLES, COLORED_ICONS, CONFIG_INTERFACE, DAMAGE_LOG, DEBUG_PANEL,
    DISPERSION, GLOBAL, HP_BARS, MAIN, MINIMAP, MOD_NAME, PANELS, SIXTH_SENSE, SNIPER, STATISTICS, STRATEGIC,
    URLS,
)
from armagomen.logger import IALogger
from armagomen.battle_observer.i18n.hangar_settings import localization, LOCKED_MESSAGE
from armagomen.battle_observer.settings.hangar.settings_helper import (
    C_INTERFACE_SPLITTER, convertDict, getCollectionIndex, makeTooltip, unpackDictPath,
)
from armagomen.battle_observer.settings.interface import IBOSettingsLoader
from armagomen.utils.common import (
    delayedCall, encodeData, IS_XVM_INSTALLED, openWebBrowser, printDebuginfo, safe_index, safe_int, SIXTH_SENSE_LIST,
    SIXTH_SENSE_PATH, unicodeTime,
)
from debug_utils import LOG_CURRENT_EXCEPTION
from helpers import dependency

settingsVersion = 45
LOCKED_BLOCKS = {STATISTICS.NAME, PANELS.NAME, MINIMAP.NAME, COLORED_ICONS.NAME}


class CreateElement(object):

    def __init__(self):
        super(CreateElement, self).__init__()
        self.bid_to_collection = {
            (HP_BARS.NAME, HP_BARS.STYLE): (HP_BARS.STYLES, self.createBarStyleDropDown),
            (DEBUG_PANEL.NAME, DEBUG_PANEL.STYLE): (DEBUG_PANEL.STYLES, self.createDebugStyleDropDown),
            (SIXTH_SENSE.NAME, SIXTH_SENSE.ICON_NAME): (SIXTH_SENSE_LIST, self.createSixthSenseDropDown),
            (STATISTICS.NAME, STATISTICS.DEFAULT): (STATISTICS.VALUES, self.createDropDown),
            (CLOCK.NAME, CLOCK.FORMAT): (CLOCK_STYLES, self.createClockDropdown),
        }

    @staticmethod
    def createLabel(blockID, name):
        block = localization.get(blockID, {})
        if name in block or name == "text_size":
            return {
                'type': 'Label', 'text': block.get(name, name),
                'tooltip': makeTooltip(block.get(name, name), block.get('{}_tooltip'.format(name))),
                'tooltipIcon': 'no_icon',
            }
        return None

    @staticmethod
    def createEmpty():
        return {'type': 'Empty'}

    @staticmethod
    def getControlType(value, cType):
        result = cType
        if result is None:
            if isinstance(value, str):
                result = 'TextInputColor' if value.startswith("#") else 'TextInputField'
            elif type(value) is bool:
                result = 'CheckBox'
        return result or 'Empty'

    def createControl(self, blockID, varName, value, cType=None):
        result = self.createLabel(blockID, varName)
        if result is not None:
            result.update({
                'type': self.getControlType(value, cType), 'value': value, 'varName': varName,
                GLOBAL.WIDTH: 350, 'defaultSelection': False,
            })
            if cType == 'Button':
                result.update({GLOBAL.WIDTH: 300, 'btnName': varName})
        return result

    def createDropDown(self, blockID, varName, values, value):
        result = self.createControl(blockID, varName, value, cType='Dropdown')
        if result is not None:
            result.update({'options': [{'label': x} for x in values]})
        return result

    def createClockDropdown(self, blockID, varName, values, value):
        result = self.createControl(blockID, varName, value, cType='Dropdown')
        if result is not None:
            result.update({'options': [{'label': unicodeTime(x)} for x in values], GLOBAL.WIDTH: 190})
        return result

    def createSixthSenseDropDown(self, blockID, varName, icons, icon):
        result = self.createControl(blockID, varName, icon, cType='Dropdown')
        if result is not None:
            image = "<img src='img://{}{}' width='180' height='180'>"
            result.update({
                'options': [
                    {'label': x.rsplit('.', 1)[0], 'tooltip': makeTooltip(body=image.format(SIXTH_SENSE_PATH, x))} for x
                    in icons],
                GLOBAL.WIDTH: 190,
            })
        return result

    def createDebugStyleDropDown(self, blockID, varName, icons, icon):
        result = self.createControl(blockID, varName, icon, cType='Dropdown')
        if result is not None:
            image = "<img src='img://gui/maps/icons/battle_observer/style/debug/{}.jpg' width='240'>"
            result.update({
                'options': [{'label': x, 'tooltip': makeTooltip(body=image.format(x))} for x in icons],
                GLOBAL.WIDTH: 190,
            })
        return result

    def createBarStyleDropDown(self, blockID, varName, icons, icon):
        result = self.createControl(blockID, varName, icon, cType='Dropdown')
        if result is not None:
            image = "<img src='img://gui/maps/icons/battle_observer/style/health/{}.jpg' width='300'>"
            result.update({
                'options': [{'label': x, 'tooltip': makeTooltip(body=image.format(x))} for x in icons],
                GLOBAL.WIDTH: 190,
            })
        return result

    def createRadioButtonGroup(self, blockID, varName, options, value):
        result = self.createDropDown(blockID, varName, options, value)
        if result is not None:
            result.update(type="RadioButtonGroup")
        return result

    def createHotKey(self, blockID, varName, value):
        result = self.createControl(blockID, varName, value, cType='KeyInput')
        if result is not None:
            result['defaultValue'] = [[KEY_LALT, KEY_RALT]]
        return result

    def __createNumeric(self, blockID, varName, cType, value, vMin=0, vMax=0):
        result = self.createControl(blockID, varName, value, cType=cType)
        if result is not None:
            result.update({'minimum': vMin, 'maximum': vMax})
        return result

    def createStepper(self, blockID, varName, vMin, vMax, step, value):
        result = self.__createNumeric(blockID, varName, 'NumericStepper', value, vMin=vMin, vMax=vMax)
        if result is not None:
            result.update({'stepSize': step, 'canManualInput': True})
        return result

    def createSlider(self, blockID, varName, vMin, vMax, step, value):
        result = self.__createNumeric(blockID, varName, 'Slider', value, vMin=vMin, vMax=vMax)
        if result is not None:
            result.update({'snapInterval': step, 'format': '{{value}}'})
        return result

    def createRangeSlider(self, blockID, varName, vMin, vMax, step, minRangeDistance, divisionLabelStep, value):
        result = self.__createNumeric(blockID, varName, 'RangeSlider', value, vMin=vMin, vMax=vMax)
        if result is not None:
            result.update({
                'snapInterval': step,
                "minRangeDistance": minRangeDistance,
                "divisionStep": 1,
                "divisionLabelStep": divisionLabelStep,
            })
        return result

    def createStepsRangeSlider(self, blockID, varName, value):
        return self.createRangeSlider(blockID, varName, 2, 40, 2, 6, 2, value)

    @staticmethod
    def createBlock(blockID, params, column1, column2):
        name = localization.get(blockID, {}).get("header", blockID)
        warning = IS_XVM_INSTALLED and blockID in LOCKED_BLOCKS
        if warning:
            name = " ".join((name, "<font color='#ff3d3d'>{}</font>".format(LOCKED_MESSAGE)))
        return {
            'modDisplayName': "<font color='#FFFFFF'>{}</font>".format(name),
            'settingsVersion': settingsVersion, GLOBAL.ENABLED: params.get(GLOBAL.ENABLED, True) and not warning,
            'showToggleButton': GLOBAL.ENABLED in params and not warning, 'inBattle': False,
            'position': CONFIG_INTERFACE.BLOCK_IDS.index(blockID), 'column1': column1, 'column2': column2,
        }

    hk_bk = (
        (MINIMAP.ZOOM, MINIMAP.ZOOM_KEY), (DAMAGE_LOG.NAME, DAMAGE_LOG.HOT_KEY), (PANELS.NAME, PANELS.BAR_HOT_KEY),
        (PANELS.NAME, PANELS.DAMAGES_HOT_KEY), (STATISTICS.NAME, STATISTICS.HOT_KEY),
    )

    distRange = ((ARCADE.NAME, ARCADE.DIST_RANGE), (STRATEGIC.NAME, STRATEGIC.DIST_RANGE))

    def createItem(self, blockID, key, value):
        t, bk = type(value), (blockID, key)
        if t is str:
            if GLOBAL.ALIGN in key:
                collection = GLOBAL.ALIGN_LIST
                return self.createRadioButtonGroup(blockID, key, collection, getCollectionIndex(value, collection))
            elif bk in self.bid_to_collection:
                collection, func = self.bid_to_collection[bk]
                return func(blockID, key, collection, getCollectionIndex(value, collection))
            return self.createControl(blockID, key, value)
        if t is bool:
            return self.createControl(blockID, key, value)
        if t is int:
            return self.createStepper(blockID, key, -3000, 3000, 1, value)
        if t is float:
            if bk == (DISPERSION.NAME, DISPERSION.SCALE):
                return self.createSlider(blockID, key, 0.3, 1.0, 0.01, value)
            elif bk == (COLORED_ICONS.NAME, COLORED_ICONS.BLACKOUT):
                return self.createStepper(blockID, key, -2.0, 2.0, 0.01, value)
            elif bk == (SNIPER.NAME, SNIPER.DISABLE_LATENCY):
                return self.createSlider(blockID, key, 0.0, 3.0, 0.1, value)
            return self.createStepper(blockID, key, 0.0, 300.0, 1.0, value)
        if t is list:
            if bk in self.hk_bk:
                return self.createHotKey(blockID, key, value)
            elif bk == (SNIPER.NAME, SNIPER.STEPS):
                return self.createStepsRangeSlider(blockID, key, (min(value), max(value)))
            elif bk in self.distRange:
                return self.createRangeSlider(blockID, key, 0, 300, 2, 20, 20, value)
        return None


class SettingsInterface(CreateElement):
    loader = dependency.descriptor(IBOSettingsLoader)
    logger = dependency.descriptor(IALogger)

    def __init__(self, version, api):
        self.logger.logInfo('Initializing SettingsInterface')
        self.modsListApi, self.vxSettingsApi, self.apiEvents = api
        super(SettingsInterface, self).__init__()
        self.inited = set()
        self.configID = safe_index(self.loader.configsList, self.loader.configName)
        self.loader.onOtherConfigReadComplete += self.onOtherConfigReadComplete
        self.vxSettingsApi.onFeedbackReceived += self.onFeedbackReceived
        localization['service']['name'] = localization['service']['name'].format(version)
        localization['service']['windowTitle'] = localization['service']['windowTitle'].format(version)

        self.addModsToVX()
        self.addModificationToModList()

    def fini(self):
        self.inited.clear()
        self.loader.onOtherConfigReadComplete -= self.onOtherConfigReadComplete
        self.vxSettingsApi.onFeedbackReceived -= self.onFeedbackReceived
        self.logger.logInfo('Finished SettingsInterface')

    def addModificationToModList(self):
        """register settings window in modsListApi"""
        kwargs = {
            'name': localization['service']['name'], 'description': localization['service']['description'],
            'icon': 'gui/maps/icons/battle_observer/hangar_settings_image.png',
            GLOBAL.ENABLED: True, 'login': True, 'lobby': True, 'callback': self.load_window,
        }
        self.modsListApi.addModification(MOD_NAME, **kwargs)

    def addModsToVX(self):
        self.vxSettingsApi.addContainer(MOD_NAME, localization['service'], skipDiskCache=True, useKeyPairs=True)
        for blockID in CONFIG_INTERFACE.BLOCK_IDS:
            if blockID in self.inited:
                continue
            try:
                template = self.getTemplate(blockID)
                if template is not None:
                    self.vxSettingsApi.addMod(
                        MOD_NAME, blockID, lambda *args: template, dict(), lambda *args: None,
                        button_handler=self.onButtonPress,
                    )
                else:
                    self.logger.logWarning("SettingsInterface addModsToVX template is None: {}", blockID)
            except Exception as err:
                self.logger.logWarning('SettingsInterface addModsToVX: {} {}'.format(blockID, str(err)))
                LOG_CURRENT_EXCEPTION(tags=[MOD_NAME])
            else:
                self.inited.add(blockID)
                self.logger.logDebug("SettingsInterface addModsToVX: {}", blockID)

    @delayedCall(1.0)
    def load_window(self):
        """Loading settings window"""
        self.vxSettingsApi.loadWindow(MOD_NAME)

    def onOtherConfigReadComplete(self, new_id):
        self.configID = new_id
        for blockID in CONFIG_INTERFACE.BLOCK_IDS:
            self.updateMod(blockID)
        self.load_window()

    def onFeedbackReceived(self, container, event):
        """Feedback EVENT"""
        if container != MOD_NAME:
            return
        if event == self.apiEvents.WINDOW_CLOSED:
            self.vxSettingsApi.onSettingsChanged -= self.onSettingsChanged
            self.vxSettingsApi.onDataChanged -= self.onDataChanged
        elif event == self.apiEvents.WINDOW_LOADED:
            self.vxSettingsApi.onSettingsChanged += self.onSettingsChanged
            self.vxSettingsApi.onDataChanged += self.onDataChanged

    def updateMod(self, blockID):
        if blockID not in self.inited:
            try:
                template = self.getTemplate(blockID)
                if template is not None:
                    self.vxSettingsApi.updateMod(MOD_NAME, blockID, lambda *args: template)
                else:
                    self.logger.logWarning("SettingsInterface updateMod template is None: {}", blockID)
            except Exception as error:
                self.logger.logError(error)
                LOG_CURRENT_EXCEPTION(tags=[MOD_NAME])
            else:
                self.inited.add(blockID)
                self.logger.logDebug("SettingsInterface updateMod: {}", blockID)

    def map_value(self, blockID, key, val):
        bk = (blockID, key)
        if GLOBAL.ALIGN == key:
            return GLOBAL.ALIGN_LIST[val]
        elif bk in self.bid_to_collection and isinstance(val, int):
            return self.bid_to_collection[bk][0][val]
        elif bk == (SNIPER.NAME, SNIPER.STEPS):
            return map(float, range(val[0], val[1] + 2, 2))
        elif bk in self.distRange:
            return map(float, val)
        return val

    def onSettingsChanged(self, modID, blockID, data):
        """Saves made by the user settings in the settings file."""
        if MOD_NAME != modID:
            return
        data = encodeData(data)
        if blockID == ANOTHER.CONFIG_SELECT and self.configID != data['selector']:
            self.vxSettingsApi.processEvent(MOD_NAME, self.apiEvents.CALLBACKS.CLOSE_WINDOW)
            self.inited.clear()
            self.loader.readOtherConfig(data['selector'])
            return

        settings_block = getattr(self.loader.settings, blockID, {})
        if not settings_block:
            return
        old_settings = copy.deepcopy(settings_block)

        for key, value in data.items():
            updated_config_link, param_name = unpackDictPath(settings_block, key)
            if param_name in updated_config_link:
                if type(updated_config_link[param_name]) is float and type(value) is int:
                    value = float(value)
                updated_config_link[param_name] = self.map_value(blockID, param_name, value)

        changed_settings = {k: v for k, v in settings_block.items() if old_settings.get(k) != v}
        if changed_settings:
            self.loader.addToFiniUpdate(blockID)
            self.loader.onModSettingsChanged(blockID, changed_settings)
            self.logger.logDebug('onSettingsChanged: blockID: {} changed_settings: {}', blockID, changed_settings)
            if (blockID == MAIN.NAME and MAIN.DEBUG in changed_settings and
                    self.logger.set_debug(changed_settings[MAIN.DEBUG])):
                printDebuginfo()

    def onDataChanged(self, modID, blockID, varName, value, *a, **k):
        """Darkens dependent elements..."""
        if modID != MOD_NAME or blockID not in CONFIG_INTERFACE.BLOCK_IDS:
            return
        if blockID in CONFIG_INTERFACE.HANDLER_VALUES:
            values = CONFIG_INTERFACE.HANDLER_VALUES[blockID].get(varName, None)
            if values is not None:
                self.setHandlerValue(blockID, values, value)

    def setHandlerValue(self, blockID, values, value):
        get_object = self.vxSettingsApi.getDAAPIObject
        for varName in values:
            obj = get_object(blockID, varName)
            if obj is not None:
                obj.alpha = 0.4 if not value else 1.0
                obj.mouseEnabled = value
                obj.mouseChildren = value
                obj.tabEnabled = value

    def onButtonPress(self, container, blockID, varName, value):
        if container == MOD_NAME and blockID == ANOTHER.CONFIG_SELECT:
            if varName in CONFIG_INTERFACE.DONATE_BUTTONS:
                openWebBrowser(value)
            elif varName == "reload_config":
                self.vxSettingsApi.processEvent(MOD_NAME, self.apiEvents.CALLBACKS.CLOSE_WINDOW)
                self.inited.clear()
                self.loader.readOtherConfig(self.configID, reloadConfig=True)

    def genItems(self, blockID, settings_block):
        for key, value in convertDict(settings_block):
            item = self.createItem(blockID, key, value)
            if item is not None:
                yield item

    def getTemplate(self, blockID):
        """Create templates, do not change."""
        settings_block = getattr(self.loader.settings, blockID, {})
        if blockID == ANOTHER.CONFIG_SELECT:
            column1 = [
                self.createRadioButtonGroup(blockID, 'selector', self.loader.configsList, self.configID),
                self.createControl(blockID, 'reload_config', 0, 'Button'),
            ]
            column2 = [
                self.createControl(blockID, 'donate_button_ua', URLS.DONATE, 'Button'),
                self.createControl(blockID, 'discord_button', URLS.DISCORD, 'Button'),
            ]
        else:
            columns = sorted(self.genItems(blockID, settings_block), key=lambda x: x["varName"])
            middle_index = safe_int(ceil(len(columns) / 2.0))
            column1 = columns[:middle_index]
            column2 = columns[middle_index:]

        return self.createBlock(blockID, settings_block, column1, column2) if column1 or column2 else None
