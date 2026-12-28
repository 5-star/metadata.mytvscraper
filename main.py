# -*- coding: utf-8 -*-
"""Kodi's own TMDb TV show scraper (metadata.tvshows.themoviedb.org.python) with another rule for the title of the show:
the original one for the shows made in the chosen languages, the English one for all the others. Everything else is done by
that add-on, with its own settings: the ones here are only the languages."""
import json
import os
import sys
from urllib.parse import parse_qsl

import xbmc
import xbmcaddon

BASE = 'metadata.tvshows.themoviedb.org.python'
for _folder in (xbmcaddon.Addon(BASE).getAddonInfo('path'), os.path.dirname(os.path.abspath(__file__))):
    if _folder not in sys.path:
        sys.path.insert(0, _folder)

import titles  # noqa: E402
from libs import settings  # noqa: E402

settings.Addon = lambda: xbmcaddon.Addon(BASE)  # its settings, not the ones here; the next ones read them when imported
from libs import actions, api_utils, data_utils, tmdb  # noqa: E402
from libs.debugger import debug_exception  # noqa: E402

# what BASE only reads from the settings of the source, which here are the ones of this add-on
ONLY_IN_SOURCE = {'CATLANDSCAPE': 'cat_landscape', 'CATKEYART': 'cat_keyart', 'STUDIOCOUNTRY': 'studio_country'}


def _languages():
    """The ones of the source, or else of the add-on."""
    own = json.loads(dict(parse_qsl(sys.argv[2].lstrip('?'))).get('pathSettings') or '{}')
    return titles.languages(own.get('original_languages') or xbmcaddon.Addon().getSetting('original_languages'))


def _title(show):
    """The title of the rule; '' when TMDb does not say enough."""
    made_in = show.get('original_language')
    if not made_in:
        return ''
    if made_in in _languages():
        return show.get('original_name') or ''
    if settings.getSourceSettings()['LANG_DETAILS'] == 'en-US' and titles.readable(show.get('name') or ''):
        return show.get('name') or ''  # it is already the English one
    return titles.english(api_utils.load_info(tmdb.SHOW_URL.format(show['id']), default={}, params=dict(
        tmdb.TMDB_PARAMS, language='en-US', append_to_response='alternative_titles')))


def _set_up():
    """Once for each interpreter: Kodi keeps it for the next calls."""
    if getattr(actions, 'my_rule', False):
        return
    source_settings, add_main_show_info = settings.getSourceSettings, data_utils.add_main_show_info

    def get_source_settings():
        found, addon = source_settings(), xbmcaddon.Addon(BASE)
        for name, setting in ONLY_IN_SOURCE.items():
            found[name] = addon.getSettingBool(setting)
        return found

    def with_title(list_item, show_info, full_info=True):
        title = _title(show_info) if full_info else ''
        if not title:
            return add_main_show_info(list_item, show_info, full_info=full_info)
        kept = data_utils.SOURCE_SETTINGS
        data_utils.SOURCE_SETTINGS = dict(kept, KEEPTITLE=False)
        try:
            return add_main_show_info(list_item, dict(show_info, name=title), full_info=True)
        finally:
            data_utils.SOURCE_SETTINGS = kept

    settings.getSourceSettings = get_source_settings
    data_utils.add_main_show_info = with_title
    actions.my_rule = True


if __name__ == '__main__':
    with debug_exception():
        try:
            _set_up()
        except AttributeError as exc:  # a later version of BASE that is made another way: its own titles
            xbmc.log('[metadata.mytvscraper] {0} has changed, the titles are its own: {1}'.format(BASE, exc), xbmc.LOGWARNING)
        data_utils.SOURCE_SETTINGS = settings.getSourceSettings()  # as they are now
        actions.HANDLE = int(sys.argv[1])
        actions.router(sys.argv[2][1:])
