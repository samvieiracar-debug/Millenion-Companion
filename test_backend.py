import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from card_images import CardImageCache
from game_data import Catalog
from save_reader import parse_save, save_crc, SIZE, CARD_OFFSET
from backend import APP_VERSION, Monitor, create_app

def fixture(dp=1000, games=3, wins=2, cards=None):
    b=bytearray(SIZE)
    struct.pack_into('<III',b,0,0x54CE29F9,0x04ABE802,SIZE)
    struct.pack_into('<q',b,0xFE8,dp)
    for i,v in [(0,games),(1,games),(13,wins),(14,wins)]:struct.pack_into('<Q',b,0x24+8*i,v)
    for i,n in ({4007:1} if cards is None else cards).items():b[CARD_OFFSET+i]=n
    struct.pack_into('<3i',b,0x1B78+8+24,3,1,100)
    struct.pack_into('<I',b,12,save_crc(b))
    return b

class MonitorTests(unittest.TestCase):
    def test_session_balance_is_visible_without_recording_a_disk_snapshot(self):
        with tempfile.TemporaryDirectory() as folder, patch('backend.time.monotonic', return_value=10):
            root = Path(folder)
            save = root / 'test-save.dat'
            save.write_bytes(fixture())
            monitor = Monitor(save, root / 'history.sqlite')
            observer = monitor.observe_booster = Mock(return_value=None)
            monitor.tick()
            before = monitor.state()

            contents = fixture(dp=800, cards={4007: 2})
            observer.return_value = parse_save(contents)
            monitor.tick()
            self.assertEqual(observer.call_count, 1)
            monitor.request_booster_check()
            monitor.tick()
            applied = monitor.state()
            self.assertEqual(applied['snapshot_id'], before['snapshot_id'])
            self.assertEqual(applied['saved_at'], before['saved_at'])
            self.assertGreater(applied['revision'], before['revision'])
            self.assertEqual(applied['data_source'], 'session')
            self.assertEqual(monitor.data()['dp'], 800)
            self.assertEqual(monitor.data()['collection']['owned']['4007'], 2)
            self.assertEqual(monitor.store.latest()['payload']['dp'], 1000)
            self.assertEqual(monitor.store.events(), [])
            monitor.tick(refresh_live=True)
            self.assertEqual(monitor.revision, applied['revision'])

            observer.return_value = None
            save.write_bytes(contents)
            monitor.tick()
            synced = monitor.state()
            self.assertGreater(synced['snapshot_id'], before['snapshot_id'])
            self.assertEqual(synced['data_source'], 'save')
            self.assertEqual(synced['data']['dp'], 800)
            self.assertEqual(len(monitor.store.events()), 1)

    def test_unreadable_disk_save_clears_the_session_balance(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            save = root / 'test-save.dat'
            save.write_bytes(fixture())
            monitor = Monitor(save, root / 'history.sqlite')
            observer = monitor.observe_booster = Mock(return_value=parse_save(fixture(dp=800)))
            monitor.tick()
            self.assertEqual(monitor.state()['data_source'], 'session')

            save.write_bytes(b'incomplete')
            monitor.tick(refresh_live=True)
            state = monitor.state()
            self.assertEqual(observer.call_count, 1)
            self.assertEqual(state['status'], 'waiting')
            self.assertEqual(state['data_source'], 'save')
            self.assertEqual(monitor.data()['dp'], 1000)

    def test_corrupt_crc_preserves_the_last_valid_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            save = root / 'test-save.dat'
            save.write_bytes(fixture())
            monitor = Monitor(save, root / 'history.sqlite')
            monitor.tick()
            damaged = fixture(dp=800)
            damaged[0xFE8] ^= 1
            save.write_bytes(damaged)
            monitor.tick()
            self.assertEqual(monitor.state()['status'], 'waiting')
            self.assertTrue(monitor.state()['data_stale'])
            self.assertEqual(monitor.data()['dp'], 1000)
            self.assertEqual(monitor.store.events(), [])
    def test_parser(self):
        data=parse_save(fixture())
        self.assertEqual(data['collection']['distinct'],1)
        self.assertEqual(data['duels']['total']['played'],3)
        self.assertEqual(data['duels']['total']['non_wins'],1)
        self.assertEqual(data['campaign'][0]['completed'],1)
        self.assertEqual(len(data['stats']),43)
        with self.assertRaises(ValueError):parse_save(b'bad')
    def test_changes_persistence_and_duplicate_prevention(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.dat';db=Path(d)/'test.db'
            p.write_bytes(fixture());m=Monitor(p,db);m.tick()
            self.assertEqual(m.state()['history_count'],0)
            p.write_bytes(fixture(dp=800,cards={4007:2,5000:1}));m.tick()
            s=m.state();e=s['events'][0]['payload'];self.assertEqual(e['cards_added'],2);self.assertIn('possible_pack',e['tags'])
            p.write_bytes(fixture(dp=1200,games=4,wins=3,cards={4007:2,5000:1}));m.tick()
            s=m.state();self.assertEqual(s['history_count'],2);self.assertIn('victory',s['events'][0]['payload']['tags'])
            m.tick();self.assertEqual(m.state()['history_count'],2)
            m=Monitor(p,db);m.tick();self.assertEqual(m.state()['history_count'],2)
            p.write_bytes(b'incomplete');m.tick();self.assertEqual(m.state()['status'],'waiting');self.assertEqual(m.state()['data']['dp'],1200)
            p.write_bytes(fixture(dp=1200,games=5,wins=3,cards={4007:2,5000:1}));m.tick();self.assertIn('non_win',m.state()['events'][0]['payload']['tags'])
    def test_browser_cache_uses_current_release_and_clears_once(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            monitor = Monitor(root / 'test.dat', root / 'test.db')
            app = create_app(monitor, port=8767)
            with TestClient(app, base_url='http://127.0.0.1:8767', client=('127.0.0.1', 50000)) as client:
                client.cookies.set('millennium_cache_8767', '0.7.13')
                client.cookies.set('millennium_pair', 'paired-device')
                updated = client.get('/')
                self.assertEqual(updated.headers['Cache-Control'], 'no-store')
                self.assertEqual(updated.headers['Clear-Site-Data'], '"cache"')
                self.assertIn(f'millennium_cache_8767={APP_VERSION}', updated.headers['Set-Cookie'])
                self.assertEqual(client.cookies.get('millennium_pair'), 'paired-device')
                asset = f'/assets/{APP_VERSION}/intro.js'
                self.assertIn(f'src="{asset}"', updated.text)
                self.assertEqual(client.get('/').text, updated.text)
                self.assertNotIn('Clear-Site-Data', client.get('/').headers)
                current = client.get(asset)
                self.assertEqual(current.status_code, 200)
                self.assertEqual(client.get(asset, headers={'If-None-Match': current.headers['ETag']}).status_code, 304)
                self.assertEqual(client.get('/assets/0.7.13/intro.js').status_code, 404)
                self.assertEqual(client.get('/api/state').headers['Cache-Control'], 'no-store')

    def test_api_websocket(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.dat';p.write_bytes(fixture())
            m=Monitor(p,Path(d)/'test.db')
            with TestClient(create_app(m),base_url='http://127.0.0.1:8767',client=('127.0.0.1', 50000)) as client:
                self.assertEqual(client.get('/').status_code,200)
                self.assertEqual(client.get('/api/stats').json()['duels']['total']['wins'],2)
                self.assertEqual(client.get('/api/collection').json()['copies'],1)
                self.assertEqual(client.get('/api/state',headers={'Host':'evil.example'}).status_code,403)
                with client.websocket_connect('/ws',headers={'Host':'127.0.0.1:8767','Origin':'http://127.0.0.1:8767'}) as ws:
                    initial = ws.receive_json()
                    self.assertEqual(initial['data']['dp'], 1000)
                    purchased = fixture(dp=800, cards={4007:2, 5000:1})
                    m.observe_booster = lambda store, save, disk, digest: (
                        None if disk == purchased else parse_save(purchased)
                    )
                    m.tick(refresh_live=True)
                    live = ws.receive_json()
                    self.assertEqual(live['snapshot_id'], initial['snapshot_id'])
                    self.assertEqual(live['data_source'], 'session')
                    self.assertEqual(live['data']['dp'], 800)
                    self.assertEqual(client.get('/api/state').json()['data_source'], 'session')
                    self.assertEqual(client.get('/api/history').json(), [])
                    p.write_bytes(purchased)
                    m.tick()
                    final = ws.receive_json()
                    self.assertEqual(final['data_source'], 'save')
                    self.assertEqual(final['data']['dp'], 800)
                self.assertEqual(client.get('/api/history').json()[0]['payload']['cards_added'],2)
                self.assertEqual([row['dp'] for row in client.get('/api/timeline').json()['items']], [1000, 800])

    def test_lan_requires_pairing_and_host_controls(self):
        with tempfile.TemporaryDirectory() as d:
            save = Path(d) / 'test.dat'
            save.write_bytes(fixture())
            app = create_app(Monitor(save, Path(d) / 'test.db'), port=8768)
            access = app.state.access
            access.address = '192.168.1.12'
            access.secret = 'test-pairing-key'
            access.server = type('Server', (), {'should_exit': False})()
            with TestClient(app, base_url='http://192.168.1.12:8768', client=('192.168.1.22', 50000)) as remote:
                self.assertEqual(remote.get('/api/state').status_code, 401)
                self.assertEqual(remote.get('/api/state', headers={'Host': '127.0.0.1'}).status_code, 403)
                self.assertEqual(remote.post('/pair', json={'secret': 'wrong'}).status_code, 403)
                self.assertEqual(remote.post('/pair', json={'secret': access.secret},
                                             headers={'Origin': 'http://foreign.test'}).status_code, 403)
                self.assertEqual(remote.post('/pair', json={'secret': access.secret}).status_code, 204)
                self.assertEqual(remote.get('/api/state').json()['data']['dp'], 1000)
                self.assertIsNone(remote.get('/api/devices').json()['url'])
                self.assertEqual(remote.post('/api/devices/toggle', json={'enabled': False}).status_code, 403)
                with remote.websocket_connect('ws://192.168.1.12:8768/ws') as ws:
                    self.assertEqual(ws.receive_json()['data']['dp'], 1000)

    def test_full_card_images_are_served_in_both_sizes_and_cached_locally(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            save = folder / 'test.dat'
            save.write_bytes(fixture())
            catalog = Catalog()
            catalog.cards = {
                4998: {'id': 4998, 'name': 'Obelisco', 'passcode': None}
            }
            app = create_app(Monitor(save, folder / 'test.db'), catalog)
            url = '/api/cards/4998/image'
            thumbnail = b'\xff\xd8\xffsmall'
            full = b'\xff\xd8\xfffull'
            with TestClient(app, base_url='http://127.0.0.1:8768', client=('127.0.0.1', 50000)) as client:
                with patch.object(CardImageCache, '_download', side_effect=[thumbnail, full]) as download:
                    self.assertEqual(client.get(url + '?size=small').content, thumbnail)
                    response = client.get(url)
                    self.assertEqual(response.content, full)
                    self.assertEqual(response.headers['Content-Type'], 'image/jpeg')
                    self.assertEqual([item.args for item in download.call_args_list],
                                     [(10000000, 'small'), (10000000, 'full')])
                    self.assertEqual(client.get('/api/cards/1/image').status_code, 404)
                    self.assertEqual(client.get(url + '?size=other').status_code, 422)
            with TestClient(app, base_url='http://127.0.0.1:8768', client=('127.0.0.1', 50000)) as client:
                with patch.object(CardImageCache, '_download', side_effect=AssertionError('cache bypassed')):
                    self.assertEqual(client.get(url + '?size=small').content, thumbnail)
                    self.assertEqual(client.get(url + '?size=full').content, full)

if __name__=='__main__':unittest.main()
