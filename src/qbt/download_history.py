import os
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from .release import info_hash, is_video_file
from .tv_organizer import torrent_video_files


def _database(directory):
    return Path(directory) / '.jcw-history.sqlite3'


def record_request(directory, magnet, address):
    key = info_hash(magnet)
    if not key:
        return
    with closing(sqlite3.connect(_database(directory))) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS requests (hash TEXT PRIMARY KEY, ip TEXT)')
        db.execute('INSERT OR REPLACE INTO requests VALUES (?, ?)', (key, address))


def record_completion(directory, torrent):
    if not directory:
        return
    files = torrent_video_files(torrent, directory)
    if not files:
        return
    with closing(sqlite3.connect(_database(directory))) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, completed REAL, ip TEXT)')
        db.execute('CREATE TABLE IF NOT EXISTS requests (hash TEXT PRIMARY KEY, ip TEXT)')
        key = torrent['hash'].lower()
        for file in files:
            completed = torrent.get('completion_on', 0)
            db.execute('''INSERT OR REPLACE INTO files VALUES
                          (?, ?, (SELECT ip FROM requests WHERE hash = ?))''',
                       (os.path.relpath(file, os.path.realpath(directory)),
                        completed if completed > 0 else os.stat(file).st_mtime, key))


def get_all_completed_downloads(download_dir: str = None) -> list:
    """
    Retrieve all completed downloads from the specified download directory.
    :param download_dir: Path to the directory containing completed downloads. If None, returns an empty list.
    :return: List of completed downloads with relevant details.
    """
    if not download_dir:
        return []
    metadata = {}
    if _database(download_dir).exists():
        with closing(sqlite3.connect(_database(download_dir))) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='files'").fetchone():
                metadata = {path: (completed, ip) for path, completed, ip in
                            db.execute('SELECT path, completed, ip FROM files')}
    downloads = []
    for root, _, files in os.walk(download_dir):
        for name in files:
            if not is_video_file(name):
                continue
            file = Path(root) / name
            path = str(file.relative_to(download_dir))
            try:
                completed, ip = metadata.get(path) or (file.stat().st_mtime, None)
            except FileNotFoundError:
                continue
            downloads.append(dict(path=path, completed=datetime.fromtimestamp(completed), ip=ip))
    return sorted(downloads, key=lambda item: item['completed'], reverse=True)
