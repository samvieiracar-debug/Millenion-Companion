"""Read-only classification and pagination for the existing save history."""

import json
from datetime import datetime
from typing import Literal


ActivityCategory = Literal['all', 'duels', 'collection', 'dp', 'unlocks', 'boosters', 'save']
ActivityEvidence = Literal['all', 'observed', 'companion', 'inferred', 'legacy']


def _save_interval(previous, current):
    if not previous or not current:
        return None
    try:
        elapsed = (datetime.fromisoformat(current) - datetime.fromisoformat(previous)).total_seconds()
    except (TypeError, ValueError):
        return None
    if elapsed < 0:
        return None
    return {'from': previous, 'to': current, 'seconds': elapsed}


def _card_changes(payload):
    gained, removed = [], 0
    for change in payload.get('card_changes') or []:
        delta = change.get('delta')
        if delta is None:
            delta = change.get('after', 0) - change.get('before', 0)
        if delta > 0:
            gained.append({'id': change['id'], 'delta': delta})
        elif delta < 0:
            removed -= delta
    return gained, removed


def classify_activity(row):
    """Convert one persisted diff into facts and, when supported, an inference."""
    payload = json.loads(row['payload'])
    legacy = row['origin'] == 'prototype-v1'
    tags = payload.get('tags') or []
    dp = payload.get('dp_delta') or 0
    card_gains, removed = _card_changes(payload)
    added = max(sum(change['delta'] for change in card_gains), payload.get('cards_added') or 0)
    duel = payload.get('duel_delta') or {}
    other = payload.get('other_changes') or {}
    stats = payload.get('stat_changes') or {}
    has_campaign = bool(payload.get('campaign_changes'))
    campaign_rewards = stats.get('cards_won_campaign', {}).get('delta', 0)
    has_duel_changes = bool(any(duel.values()) or payload.get('mode_deltas') or has_campaign
                            or 'last_played' in other or stats.keys() - {'decks_created'})
    interval = _save_interval(row['previous_saved_at'], row['saved_at'])

    categories = []
    if has_duel_changes:
        categories.append('duels')
    if added or removed or payload.get('copies_delta') or payload.get('distinct_delta') or 'collection' in tags:
        categories.append('collection')
    if dp:
        categories.append('dp')
    if other.keys() & {'unlocks', 'decks', 'battle_packs'} or 'decks_created' in stats:
        categories.append('unlocks')
    opening = payload.get('booster_opening') if row['origin'] == 'companion' else None
    if opening:
        categories.insert(0, 'boosters')
    if not categories:
        categories.append('save')

    # Older imports did not preserve duel counters or the previous snapshot.
    # Keep their original heuristic visible with the source attached.
    legacy_inference = legacy and 'possible_pack' in tags and dp < 0 and added > 0
    current_inference = (not legacy and dp < 0 and bool(card_gains) and not removed
                         and 'played' in duel and not has_duel_changes and 'battle_packs' not in other
                         and interval is not None)
    if not opening and (legacy_inference or current_inference):
        categories.append('boosters')

    evidence = ['observed']
    if opening:
        evidence.append('companion')
    elif 'boosters' in categories:
        evidence.append('inferred')
    if legacy:
        evidence.append('legacy')

    if opening:
        title = 'booster_opened'
    elif duel.get('wins', 0) > 0:
        title = 'duel_wins'
    elif duel.get('played', 0) > 0:
        title = 'duel_played'
    elif campaign_rewards > 0:
        title = 'duel_rewards'
    elif has_campaign:
        title = 'campaign'
    elif has_duel_changes:
        title = 'duels'
    elif added > 0 and not removed:
        title = 'cards_added'
    else:
        title = categories[0]

    item = {key: row[key] for key in ('id', 'snapshot_id', 'detected_at', 'saved_at', 'origin')}
    return item | {
        'categories': categories,
        'evidence': evidence,
        'title': title,
        'dp_delta': dp,
        'cards_added': added,
        'cards_removed': removed,
        'card_gains': card_gains,
        'duel_delta': duel,
        'interval': interval,
        **({'opening': opening} if opening else {}),
    }


def _matches(item, category, evidence):
    categories = item['categories']
    if category != 'all' and category not in categories:
        return False
    if evidence == 'inferred':
        return category in ('all', 'boosters') and 'inferred' in item['evidence']
    if evidence == 'observed':
        return (category != 'boosters' or 'companion' in item['evidence']) and 'observed' in item['evidence']
    return evidence == 'all' or evidence in item['evidence']


def activity_page(store, *, limit=40, before=None, category='all', evidence='all'):
    """Continue past nonmatching events until a page and its lookahead are found."""
    cursor = ' AND e.id < ?' if before is not None else ''
    params = (store.profile, before) if before is not None else (store.profile,)
    statement = f'''
        SELECT e.id, e.snapshot_id, e.detected_at, e.saved_at, e.origin, e.payload,
               (SELECT s.saved_at FROM snapshots AS s
                WHERE s.profile = e.profile AND s.id < e.snapshot_id
                ORDER BY s.id DESC LIMIT 1) AS previous_saved_at
        FROM events AS e
        WHERE e.profile = ?{cursor}
        ORDER BY e.id DESC
    '''

    items = []
    with store.connect() as db:
        for row in db.execute(statement, params):
            item = classify_activity(row)
            if not _matches(item, category, evidence):
                continue
            if len(items) == limit:
                return {'items': items, 'next_before': items[-1]['id']}
            items.append(item)
    return {'items': items, 'next_before': None}
