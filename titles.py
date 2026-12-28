# -*- coding: utf-8 -*-
"""Which title a show gets: the rule MyMovieScraper (metadata.mymoviescraper) has for the movies."""
import re
import unicodedata

LANGUAGES = 'pt, en, it, fr, es'
ENGLISH_SPEAKING = ('US', 'GB', 'CA', 'AU')


def languages(text):
    """The languages (ISO 639-1) of the setting."""
    return set(re.findall(r'[a-z]{2}', (text or LANGUAGES).lower()))


def readable(title):
    """In Latin letters, or without letters at all ("1899")."""
    letters = [c for c in title if c.isalpha()]
    return not letters or any('LATIN' in unicodedata.name(c, '') for c in letters)


def english(show):
    """The English title of a TMDb show asked for in English with its alternative_titles; '' when TMDb did not answer.
    Without an English translation TMDb gives the original title, which can be in another alphabet."""
    title = show.get('name') or ''
    if title and readable(title):
        return title
    others = (show.get('alternative_titles') or {}).get('results') or []
    for country in ENGLISH_SPEAKING:
        for other in others:
            if other.get('iso_3166_1') == country and other.get('title') and readable(other['title']):
                return other['title']
    return title
