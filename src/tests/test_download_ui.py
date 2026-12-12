import os
from unittest.mock import patch

from flaskd import app as web
from src.qbt import find_torrents as search
from src.qbt.download_history import record_completion
from src.qbt.release import display_title


MAGNET = 'magnet:?xt=urn:btih:' + 'A' * 40


def test_variants_share_page_and_keep_best_seeded_copy():
    def results(query, page):
        assert page == 3
        if query == "Grey's":
            return [{'magnet': MAGNET, 'seeders': 2}, {'detail_url': 'example', 'seeders': 5}]
        return [{'magnet': MAGNET.lower() + '&dn=test', 'seeders': 8},
                {'detail_url': 'example', 'seeders': 1}]

    with patch.object(search, '_get_torrents_tpb', results), \
            patch.object(search, '_get_torrents_1337x', return_value=[]) as provider:
        assert [r['seeders'] for r in search.get_torrents('Grey’s', 3)] == [8, 5]
        assert {c.args for c in provider.call_args_list} == {("Grey's", 3), ('Greys', 3)}
        provider.reset_mock()
        search.get_torrents('Greys', 3)
        provider.assert_called_once_with('Greys', 3)


def test_titles():
    assert display_title('Dune.Part.Two.2024.2160p.WEB-DL.DDP5.1') == 'Dune Part Two 2024 2160p'
    assert display_title('Dune (2021) [1080p] [WEBRip]') == 'Dune 2021 1080p'
    assert display_title('Show.S02E01.BluRay.720p.x264') == 'Show S02E01 720p'


def test_queue_and_history(tmp_path, monkeypatch):
    monkeypatch.setitem(web.app.config, 'DOWNLOAD_DIR', str(tmp_path))
    monkeypatch.setitem(web.app.config, 'VPN_BYPASS', True)
    monkeypatch.setattr(web, '_cleanup_worker_started', True)
    monkeypatch.setattr(web, 'download_count', None)
    states = ['downloading', 'forcedDL', 'pausedDL', 'stalledDL', 'uploading', 'queuedDL']
    monkeypatch.setattr(web, 'get_active_downloads', lambda: [{'state': s} for s in states])
    client = web.app.test_client()
    with patch.object(web, 'qbit_available', return_value=True), \
            patch.object(web, 'download_torrent', return_value={'ok': True}):
        response = client.post('/download-torrent', data={'magnet': MAGNET},
                               environ_base={'REMOTE_ADDR': '100.64.1.2'})
        assert response.json == {'ok': True}
        assert client.post('/download-magnet', data={'magnet': 'bad'}).status_code == 400
    old = tmp_path / 'older.mkv'
    old.touch()
    os.utime(old, (200, 200))
    new = tmp_path / 'newer.mkv'
    new.touch()
    os.utime(new, (100, 100))
    record_completion(str(tmp_path), {'hash': 'a' * 40, 'content_path': str(new), 'completion_on': 300})
    page = client.get('/download-history').text
    assert page.index('newer.mkv') < page.index('100.64.1.2') < page.index('older.mkv')
    assert 'Requested by Unknown' in page
    assert 'id="download-count">2</span>' in page
