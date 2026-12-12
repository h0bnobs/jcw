"""Small, bounded cache for Cinemeta's public metadata API."""
from collections import OrderedDict
from threading import Lock
from time import monotonic
from urllib.parse import quote, urlsplit
import re

import requests

BASE_URL = 'https://v3-cinemeta.strem.io'
_cache = OrderedDict()
_lock = Lock()


def fetch(path):
    with _lock:
        entry = _cache.get(path)
        if entry and monotonic() - entry[0] < 900:
            _cache.move_to_end(path)
            return entry[1]
    response = requests.get(BASE_URL + path, timeout=(3, 8))
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict):
        raise ValueError('Invalid catalogue response')
    with _lock:
        _cache[path] = (monotonic(), data)
        _cache.move_to_end(path)
        while len(_cache) > 128:
            _cache.popitem(last=False)
    return data


def artwork(url):
    return url if isinstance(url, str) and urlsplit(url).scheme == 'https' else ''


def normalize(item):
    if not isinstance(item, dict) or not re.fullmatch(r'tt\d+', str(item.get('id', ''))):
        return None
    if not isinstance(item.get('name'), str) or not item['name'].strip():
        return None
    genres = item.get('genres') or item.get('genre') or []
    rating = str(item.get('imdbRating') or '')
    return {
        'genres': [g for g in genres if isinstance(g, str)] if isinstance(genres, list) else [],
        'rating': rating if re.fullmatch(r'(?:\d|10)(?:\.\d)?', rating) else '',
        'id': item['id'], 'name': item['name'], 'poster': artwork(item.get('poster')),
        'background': artwork(item.get('background')),
        'year': str(item.get('releaseInfo') or item.get('year') or ''),
        'description': str(item.get('description') or ''),
        'runtime': str(item.get('runtime') or ''),
    }


def catalogue(kind, query=''):
    if kind not in ('movie', 'series'):
        raise ValueError('Invalid media type')
    extra = '/search=' + quote(query, safe='') if query else ''
    data = fetch(f'/catalog/{kind}/top{extra}.json')
    items = data.get('metas')
    if not isinstance(items, list):
        raise ValueError('Invalid catalogue response')
    return [value for item in items[:100] if (value := normalize(item))][:60]


def details(kind, identifier):
    if kind not in ('movie', 'series') or not re.fullmatch(r'tt\d+', identifier):
        raise ValueError('Invalid title')
    return normalize(fetch(f'/meta/{kind}/{identifier}.json').get('meta'))


def history_poster(filename):
    """Match only the title and release year, never send a raw path to Cinemeta."""
    text = re.sub(r'[._()[\]]+', ' ', filename.rsplit('.', 1)[0]).strip()
    episode = re.search(r'\bS\d{1,2}(?:E\d+)+\b', text, re.I)
    if episode:
        text = text[:episode.start()]
    year = re.search(r'(?<=\s)(?:19|20)\d{2}\b', text)
    if year:
        text = text[:year.start()]
    elif not episode:
        return ''
    title = ' '.join(text.strip(' -').split())
    if not title:
        return ''
    for item in catalogue('series' if episode else 'movie', title):
        if re.sub(r'\W', '', item['name'].casefold()) != re.sub(r'\W', '', title.casefold()):
            continue
        if year and not episode and not item['year'].startswith(year[0]):
            continue
        return item['poster']
    return ''
