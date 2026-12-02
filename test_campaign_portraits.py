import struct
import unittest
from unittest.mock import Mock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from companion_routes import register_companion_routes
from game_data import PNG_SIGNATURE, Catalog, load_campaign
from local_access import LocalAccess


def table(layout, rows):
    record = struct.Struct(layout)
    strings_at = 8 + len(rows) * record.size
    strings = bytearray()
    entries = []
    for values in rows:
        fields = []
        for value in values:
            if isinstance(value, bytes):
                fields.append(strings_at + len(strings))
                strings.extend(value)
            else:
                fields.append(value)
        entries.append(record.pack(*fields))
    return struct.pack('<Q', len(rows)) + b''.join(entries) + strings


def wide(text):
    return (text + '\0').encode('utf-16-le')


class CampaignPortraitTests(unittest.TestCase):
    def setUp(self):
        characters = table('<6i4q', [
            (3, 5, 0, 0, 0, 0, 0, b'protagonist\0', wide('Player'), wide('')),
            (5, 5, 0, 0, 0, 0, 0, b'knownopponent\0', wide('Known Opponent'), wide('')),
            (7, 5, 0, 0, 0, 0, 0, b'missingart\0', wide('Missing Art'), wide('')),
        ])
        duels = table('<11i6q', [
            (1, 5, 11, 3, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0, wide('Duel'), wide('Plot'), wide('Tip')),
            (2, 5, 13, 3, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, wide('Duel'), wide('Plot'), wide('Tip')),
        ])
        archive = Mock(
            entries={'pdui/dialog_chars/knownopponent_neutral.png': (300, 100)},
            busts={'knownopponent_neutral.png': (100, 100)},
        )
        archive.read.side_effect = {'main/chardata_e.bin': characters, 'main/dueldata_e.bin': duels}.__getitem__
        archive.read_bytes.return_value = PNG_SIGNATURE + b'original portrait'
        catalog = Catalog()
        catalog.archive = archive
        catalog.campaign, catalog.character_portraits = load_campaign(archive)
        app = FastAPI()
        register_companion_routes(app, None, catalog, LocalAccess(8870))
        self.archive = archive
        self.client = TestClient(app, base_url='http://127.0.0.1:8870', client=('127.0.0.1', 50000))
        self.addCleanup(self.client.close)

    def test_dedicated_portrait_url_uses_the_opponent_id_and_neutral_bust(self):
        series = self.client.get('/api/campaign/details').json()['series'][5]
        known, missing = series['duels']
        self.assertEqual((known['index'], known['display_index'], known['opponent']), (1, 11, 'Known Opponent'))
        self.assertEqual((missing['index'], missing['display_index'], missing['opponent']), (2, 13, 'Missing Art'))
        self.assertIsNone(missing['opponent_portrait'])
        self.assertEqual(known['opponent_portrait'], '/api/campaign/portraits/5')
        response = self.client.get(known['opponent_portrait'])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['content-type'], 'image/png')
        self.assertEqual(response.content, PNG_SIGNATURE + b'original portrait')
        self.archive.read_bytes.assert_called_once_with(100, 100)

    def test_missing_character_and_unreadable_art_return_404(self):
        self.assertEqual(self.client.get('/api/campaign/portraits/7').status_code, 404)
        self.archive.read_bytes.side_effect = OSError
        self.assertEqual(self.client.get('/api/campaign/portraits/5').status_code, 404)
