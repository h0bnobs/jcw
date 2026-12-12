import base64
import re
from urllib.parse import unquote


def is_video_file(filename: str) -> bool:
    return filename.lower().rsplit(".", 1)[-1] in {"mp4", "mkv", "avi", "mov", "wmv", "flv"}


def info_hash(magnet):
    match = re.search(r'urn:btih:([a-f0-9]{40}|[a-z2-7]{32})\b', unquote(magnet), re.I)
    if not match:
        return None
    value = match[1]
    if len(value) == 32:
        return base64.b32decode(value.upper()).hex()
    return value.lower()


_METADATA = re.compile(
    r'\b(?:\d{3,4}[pi]|4K|UHD|WEB[ -]?(?:Rip|DL)|Blu[ -]?Ray|BDRip|BRRip|'
    r'DVD(?:Rip)?|HDTV|REMUX|[xh] ?26[45]|HEVC|AV1|AAC|DDP?\d|HDR10?|HDR)\b', re.I)


def display_title(name):
    text = re.sub(r'[._\[\]()]+', ' ', name)
    text = ' '.join(text.split())
    marker = _METADATA.search(text)
    if not marker:
        return text or name
    title = text[:marker.start()].rstrip(' -')
    keep = re.findall(r'\b(?:19\d\d|20\d\d|\d{3,4}[pi]|4K|S\d{1,2}(?:E\d+)*|E\d+)\b',
                      text[marker.start():], re.I)
    return ' '.join([title, *keep]) if title else name
