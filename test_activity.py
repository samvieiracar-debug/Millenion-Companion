import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from activity import activity_page
from backend import Store
from booster_opening import SCHEMA
from save_reader import parse_save
from test_backend import fixture


class ActivityTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.path = self.directory / 'history.sqlite3'
        self.store = Store(self.path, 'profile-a')
        self.time = 1_760_000_000_000_000_000

    def save(self, *, store=None, edit=None, **changes):
        self.time += 60_000_000_000
        data = fixture(**changes)
        snapshot = parse_save(data)
        if edit:
            edit(snapshot)
        store = store or self.store
        store.record(snapshot, self.time, hashlib.sha256(data).hexdigest())

    def test_facts_and_inference_use_same_event_without_claiming_purchase(self):
        self.save()
        self.save(dp=600, cards={4007: 2, 4008: 1})
        item, = activity_page(self.store, category='boosters', evidence='inferred')['items']
        self.assertEqual(item['categories'], ['collection', 'dp', 'boosters'])
        self.assertEqual(item['evidence'], ['observed', 'inferred'])
        self.assertEqual(item['dp_delta'], -400)
        self.assertEqual(item['card_gains'], [{'id': 4007, 'delta': 1}, {'id': 4008, 'delta': 1}])
        self.assertEqual(item['interval']['seconds'], 60)
        self.assertEqual(item['interval']['to'], item['saved_at'])
        self.assertEqual(activity_page(self.store, category='boosters', evidence='observed')['items'], [])
        self.assertEqual(activity_page(self.store, category='collection', evidence='inferred')['items'], [])
        self.assertEqual(activity_page(self.store, category='collection', evidence='observed')['items'], [item])

    def test_mixed_save_and_spending_without_copies_are_observed_only(self):
        self.save()
        self.save(dp=700, games=4, wins=3, cards={4007: 2})
        self.save(dp=300, games=4, wins=3, cards={4007: 2})
        spent, mixed = activity_page(self.store)['items']
        self.assertEqual(mixed['categories'], ['duels', 'collection', 'dp'])
        self.assertEqual(mixed['evidence'], ['observed'])
        self.assertEqual(mixed['duel_delta']['wins'], 1)
        self.assertEqual(spent['categories'], ['dp'])
        self.assertEqual(spent['card_gains'], [])
        self.assertEqual(activity_page(self.store, category='boosters')['items'], [])

    def test_companion_receipt_uses_observed_digest_and_appears_once(self):
        self.save()
        updated = fixture(dp=600, cards={4007: 2})
        recorded_version = hashlib.sha256(updated).hexdigest()
        receipt = {'receipt_id': 'opening-1', 'pack_id': 1, 'cost_dp': 400, 'cards': [
            {'id': 4007, 'rarity': 'common', 'credited': True}
        ]}
        with self.store.connect() as db:
            db.executescript(SCHEMA)
            db.execute('''INSERT INTO booster_openings (receipt_id, profile, operation_key, pack_id,
                                                        before_digest, after_digest, state, payload)
                          VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                       ('opening-1', self.store.profile, 'request-1', 1, 'previous', recorded_version,
                        'pending', json.dumps(receipt)))
        self.save(dp=600, cards={4007: 2})
        self.save(dp=600, cards={4007: 2})
        item, = activity_page(self.store, category='boosters', evidence='observed')['items']
        self.assertEqual(item['evidence'], ['observed', 'companion'])
        self.assertEqual(item['opening'], receipt)
        self.assertEqual(item['dp_delta'], -400)
        self.assertEqual(activity_page(self.store, category='boosters', evidence='inferred')['items'], [])

    def test_battle_pack_changes_and_copy_losses_exclude_opening_inference(self):
        self.save(cards={4007: 1, 4008: 1})
        self.save(dp=700, cards={4007: 2})

        def add_battle_pack(snapshot):
            snapshot['battle_packs'].append({'slot': 0})

        self.save(dp=400, cards={4007: 3}, edit=add_battle_pack)
        battle_pack, loss = activity_page(self.store)['items']
        self.assertEqual(battle_pack['categories'], ['collection', 'dp', 'unlocks'])
        self.assertEqual(loss['cards_removed'], 1)
        self.assertEqual(activity_page(self.store, category='boosters')['items'], [])

    def test_imported_heuristic_preserves_provenance_and_missing_interval(self):
        imported = {
            'detected_at': '2025-10-02T12:00:00+00:00',
            'saved_at': '2025-10-02T11:59:00+00:00',
            'changes': [{'id': 4010, 'before': 0, 'after': 1}],
            'dp_delta': -200, 'added': 2,
        }
        path = self.directory / 'legacy.json'
        path.write_text(json.dumps({'events': [imported]}), encoding='utf-8')
        self.store.import_legacy(path)
        item, = activity_page(self.store, category='boosters', evidence='legacy')['items']
        self.assertEqual(item['origin'], 'prototype-v1')
        self.assertEqual(item['evidence'], ['observed', 'inferred', 'legacy'])
        self.assertIsNone(item['interval'])
        self.assertEqual(item['cards_added'], 2)
        self.assertEqual(item['card_gains'], [{'id': 4010, 'delta': 1}])

    def test_filter_is_applied_before_limit_and_cursor_is_stable(self):
        self.save()
        self.save(dp=700, cards={4007: 2})
        self.save(dp=750, cards={4007: 2})
        self.save(dp=450, cards={4007: 3})
        self.save(dp=500, cards={4007: 3})
        first = activity_page(self.store, category='boosters', evidence='inferred', limit=1)
        self.assertEqual(first['items'][0]['dp_delta'], -300)
        self.assertEqual(first['next_before'], first['items'][0]['id'])
        self.save(dp=200, cards={4007: 3, 4010: 1})
        previous = activity_page(self.store, category='boosters', evidence='inferred',
                                 limit=1, before=first['next_before'])
        self.assertNotEqual(first['items'][0]['id'], previous['items'][0]['id'])
        self.assertEqual(previous['items'][0]['card_gains'], [{'id': 4007, 'delta': 1}])
        self.assertIsNone(previous['next_before'])

    def test_profile_scope_applies_to_results_and_previous_save(self):
        other = Store(self.path, 'profile-b')
        self.save()
        self.save(store=other)
        self.save(store=other, dp=100, cards={4008: 3})
        self.save(dp=500, cards={4007: 3})
        own, = activity_page(self.store)['items']
        unrelated, = activity_page(other)['items']
        self.assertEqual(own['interval']['seconds'], 180)
        self.assertEqual(unrelated['interval']['seconds'], 60)
        self.assertNotEqual(own['id'], unrelated['id'])


if __name__ == '__main__':
    unittest.main()
