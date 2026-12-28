# -*- coding: utf-8 -*-
"""Kodi's own TMDb TV show scraper (metadata.tvshows.themoviedb.org.python) with another rule for the title of the show:
the original one for the shows made in the chosen languages, the English one for all the others, with the article at the end. Everything else is done by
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


def _plain_title(show):
    """The title of the rule, as TMDb has it; '' when TMDb does not say enough."""
    made_in = show.get('original_language')
    if not made_in:
        return ''
    if made_in in _languages():
        return show.get('original_name') or ''
    name = show.get('name') or ''
    if settings.getSourceSettings()['LANG_DETAILS'] == 'en-US' and titles.readable(name) and name != show.get('original_name'):
        return name  # it is already the English one
    return titles.english(api_utils.load_info(tmdb.SHOW_URL.format(show['id']), default={}, params=dict(
        tmdb.TMDB_PARAMS, language='en-US', append_to_response='alternative_titles')))


def _title(show):
    """The title of the rule with the article at the end; a show without an English title keeps the original one, in its language."""
    title = _plain_title(show)
    return titles.plain(titles.article_last(title, show['original_language'] if title == show.get('original_name') else 'en')) if title else ''


def _set_up():
    """Once for each interpreter: Kodi keeps it for the next calls."""
    if getattr(actions, 'my_rule', False):
        return
    source_settings, add_main_show_info, get_episode_list = settings.getSourceSettings, data_utils.add_main_show_info, actions.get_episode_list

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
            return add_main_show_info(list_item, dict(show_info, name=title, original_name=titles.plain(show_info.get('original_name'))), full_info=True)
        finally:
            data_utils.SOURCE_SETTINGS = kept

    def episode_list(show_ids):
        """A show that TMDb does not have, only TheTVDB, has no list; BASE stops with an error, at each start of Kodi."""
        try:
            get_episode_list(show_ids)
        except RuntimeError as exc:
            if 'No TMDb TV show id found' not in str(exc):
                raise
            xbmc.log('[metadata.mytvscraper] TMDb does not have the show {0}: no episode list'.format(show_ids), xbmc.LOGWARNING)

    settings.getSourceSettings = get_source_settings
    actions.get_episode_list = episode_list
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
