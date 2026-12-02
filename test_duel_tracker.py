import os
import json
import struct
import tempfile
import unittest
from dataclasses import replace
from base64 import b64encode
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from backend import Monitor, create_app
from duel_tracker import BOARD_FRAME_SIZE, BOARD_ZONES, HIGHLIGHT_SIZE, RecognitionUnavailable, WindowsRecognition, parse_region
from game_duel import GameDuelSample
from save_reader import save_crc
from test_backend import fixture
from test_catalog_inventory import catalog_fixture
from test_duelist_gallery import gallery_catalog


API = '/api/duel-tracker'
HEADER = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'
STUB_PNG = b64encode(HEADER + struct.pack('>II', 64, 32) + b'\x00' * 9).decode('ascii')


def board_image(size=BOARD_FRAME_SIZE, image_format='JPEG'):
    with BytesIO() as output, Image.new('RGB', size, (15, 50, 55)) as image:
        image.save(output, image_format)
        return b64encode(output.getvalue()).decode('ascii')


def title_image(text, size=HIGHLIGHT_SIZE):
    with BytesIO() as output, Image.new('RGB', size, (18, 21, 25)) as image:
        ImageDraw.Draw(image).text((3, 3), text, fill=(245, 212, 65), font_size=22)
        image.save(output, 'PNG')
        return b64encode(output.getvalue()).decode('ascii')


class TrackerRoutesTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.save = self.root / 'fixture.dat'
        self.save.write_bytes(fixture())
        self.monitor = Monitor(self.save, self.root / 'history.db')
        self.monitor.tick()
        self.catalog = gallery_catalog()
        self.catalog.cards = catalog_fixture().cards
        self.app = create_app(self.monitor, self.catalog)
        self.tracker = self.app.state.duel_tracker
        self.tracker.recognize = self.recognize
        self.tracker.clock = lambda: self.stamp
        self.stamp = 100
        self.output = None
        self.profile = self.monitor.store.profile
        self.client = TestClient(self.app, base_url='http://127.0.0.1:8768', client=('127.0.0.1', 50000))
        self.addCleanup(self.client.close)

    def recognize(self, regions, language):
        if self.output is None:
            raise RecognitionUnavailable()
        return self.output.copy()

    def start(self, **settings):
        data = {'profile': self.profile, 'mode': 'campaign_normal', **settings}
        reply = self.client.post(API + '/start', json=data)
        self.assertEqual(reply.status_code, 200, reply.text)
        return {'session_id': reply.json()['session_id'], 'profile': self.profile}

    def frame(self, session, **fields):
        self.output = fields
        regions = {key: STUB_PNG for key in {'player_lp', 'opponent_lp'} | fields.keys()}
        reply = self.client.post(API + '/observe', json={**session, 'regions': regions})
        self.assertEqual(reply.status_code, 200, reply.text)
        return reply.json()

    def preferences(self, sharing, gallery):
        reply = self.client.put(API + '/preferences', json={'profile': self.profile, 'share_live': sharing, 'gallery': gallery})
        self.assertEqual(reply.status_code, 200, reply.text)

    def start_native_board(self):
        self.catalog.game_dir = self.root
        self.tracker.game_reader = lambda *args: GameDuelSample(8000, 6200, 2, 'player', 'challenge', 17)
        with patch.object(self.tracker, 'watch_game', return_value=None):
            reply = self.client.post(API + '/game-track', json={'profile': self.profile, 'enabled': True})
        self.assertEqual(reply.status_code, 200, reply.text)
        self.tracker.poll_game()
        state = self.client.get(API + '/state').json()
        return {'session_id': state['session_id'], 'profile': self.profile}

    def test_native_duel_state_does_not_need_window_capture(self):
        self.catalog.game_dir = self.root
        self.tracker.campaign_duels[79] = [(5, 2, self.catalog.campaign[5][2])]
        sample = GameDuelSample(8000, 8000, 2, 'player', 'campaign', 17,
                                campaign_duel_id=79, player_avatar_id=42)
        self.tracker.game_reader = lambda *args: sample
        with patch.object(self.tracker, 'watch_game', return_value=None):
            wait = self.client.post(API + '/game-track', json={'profile': self.profile, 'enabled': True})
        self.assertEqual(wait.status_code, 200, wait.text)
        self.assertTrue(wait.json()['game_tracking'])
        self.tracker.poll_game()
        state = self.client.get(API + '/state').json()
        self.assertEqual((state['status'], state['source'], state['turn']), ('live', 'game_native', 2))
        self.assertEqual((state['mode'], state['opponent_id']), ('campaign_reverse', 17))
        self.assertFalse(state['scan_enabled'])
        self.assertTrue(state['game_tracking'])

        sample = replace(sample, player_lp=6500, turn=3, turn_owner='opponent')
        self.tracker.poll_game()
        changed = self.client.get(API + '/state').json()
        self.assertEqual((changed['player_lp'], changed['turn_owner']), (6500, 'opponent'))
        self.assertEqual(changed['events'][-3]['delta'], -1500)
        self.assertEqual(changed['events'][-3]['source'], 'game_native')
        self.assertEqual(changed['events'][-3]['turn'], 3)
        self.assertEqual(changed['events'][-3]['lp'], {'player': 6500, 'opponent': 8000})

        sample = replace(sample, turn=1)
        self.tracker.poll_game()
        ended = self.client.get(API + '/state').json()
        self.assertEqual((ended['status'], ended['reason']), ('paused', 'source_ended'))
        self.assertTrue(ended['game_tracking'])
        finished = self.client.post(API + '/finish', json={'profile': self.profile,
                                    'session_id': state['session_id'], 'result': 'win'}).json()
        self.assertEqual(finished['live_source'], 'game_native')
        self.assertEqual(finished['last_observed']['turn'], 3)

    def test_native_attribution_keeps_frozen_composition_and_watches_the_next_duel(self):
        self.catalog.game_dir = self.root
        deck = {'slot': 3, 'name': 'Deck nativo', 'main': [4100, 4104], 'extra': [4102], 'side': []}
        sample = GameDuelSample(8000, 8000, 2, 'player', 'challenge', 17,
                                player_deck_slot=3, player_deck=deck)
        self.tracker.game_reader = lambda *args: sample
        with patch.object(self.tracker, 'watch_game', return_value=None):
            self.client.post(API + '/game-track', json={'profile': self.profile, 'enabled': True}).raise_for_status()
        self.tracker.poll_game()
        state = self.client.get(API + '/state').json()
        self.assertEqual((state['deck_key'], state['deck_name'], state['deck_source']),
                         ('game-3', deck['name'], 'game_native'))
        first = self.client.post(API + '/finish', json={'profile': self.profile,
                                 'session_id': state['session_id'], 'result': 'win'}).json()
        self.assertEqual(first['deck_composition']['main'], [4100, 4104])
        self.tracker.poll_game()
        self.assertEqual(self.client.get(API + '/state').json()['status'], 'idle')
        self.assertTrue(self.client.get(API + '/state').json()['game_tracking'])
        sample = replace(sample, turn=1, player_deck={**deck, 'main': [4103]})
        self.tracker.poll_game()
        state = self.client.get(API + '/state').json()
        second = self.client.post(API + '/finish', json={'profile': self.profile,
                                  'session_id': state['session_id'], 'result': 'loss'}).json()
        self.assertEqual(second['deck_composition']['main'], [4103])
        self.assertNotEqual(first['deck_version'], second['deck_version'])
        self.assertEqual(len(self.tracker.statistics_for(self.profile)['by_deck']), 2)

    def test_native_story_only_binds_when_campaign_side_is_known(self):
        self.tracker.campaign_duels[79] = [(5, 2, self.catalog.campaign[5][2])]
        sample = GameDuelSample(8000, 8000, 1, 'player', 'campaign', 17,
                                campaign_duel_id=79, player_avatar_id=42, story_deck=True)
        bound = self.tracker.game_context(sample)
        self.assertEqual(bound['deck_key'], f"story-{self.catalog.campaign[5][2]['opponent_deck_id']}")
        self.assertEqual(bound['deck_source'], 'game_native')
        unknown = self.tracker.game_context(replace(sample, player_avatar_id=None))
        self.assertEqual((unknown['deck_key'], unknown['deck_version']), (None, None))
        custom = replace(sample, story_deck=False, player_avatar_id=99, player_deck_slot=1,
                         player_deck={'slot': 1, 'name': 'Personalizado', 'owner_id': 99,
                                      'main': [4100], 'extra': [], 'side': []})
        self.assertEqual(self.tracker.game_context(custom)['mode'], 'campaign_reverse')
        self.assertEqual(self.tracker.game_context(replace(custom, player_avatar_id=98))['mode'], 'campaign')

    def test_visible_board_stabilizes_expires_and_records_only_changes(self):
        session = self.start_native_board()
        tracker_state = self.client.get(API + '/state').json()
        self.assertIsNone(tracker_state['board_status'])
        self.assertIsNone(tracker_state['zones'])
        body = {**session, 'frame': board_image()}
        board = {zone: ['empty'] * count for zone, count in BOARD_ZONES.items()}

        def observe():
            reply = self.client.post(API + '/observe-board', json=body)
            self.assertEqual(reply.status_code, 200, reply.text)
            return reply.json()

        with patch('duel_tracker.read_board_details', return_value=(board, {})) as detector:
            pending = observe()
            self.assertEqual(pending['board_status'], 'visible')
            self.assertEqual(pending['zones']['opponent_spells'], [None] * 5)
            clear = observe()
            self.assertEqual(clear['zones'], board)
            self.assertFalse(any(event['kind'] == 'zone_change' for event in clear['events']))

            board['opponent_spells'][1] = 'face_down'
            self.assertIsNone(observe()['zones']['opponent_spells'][1])
            placed = observe()
            self.assertEqual(placed['zones']['opponent_spells'][1], 'face_down')
            event = placed['public_events'][-1]
            self.assertEqual({key: value for key, value in event.items() if key != 'at'}, {
                'kind': 'zone_change', 'source': 'board_vision', 'zone': 'opponent_spells', 'slot': 2,
                'value': 'face_down', 'previous': 'empty', 'turn': 2, 'turn_owner': 'player',
                'lp': {'player': 8000, 'opponent': 6200},
            })

            board['opponent_spells'][1] = None
            ambiguous = observe()
            self.assertIsNone(ambiguous['zones']['opponent_spells'][1])
            self.assertEqual(ambiguous['public_events'][-1], event)
            board['opponent_spells'][1] = 'face_down'
            observe()
            recovered = observe()
            self.assertEqual(recovered['public_events'][-1], event)
            self.assertEqual(recovered['zones']['opponent_spells'][1], 'face_down')

            board['opponent_spells'][1] = 'face_up'
            observe()
            observe()
            board['opponent_spells'][1] = 'empty'
            observe()
            observe()
            detector.return_value = None
            absent = observe()
            self.assertEqual(absent['board_status'], 'out_of_view')
            self.assertIsNone(absent['zones'])
            self.stamp += 4.1
            expired = self.client.get(API + '/state').json()
            self.assertIsNone(expired['board_status'])
            self.assertIsNone(expired['zones'])
            self.assertEqual((expired['player_lp'], expired['opponent_lp']), (8000, 6200))
            self.assertEqual(self.tracker.active.last_sample_at, 100)

        finished = self.client.post(API + '/finish', json={**session, 'result': 'draw'}).json()
        self.assertEqual([event['value'] for event in finished['events'] if event['kind'] == 'zone_change'],
                         ['face_down', 'face_up', 'empty'])
        self.assertNotIn('frame', finished)

    def test_positions_are_stabilized_and_camera_gap_does_not_invent_a_removal(self):
        session = self.start_native_board()
        body = {**session, 'frame': board_image()}
        board = {zone: ['empty'] * count for zone, count in BOARD_ZONES.items()}
        positions = {zone: [None] * count for zone, count in BOARD_ZONES.items()}
        with patch('duel_tracker.read_board_details', return_value=(board, positions)) as detector:
            def observe():
                response = self.client.post(API + '/observe-board', json=body)
                response.raise_for_status()
                return response.json()['events']

            observe()
            observe()
            board['player_monsters'][2] = 'face_up'
            positions['player_monsters'][2] = 'attack'
            observe()
            self.assertEqual(observe()[-1]['position'], 'attack')
            positions['player_monsters'][2] = 'defense'
            observe()
            events = observe()
            self.assertEqual((events[-1]['kind'], events[-1]['position']), ('position_change', 'defense'))

            detector.return_value = None
            self.assertEqual(observe(), events)
            detector.return_value = board, positions
            board['player_monsters'][2] = 'empty'
            positions['player_monsters'][2] = None
            observe()
            self.assertEqual(observe(), events)

    def test_highlight_requires_stability_and_never_invents_a_move_or_shares_a_name(self):
        session = self.start_native_board()
        body = {**session, 'highlight': title_image('Teia')}
        self.output = {'revealed_card': 'Teia', 'raw_title': 'Teia'}
        with patch.object(self.tracker, 'recognize', wraps=self.recognize) as reader:
            def observe(values=body):
                reply = self.client.post(API + '/observe-highlight', json=values)
                reply.raise_for_status()
                return reply.json()

            observe()
            reader.assert_not_called()
            state = observe()
            event = state['events'][-1]
            self.assertEqual((event['kind'], event['value']['id'], event['source'], event['turn']),
                             ('revealed_card', 4102, 'card_panel', 2))
            self.assertNotIn(event, state['public_events'])
            self.assertEqual(observe()['events'][-1], event)
            self.assertEqual(reader.call_count, 1)
            self.output = {'revealed_card': 'Dragão Alfa', 'raw_title': 'Dragão Alfa'}
            ambiguous = {**body, 'highlight': title_image('Dragao Alfa')}
            observe(ambiguous)
            self.assertEqual(observe(ambiguous)['events'][-1], event)
            self.assertEqual(reader.call_count, 2)
        invalid = self.client.post(API + '/observe-highlight', json={**body, 'highlight': title_image('Teia', (100, 30))})
        self.assertEqual(invalid.status_code, 422)

    def test_board_upload_is_limited_native_only_and_local_only(self):
        frame = board_image()
        manual = self.start()
        with patch('duel_tracker.read_board_details') as detector:
            reply = self.client.post(API + '/observe-board', json={**manual, 'frame': frame})
            self.assertEqual(reply.status_code, 409)
            detector.assert_not_called()
        self.client.post(API + '/discard', json=manual)
        session = self.start_native_board()
        body = {**session, 'frame': frame}
        with patch('duel_tracker.read_board_details') as detector:
            for invalid, expected in (
                ('!' * 44, 422), (board_image((40, 40)), 422),
                (board_image(image_format='PNG'), 422), ('a' * 402_000, 413),
            ):
                reply = self.client.post(API + '/observe-board', json={**session, 'frame': invalid})
                self.assertEqual(reply.status_code, expected, reply.text)
                self.assertNotIn(invalid, reply.text)
            detector.assert_not_called()

        access = self.app.state.access
        access.address = '192.168.1.12'
        access.secret = 'fixture-pairing-token'
        access.server = SimpleNamespace(should_exit=False)
        with TestClient(self.app, base_url='http://192.168.1.12:8768', client=('192.168.1.22', 50000)) as remote:
            self.assertEqual(remote.post('/pair', json={'secret': access.secret}).status_code, 204)
            with patch('duel_tracker.read_board_details') as detector:
                self.assertEqual(remote.post(API + '/observe-board', json=body).status_code, 403)
                detector.assert_not_called()
            self.assertEqual(remote.get(API + '/state').json(), {'status': 'idle'})
            board = {zone: ['occupied'] * count for zone, count in BOARD_ZONES.items()}
            with patch('duel_tracker.read_board_details', return_value=(board, {})):
                self.client.post(API + '/observe-board', json=body)
                self.client.post(API + '/observe-board', json=body)
            self.preferences(True, False)
            shared = remote.get(API + '/state').json()
            self.assertEqual(shared['zones'], board)
            self.assertEqual(shared['public_events'][-1]['source'], 'board_vision')
            self.assertTrue({'frame', 'profile', 'session_id', 'events'}.isdisjoint(shared))

    def test_board_frame_arriving_after_pause_is_ignored(self):
        session = self.start_native_board()

        def pause_mid_frame(_frame):
            self.tracker.pause(SimpleNamespace(**session, reason='manual'))
            return {zone: ['occupied'] * count for zone, count in BOARD_ZONES.items()}, {}

        with patch('duel_tracker.read_board_details', side_effect=pause_mid_frame):
            reply = self.client.post(API + '/observe-board', json={**session, 'frame': board_image()})
        self.assertEqual(reply.status_code, 200, reply.text)
        state = reply.json()
        self.assertEqual(state['status'], 'paused')
        self.assertIsNone(state['board_status'])
        self.assertIsNone(state['zones'])
        self.assertFalse(any(event['kind'] == 'zone_change' for event in state['events']))

    def test_ambiguous_text_decays_repeated_readings_resume_and_confirm(self):
        session = self.start(series=5, slot=2, deck='story')
        initial = {'player_lp': 'LP 8.000', 'opponent_lp': '8,000', 'turn': 'Turno 1'}
        self.assertEqual(self.frame(session, **initial)['status'], 'waiting')
        live = self.frame(session, **initial)
        self.assertEqual((live['status'], live['player_lp'], live['opponent_lp'], live['turn']), ('live', 8000, 8000, 1))
        self.assertEqual((live['opponent_id'], live['character_id']), (42, 17))
        unclear = {**initial, 'opponent_lp': '6.5OO', 'result': 'Victory chance'}
        self.stamp += 7
        signal = self.frame(session, **unclear)
        self.assertEqual((signal['status'], signal['opponent_lp'], signal['detected_result']), ('paused', None, None))
        active = {**initial, 'opponent_lp': '6.500', 'turn': 'Turno 2'}
        self.frame(session, **active)
        live = self.frame(session, **active)
        self.assertEqual((live['status'], live['opponent_lp'], live['turn']), ('live', 6500, 2))
        self.assertEqual([event['delta'] for event in live['events'] if 'delta' in event], [-1500])
        self.stamp += 10
        stalled = self.client.get(API + '/state').json()
        self.assertEqual((stalled['status'], stalled['reason'], stalled['player_lp']), ('paused', 'no_signal', None))
        self.assertEqual(self.client.post(API + '/pause', json={**session, 'reason': 'source_ended'}).json()['reason'], 'source_ended')
        self.assertEqual(self.client.post(API + '/resume', json=session).json()['status'], 'paused')
        result_frame = {**active, 'result': 'Vitória!'}
        self.assertIsNone(self.frame(session, **result_frame)['detected_result'])
        self.assertEqual(self.frame(session, **result_frame)['status'], 'review')
        self.assertEqual(self.client.get(API + '/journal').json()['items'], [])
        receipt = self.client.post(API + '/finish', json={**session, 'result': 'win'}).json()
        self.assertEqual(receipt['result_source'], 'ocr_confirmed')
        self.assertIsNone(receipt['damage_dealt'])
        self.assertEqual(receipt['deck_composition']['main'], [4100] * 40)
        self.assertEqual(self.client.post(API + '/finish', json={**session, 'result': 'win'}).json(), receipt)
        self.assertEqual(self.client.post(API + '/finish', json={**session, 'result': 'loss'}).status_code, 409)
        self.assertEqual(self.client.get(API + '/journal').json()['items'], [receipt])

    def test_manual_mode_is_local_and_clears_when_capture_resumes(self):
        self.assertFalse(self.client.get(API + '/state').json()['manual_mode'])
        session = self.start(capture=False)
        manual = self.client.get(API + '/state').json()
        self.assertEqual((manual['manual_mode'], manual['status'], manual['reason'], manual['scan_enabled']),
                         (True, 'paused', 'manual', False))
        self.preferences(sharing=True, gallery=False)
        self.assertNotIn('manual_mode', self.tracker.state(local=False))
        resumed = self.client.post(API + '/resume', json=session).json()
        self.assertEqual((resumed['manual_mode'], resumed['status'], resumed['reason'], resumed['scan_enabled']),
                         (False, 'waiting', None, True))
        paused = self.client.post(API + '/pause', json=session).json()
        self.assertEqual((paused['manual_mode'], paused['reason']), (False, 'manual'))

    def test_unreadable_initial_hud_differs_from_no_signal_and_recovers(self):
        session = self.start()
        for _ in range(2):
            pending = self.frame(session, player_lp='8000', opponent_lp='LP 8OOO')
            self.assertEqual((pending['status'], pending['reason']), ('waiting', None))
        unreadable = self.frame(session, player_lp='8000', opponent_lp='LP 8OOO')
        self.assertEqual((unreadable['status'], unreadable['reason'], unreadable['scan_enabled']),
                         ('waiting', 'hud_unreadable', True))
        self.assertEqual((unreadable['player_lp'], unreadable['opponent_lp']), (8000, None))
        self.stamp += 10
        stalled = self.client.get(API + '/state').json()
        self.assertEqual((stalled['status'], stalled['reason'], stalled['scan_enabled']), ('paused', 'no_signal', True))
        one = self.frame(session, player_lp='LP 8.000', opponent_lp='8000')
        self.assertEqual((one['status'], one['reason']), ('waiting', None))
        two = self.frame(session, player_lp='LP 8.000', opponent_lp='8000')
        self.assertEqual((two['status'], two['reason'], two['player_lp'], two['opponent_lp']),
                         ('live', None, 8000, 8000))

    def test_only_revealed_catalog_cards_and_explicit_public_annotations(self):
        session = self.start()
        base = {'player_lp': '8000', 'opponent_lp': '6000'}
        self.frame(session, **base, revealed_card='Dragão Alfa')
        self.assertEqual(self.frame(session, **base, revealed_card='Dragão Alfa')['public_events'], [])
        self.frame(session, **base, revealed_card='Teia')
        events = self.frame(session, **base, revealed_card='Teia')['public_events']
        self.assertEqual((len(events), events[0]['value']['id'], events[0]['source']), (1, 4102, 'window_ocr'))
        self.assertEqual(len(self.frame(session, **base, revealed_card='Teia')['public_events']), 1)
        facedown = {**session, 'kind': 'set_card', 'side': 'opponent'}
        self.assertEqual(self.client.post(API + '/annotate', json={**facedown, 'text': 'Carta secreta'}).status_code, 422)
        state = self.client.post(API + '/annotate', json=facedown).json()
        self.assertEqual(state['public_events'][-1]['kind'], 'set_card')
        self.assertIsNone(state['public_events'][-1]['value'])
        state = self.client.post(API + '/annotate', json={**session, 'kind': 'effect', 'side': 'player', 'text': 'Compra de duas cartas'}).json()
        self.assertEqual(state['public_events'][-1]['source'], 'user_observed')
        self.assertEqual(state['public_events'][-1]['value'], 'Compra de duas cartas')
        self.assertIsNone(state['zones'])
        self.assertIsNone(state['opponent_archetype'])

    def test_turn_seven_keeps_structured_actions_and_lp_in_saved_timeline(self):
        session = self.start_native_board()
        sample = GameDuelSample(7200, 6200, 7, 'player', 'challenge', 17)
        self.tracker.game_reader = lambda *args: sample
        self.tracker.poll_game()

        def record(kind, side, **detail):
            reply = self.client.post(API + '/annotate', json={**session, 'kind': kind, 'side': side, **detail})
            self.assertEqual(reply.status_code, 200, reply.text)
            return reply.json()['events'][-1]

        record('summon', 'player', card='Mago Negro', position='attack')
        record('set_card', 'opponent')
        attack = record('attack', 'opponent', card='Dragão Branco de Olhos Azuis', target='Mago Negro')
        self.assertEqual((attack['turn'], attack['turn_owner'], attack['side'], attack['target']),
                         (7, 'player', 'opponent', 'Mago Negro'))
        sample = replace(sample, player_lp=6700)
        self.tracker.poll_game()
        destroyed = record('destroy', 'player', card='Mago Negro')
        self.assertEqual(destroyed['lp'], {'player': 6700, 'opponent': 6200})
        record('activate', 'player', card='Reviver Monstro')
        record('revive', 'player', card='Mago Negro')
        receipt = self.client.post(API + '/finish', json={**session, 'result': 'win'}).json()
        stored = self.client.get(API + '/journal').json()['items'][0]
        self.assertEqual(stored['events'], receipt['events'])
        self.assertEqual([event['kind'] for event in stored['events'] if event['source'] == 'user_observed'],
                         ['summon', 'set_card', 'attack', 'destroy', 'activate', 'revive'])

    def test_pairing_shares_extracted_state_and_revocation_clears_access(self):
        access = self.app.state.access
        access.address = '192.168.1.12'
        access.secret = 'fixture-pairing-token'
        access.server = SimpleNamespace(should_exit=False)
        session = self.start()
        self.frame(session, player_lp='8000', opponent_lp='6000')
        self.frame(session, player_lp='8000', opponent_lp='6000')
        with TestClient(self.app, base_url='http://192.168.1.12:8768', client=('192.168.1.22', 50000)) as remote:
            self.assertEqual(remote.get(API + '/state').status_code, 401)
            self.assertEqual(remote.post('/pair', json={'secret': access.secret}).status_code, 204)
            self.assertEqual(remote.get(API + '/state').json(), {'status': 'idle'})
            self.preferences(True, False)
            visible = remote.get(API + '/state').json()
            self.assertEqual(visible['player_lp'], 8000)
            self.assertTrue({'profile', 'session_id', 'events', 'regions', 'deck_composition'}.isdisjoint(visible))
            self.assertEqual(remote.get(API + '/journal').status_code, 403)
            self.assertEqual(remote.post(API + '/observe', json={**session, 'regions': {'player_lp': STUB_PNG, 'opponent_lp': STUB_PNG}}).status_code, 403)
            self.preferences(False, False)
            self.assertEqual(remote.get(API + '/state').json(), {'status': 'idle'})
            access.secret = ''
            self.assertEqual(remote.get(API + '/state').status_code, 401)

    def test_journal_separates_modes_profile_and_gallery_opt_in(self):
        normal = self.start(series=5, slot=2, capture=False)
        self.client.post(API + '/finish', json={**normal, 'result': 'loss'}).raise_for_status()
        reverse = self.start(mode='campaign_reverse', series=5, slot=2, deck='story', capture=False)
        self.client.post(API + '/finish', json={**reverse, 'result': 'win'}).raise_for_status()
        draw = self.start(mode='challenge', opponent_id=17, capture=False)
        self.client.post(API + '/finish', json={**draw, 'result': 'draw'}).raise_for_status()
        abandoned = self.start(mode='challenge', capture=False)
        self.client.post(API + '/finish', json={**abandoned, 'result': 'abandoned'}).raise_for_status()
        self.assertEqual(self.tracker.gallery_win_ids(self.profile), set())
        self.assertIsNone(self.tracker.gallery_stats(self.profile, 17))
        self.preferences(False, True)
        self.assertEqual(self.tracker.gallery_win_ids(self.profile), {17})
        stats = self.tracker.gallery_stats(self.profile, 42)
        self.assertEqual((stats['against']['losses'], stats['played_as']['wins']), (1, 1))
        stats = self.tracker.statistics_for(self.profile)
        self.assertEqual((stats['total']['played'], stats['total']['decided'], stats['total']['win_rate']), (4, 3, 33.3))
        self.assertEqual(len(stats['by_mode']), 3)
        self.assertEqual(len(stats['by_mode_period']), 3)
        self.assertEqual(len(stats['by_deck']), 1)
        self.assertEqual(len(stats['by_opponent']), 2)
        first = self.client.get(API + '/journal?limit=2').json()
        second = self.client.get(API + f'/journal?limit=2&before={first["next_before"]}').json()
        self.assertEqual([item['result'] for item in first['items'] + second['items']], ['abandoned', 'draw', 'win', 'loss'])
        self.assertTrue(self.tracker.path.is_file())
        self.assertNotEqual(self.tracker.path, self.monitor.store.path)
        other_monitor = Monitor(self.root / 'other.dat', self.monitor.store.path)
        with self.monitor.lock:
            self.monitor.store = other_monitor.store
        self.assertEqual(self.client.get(API + '/journal').json()['items'], [])
        self.assertEqual(self.tracker.gallery_win_ids(other_monitor.store.profile), set())
        self.assertEqual(self.client.post(API + '/finish', json={**reverse, 'result': 'win'}).status_code, 409)

    def test_journal_deck_assignment_is_profile_scoped_and_keeps_legacy_compositions_separate(self):
        records = self.app.state.records
        payload = {'name': 'Primeiro', 'main': [4100, 4104], 'extra': [4102], 'side': []}
        first = str(records.save('decks', payload)['id'])
        second = str(records.save('decks', {**payload, 'name': 'Segundo'})['id'])
        self.assertEqual({item['id'] for item in self.client.get(API + '/options').json()['decks']},
                         {first, second})
        sessions = []
        for deck in (None, second, second):
            session = self.start(mode='challenge', opponent_id=17, deck=deck, capture=False)
            receipt = self.client.post(API + '/finish', json={**session, 'result': 'win'}).json()
            sessions.append(receipt)
        legacy = sessions[-1]
        legacy.pop('deck_key')
        legacy.pop('deck_source')
        with self.tracker.connect() as db:
            db.execute('UPDATE duels SET payload=? WHERE profile=? AND id=?',
                       (json.dumps(legacy), self.profile, legacy['id']))

        unassigned = sessions[0]
        assignment = API + '/journal/' + unassigned['id'] + '/deck'
        self.assertEqual(self.client.put(assignment, json={'profile': 'other', 'deck': first}).status_code, 409)
        self.assertEqual(self.client.put(assignment, json={'profile': self.profile, 'deck': 'game-100'}).status_code, 422)
        reply = self.client.put(assignment, json={'profile': self.profile, 'deck': first})
        self.assertEqual(reply.status_code, 200, reply.text)
        updated = reply.json()
        self.assertEqual((updated['result'], updated['events'], updated['deck_key'], updated['deck_source']),
                         (unassigned['result'], unassigned['events'], first, 'user_selected'))
        self.assertEqual(updated['deck_version'], legacy['deck_version'])
        stats = self.client.get(API + '/statistics').json()
        self.assertEqual({(row['deck_key'], row['played']) for row in stats['by_deck']},
                         {(None, 1), (first, 1), (second, 1)})
        self.assertTrue(all(row['by_mode'][0]['mode'] == 'challenge' for row in stats['by_deck']))
        page = self.client.get(API + '/journal', params={'deck': first, 'mode': 'challenge', 'result': 'win'}).json()
        self.assertEqual((page['profile'], [item['id'] for item in page['items']]), (self.profile, [unassigned['id']]))
        self.assertEqual(self.client.get(API + '/journal?deck=unassigned').json()['items'], [])
        records.save('decks', {**payload, 'main': [4104]}, int(first))
        same = self.client.put(assignment, json={'profile': self.profile, 'deck': first}).json()
        self.assertEqual(same['deck_version'], updated['deck_version'])
        cleared = self.client.put(assignment, json={'profile': self.profile, 'deck': None}).json()
        self.assertIsNone(cleared['deck_version'])
        self.assertEqual([item['id'] for item in self.client.get(API + '/journal?deck=unassigned').json()['items']],
                         [unassigned['id']])

    def test_ocr_unavailable_keeps_manual_result_and_invalid_crops_are_rejected(self):
        session = self.start()
        regions = {'player_lp': STUB_PNG, 'opponent_lp': STUB_PNG}
        corrupted = {**regions, 'opponent_lp': 'x' * 44}
        self.assertEqual(self.client.post(API + '/observe', json={**session, 'regions': corrupted}).status_code, 422)
        state = self.client.post(API + '/observe', json={**session, 'regions': regions}).json()
        self.assertEqual((state['status'], state['reason'], state['scan_enabled']), ('paused', 'ocr_unavailable', False))
        receipt = self.client.post(API + '/finish', json={**session, 'result': 'draw'}).json()
        self.assertEqual((receipt['result'], receipt['result_source']), ('draw', 'user_confirmed'))

    def test_dashboard_defeat_updates_with_gallery_permission_and_confirmed_results(self):
        session = self.start(series=5, slot=2, capture=False)
        self.client.post(API + '/finish', json={**session, 'result': 'win'}).raise_for_status()
        private = self.client.get('/api/state').json()
        self.assertIsNone(private['last_defeated'])
        self.preferences(False, True)
        visible = self.client.get('/api/state').json()
        self.assertGreater(visible['revision'], private['revision'])
        self.assertEqual(visible['last_defeated']['id'], 42)
        self.assertEqual(self.client.get('/api/gallery/42').status_code, 200)

        outstanding = self.start(mode='campaign_reverse', series=5, slot=2, capture=False)
        self.assertEqual(self.client.get('/api/state').json()['last_defeated']['id'], 42)
        self.client.post(API + '/finish', json={**outstanding, 'result': 'win'}).raise_for_status()
        updated = self.client.get('/api/state').json()
        self.assertGreater(updated['revision'], visible['revision'])
        self.assertEqual(updated['snapshot_id'], visible['snapshot_id'])
        self.assertEqual(updated['last_defeated']['id'], 17)
        self.preferences(False, False)
        self.assertIsNone(self.client.get('/api/state').json()['last_defeated'])

    def test_dashboard_defeat_follows_an_observed_campaign_win_without_the_journal(self):
        save = fixture(games=4, wins=3)
        offset = 0x1B78 + 5 * 1208 + 8 + 2 * 24
        struct.pack_into('<3i', save, offset, 3, 1, 200)
        struct.pack_into('<I', save, 12, save_crc(save))
        self.save.write_bytes(save)
        self.monitor.tick()
        defeat = self.client.get('/api/state').json()['last_defeated']
        self.assertEqual(defeat, {'id': 42, 'name': 'Duelista', 'portrait': '/api/campaign/portraits/42'})
        self.assertEqual(self.client.get('/api/gallery/42').status_code, 200)


class OCRTests(unittest.TestCase):
    def test_region_format_rejects_ambiguous_readings(self):
        for bad in ('8OOO', 'Turn 8', '2,00', '6500 1000', '-400', None):
            self.assertIsNone(parse_region('player_lp', bad))
        self.assertEqual(parse_region('player_lp', 'LP 7.400'), 7400)
        self.assertEqual(parse_region('turn_owner', "Opponent's turn"), 'opponent')
        self.assertEqual(parse_region('result', 'Vitória!'), 'win')
        self.assertIsNone(parse_region('result', 'Vitória em 3 turnos'))

    @unittest.skipUnless(os.name == 'nt', 'Requires Windows OCR')
    def test_windows_worker_recognizes_synthetic_crop_bytes(self):
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError:
            self.skipTest('Requires Pillow for synthetic crops')
        regions = {}
        for key, text in (('player_lp', '8000'), ('opponent_lp', '6500'), ('turn', 'TURN 3'), ('result', 'VICTORY')):
            image = Image.new('RGB', (380, 78), '#10232b')
            ImageDraw.Draw(image).text((8, 6), text, font=ImageFont.truetype('arial.ttf', 47), fill='white')
            with BytesIO() as png:
                image.save(png, format='PNG')
                regions[key] = b64encode(png.getvalue()).decode('ascii')
        worker = WindowsRecognition()
        self.addCleanup(worker.close)
        try:
            first = worker(regions, 'en')
        except RecognitionUnavailable:
            self.skipTest('Windows OCR is unavailable in this environment')
        expected = {'player_lp': 8000, 'opponent_lp': 6500, 'turn': 3, 'result': 'win'}
        for values in (first, worker(regions, 'en')):
            self.assertEqual({key: parse_region(key, value) for key, value in values.items()}, expected)


if __name__ == '__main__':
    unittest.main()
