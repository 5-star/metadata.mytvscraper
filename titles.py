# -*- coding: utf-8 -*-
"""Which title a show gets: the rule MyMovieScraper (metadata.mymoviescraper) has for the movies."""
import re
import unicodedata

LANGUAGES = 'pt, en, it, fr, es'
ENGLISH_SPEAKING = ('US', 'GB', 'CA', 'AU')
SYMBOLS = (('\u2665', 'Heart'), ('\u2764', 'Heart'), ('\u00b3', '3'))  # hearts, superscript three
# the articles that go to the end, by the language of the title: "Strada, La", but "La La Land" and "A bout de souffle"
ARTICLES = {'en': 'The|An|A', 'fr': 'Les|Le|La', 'it': 'Le|La', 'es': 'La', 'pt': 'A'}


def languages(text):
    """The languages (ISO 639-1) of the setting."""
    return set(re.findall(r'[a-z]{2}', (text or LANGUAGES).lower()))


def readable(title):
    """In Latin letters, or without letters at all ("1899")."""
    letters = [c for c in title if c.isalpha()]
    return not letters or any('LATIN' in unicodedata.name(c, '') for c in letters)


def plain(title):
    """Symbols that cannot be typed in a search: "I \u2665 Huckabees" -> "I Heart Huckabees", "Alien\u00b3" -> "Alien 3"."""
    for symbol, text in SYMBOLS:
        title = re.sub(r'(?<=[^\W\d_])(?={0})|(?<={0})(?=\w)'.format(symbol), ' ', title or '').replace(symbol, text)
    return title.replace('\ufe0f', '')


def article_last(title, language):
    """"The Leopard" -> "Leopard, The"; language is the one the title is in."""
    found = re.match(r'({0})\s+(?!\1\b)(\S.*)$'.format(ARTICLES[language]), title) if language in ARTICLES else None
    if not found:
        return title
    article, rest = found.groups()
    return '{0}, {1}'.format(rest[0].upper() + rest[1:], article)


def _letters(title):
    """To compare: "Pusher II" is "Pusher 2"."""
    title = re.sub(r'\bi{2,3}\b', lambda found: str(len(found.group(0))), title.casefold())
    return re.sub(r'[\W_]+', '', title)


def _agreed(title, others):
    """TMDb gives the original title when nobody wrote the English one, as if it were the same in English. It is another one
    when two English-speaking countries have the same alternative title: with only one, "Metropolis" would be "Metro Police"."""
    countries, first = {}, {}
    for country in ENGLISH_SPEAKING:
        for other in others:
            name = other.get('title') or ''
            if other.get('iso_3166_1') == country and not other.get('type') and readable(name) \
                    and not _letters(name).startswith(_letters(title)):
                countries.setdefault(_letters(name), set()).add(country)
                first.setdefault(_letters(name), name)
    return next((first[name] for name in countries if len(countries[name]) > 1), title)


def english(show):
    """The English title of a TMDb show asked for in English with its alternative_titles; '' when TMDb did not answer.
    Without an English translation TMDb gives the original title, which can be in another alphabet."""
    title = show.get('name') or ''
    others = (show.get('alternative_titles') or {}).get('results') or []
    if title and readable(title):
        return _agreed(title, others) if title == show.get('original_name') else title
    for country in ENGLISH_SPEAKING:
        for other in others:
            if other.get('iso_3166_1') == country and other.get('title') and readable(other['title']):
                return other['title']
    return title
