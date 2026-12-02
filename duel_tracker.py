"""Local HUD recognition and a confirmed, per-profile duel journal."""

import base64
import hashlib
import json
import os
import re
import sqlite3
import struct
import subprocess
import threading
import time
import unicodedata
from collections import Counter, defaultdict
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from io import BytesIO
from itertools import groupby
from pathlib import Path
from queue import Empty, Queue
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import Depends, HTTPException, Path as ApiPath, Query, Request
from PIL import Image, ImageOps
from pydantic import BaseModel, Field, StrictBool, ValidationError
from starlette.concurrency import run_in_threadpool

from duelist_gallery import CHALLENGE, NORMAL, REVERSE, build_gallery
from field_vision import read_board_details
from program_logs import log_event
from save_reader import SERIES, now


Mode = Literal['campaign_normal', 'campaign_reverse', 'challenge']
JournalMode = Literal['campaign', 'campaign_normal', 'campaign_reverse', 'challenge']
Result = Literal['win', 'loss', 'draw', 'abandoned']
Region = Literal['player_lp', 'opponent_lp', 'turn', 'turn_owner', 'result', 'revealed_card']
Action = Literal['set_card', 'effect', 'summon', 'attack', 'destroy', 'activate', 'revive']
Position = Literal['attack', 'defense']
PauseReason = Literal['manual', 'source_ended', 'source_changed', 'ocr_unavailable']
EncodedPNG = Annotated[str, Field(min_length=44, max_length=360_000)]
HUD_FIELDS = ('player_lp', 'opponent_lp')
LIVE_FIELDS = (*HUD_FIELDS, 'turn', 'turn_owner')
DECK_SECTIONS = ('main', 'extra', 'side')
FIELD_TIMEOUT = 6
SAMPLE_TIMEOUT = 9
HUD_UNREADABLE_SAMPLES = 3
SOURCE = 'duel_journal'
BOARD_FRAME_SIZE = (880, 675)
BOARD_FRAME_LIMIT = 400_000
BOARD_TIMEOUT = 4
HIGHLIGHT_SIZE = (382, 55)
HIGHLIGHT_LIMIT = 80_000
BOARD_ZONES = {'opponent_spells': 5, 'opponent_monsters': 5, 'extra': 2,
               'player_monsters': 5, 'player_spells': 5}
BOARD_VALUES = ('empty', 'face_up', 'face_down', 'occupied', None)
JOURNAL_DECK_KEY = r'^(?:game-[1-9][0-9]?|story-[0-9]{1,4}|[1-9][0-9]*|unassigned)$'


class ProfileRequest(BaseModel):
    profile: str = Field(min_length=1, max_length=128)


class StartDuel(ProfileRequest):
    mode: Mode
    series: int | None = Field(default=None, ge=0)
    slot: int | None = Field(default=None, ge=1)
    opponent_id: int | None = Field(default=None, ge=0)
    deck: str | None = Field(default=None, max_length=80)
    capture: StrictBool = True


class DuelCommand(ProfileRequest):
    session_id: str = Field(min_length=32, max_length=32)


class ObserveFrame(DuelCommand):
    language: Literal['pt', 'en'] = 'pt'
    regions: dict[Region, EncodedPNG] = Field(min_length=2, max_length=6)


class ObserveBoard(DuelCommand):
    frame: str = Field(min_length=44, max_length=BOARD_FRAME_LIMIT)


class ObserveHighlight(DuelCommand):
    highlight: str = Field(min_length=44, max_length=HIGHLIGHT_LIMIT)
    language: Literal['pt', 'en'] = 'pt'


class PauseDuel(DuelCommand):
    reason: PauseReason = 'manual'


class FinishDuel(DuelCommand):
    result: Result


class JournalDeckAssignment(ProfileRequest):
    deck: str | None = Field(max_length=80)


class AnnotateDuel(DuelCommand):
    kind: Action
    side: Literal['player', 'opponent']
    text: str | None = Field(default=None, max_length=160)
    card: str | None = Field(default=None, max_length=160)
    target: str | None = Field(default=None, max_length=160)
    position: Position | None = None


class TrackerPreferences(ProfileRequest):
    share_live: StrictBool
    gallery: StrictBool


class GameTracking(ProfileRequest):
    enabled: StrictBool


class RecognitionUnavailable(Exception):
    pass


class WindowsRecognition:
    """Pass PNG crops through an in-memory pipe to one WinRT OCR worker."""

    def __init__(self):
        self.lock = threading.Lock()
        self.process = None
        self.replies = None

    @staticmethod
    def read_lines(pipe, replies):
        with pipe:
            for line in pipe:
                replies.put(line)
        replies.put(None)

    def reply(self):
        line = self.replies.get(timeout=5)
        if line is None:
            raise RecognitionUnavailable()
        return json.loads(line)

    def start(self):
        script = Path(__file__).resolve().with_name('tracker_ocr.ps1')
        if os.name != 'nt' or not script.is_file():
            raise RecognitionUnavailable()
        powershell = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
        self.process = subprocess.Popen(
            [str(powershell), '-NoLogo', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', str(script)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            encoding='utf-8', text=True, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        self.replies = Queue()
        threading.Thread(target=self.read_lines, args=(self.process.stdout, self.replies), daemon=True).start()
        if not self.reply().get('ready'):
            raise RecognitionUnavailable()

    def stop(self):
        process, self.process = self.process, None
        if process:
            if process.poll() is None:
                process.kill()
            if process.stdin:
                process.stdin.close()
            process.wait()

    def close(self):
        with self.lock:
            self.stop()

    def read_regions(self, regions, language):
        try:
            if self.process is None or self.process.poll() is not None:
                self.stop()
                self.start()
            self.process.stdin.write(json.dumps({'regions': regions, 'language': language}) + '\n')
            self.process.stdin.flush()
            reply = self.reply()
            if not isinstance(reply.get('regions'), dict):
                raise RecognitionUnavailable()
            return reply['regions']
        except (OSError, Empty, ValueError, RecognitionUnavailable) as exc:
            self.stop()
            raise RecognitionUnavailable() from exc

    @staticmethod
    def lp_variants(encoded):
        from io import BytesIO

        from PIL import Image, ImageOps

        try:
            with Image.open(BytesIO(base64.b64decode(encoded, validate=True)), formats=['PNG']) as source:
                if source.width > 1200 or source.height > 340:
                    return []
                color = source.convert('RGB')
        except (OSError, ValueError, Image.DecompressionBombError):
            return []

        # The HUD has yellow numerals over a moving red-green bar. Keep a single aligned row of glyphs.
        pixels = color.tobytes()
        yellow = bytes(255 if red >= 155 and green >= 150 and min(red, green) - blue >= 65
                       and -40 <= red - green <= 110 else 0
                       for red, green, blue in zip(pixels[::3], pixels[1::3], pixels[2::3]))
        mask = Image.frombytes('L', color.size, yellow)
        columns, _ = mask.getprojection()
        groups = []
        left = None
        for x, filled in enumerate([*columns, 0]):
            if filled and left is None:
                left = x
            elif not filled and left is not None:
                _, top, _, bottom = mask.crop((left, 0, x, mask.height)).getbbox()
                groups.append((left, top, x, bottom))
                left = None
        if not groups:
            return []

        height = max(bottom - top for _, top, _, bottom in groups)
        glyphs = [box for box in groups if box[3] - box[1] >= height * .8]
        if height < 8 or not 1 <= len(glyphs) <= 7:
            return []
        if any(not .15 * height <= right - left <= 1.45 * height for left, _, right, _ in glyphs):
            return []
        if any(second[0] - first[2] > height * .4 for first, second in zip(glyphs, glyphs[1:])):
            return []
        tops = [box[1] for box in glyphs]
        bottoms = [box[3] for box in glyphs]
        if max(tops) - min(tops) > height * .23 or max(bottoms) - min(bottoms) > height * .23:
            return []

        line = mask.crop((glyphs[0][0], min(tops), glyphs[-1][2], max(bottoms)))
        variants = []
        for size, width_scale in ((64, 1), (52, .73)):
            width = max(1, round(line.width * size / line.height * width_scale))
            normalized = line.resize((width, size), Image.Resampling.NEAREST)
            padded = ImageOps.expand(ImageOps.invert(normalized), border=14, fill=255).convert('RGB')
            png = BytesIO()
            padded.save(png, format='PNG')
            variants.append((base64.b64encode(png.getvalue()).decode('ascii'), len(glyphs)))
        return variants

    def __call__(self, regions, language):
        with self.lock:
            recognized = self.read_regions(regions, language)
            candidates = {key: self.lp_variants(regions[key]) for key in HUD_FIELDS
                          if key in regions and parse_region(key, recognized.get(key)) is None}
            for attempt in range(2):
                enhanced = {key: variants[attempt][0] for key, variants in candidates.items() if variants}
                if not enhanced:
                    break
                try:
                    readings = self.read_regions(enhanced, language)
                except RecognitionUnavailable:
                    break
                for key, text in readings.items():
                    if key not in enhanced:
                        continue
                    value = parse_region(key, text)
                    if value is not None and len(str(value)) == candidates[key][attempt][1]:
                        recognized[key] = text
                        del candidates[key]
            return recognized


def normalize(text):
    if not isinstance(text, str):
        return ''
    text = unicodedata.normalize('NFKD', text.upper())
    return ' '.join(''.join(letter for letter in text if not unicodedata.combining(letter)).split())


def parse_region(key, text):
    text = normalize(text)
    if key.endswith('_lp'):
        match = re.fullmatch(r'(?:LP\s*:?\s*)?([0-9]{1,7}|[0-9]{1,3}(?:\.[0-9]{3}){1,2}|[0-9]{1,3}(?:,[0-9]{3}){1,2})(?:\s*LP)?', text)
        return int(re.sub(r'[.,]', '', match[1])) if match else None
    if key == 'turn':
        match = re.fullmatch(r'(?:(?:TURN|TURNO)\s*[:#]?\s*|#)?([0-9]{1,3})', text)
        return int(match[1]) if match and int(match[1]) > 0 else None
    if key == 'turn_owner':
        return {
            'SEU TURNO': 'player', 'YOUR TURN': 'player', 'TURNO DO JOGADOR': 'player',
            'TURNO DO OPONENTE': 'opponent', 'OPPONENT TURN': 'opponent', "OPPONENT'S TURN": 'opponent',
        }.get(text)
    if key == 'result':
        return {
            'VITORIA': 'win', 'VOCE VENCEU': 'win', 'YOU WIN': 'win', 'VICTORY': 'win',
            'DERROTA': 'loss', 'VOCE PERDEU': 'loss', 'YOU LOSE': 'loss', 'DEFEAT': 'loss',
            'EMPATE': 'draw', 'DRAW': 'draw',
        }.get(text.rstrip('!.'))
    return None


def png_header(encoded):
    try:
        raw = base64.b64decode(encoded, validate=True)
    except ValueError:
        raise HTTPException(422, 'Recorte de imagem inválido.') from None
    if len(raw) < 33 or raw[:16] != b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR':
        raise HTTPException(422, 'Recorte de imagem inválido.')
    return raw, struct.unpack_from('>II', raw, 16)


def enforce_png(regions):
    if not {'player_lp', 'opponent_lp'} <= regions.keys():
        raise HTTPException(422, 'Marque as duas regiões de LP.')
    for encoded in regions.values():
        _, (width, height) = png_header(encoded)
        if not (8 <= width <= 1200 and 8 <= height <= 340):
            raise HTTPException(422, 'Dimensão de recorte inválida.')


def highlight_mask(encoded):
    """Isolate the yellow title letters so the board behind them does not trigger OCR."""
    raw, size = png_header(encoded)
    if size != HIGHLIGHT_SIZE:
        raise HTTPException(422, 'Dimensão do nome da carta inválida.')
    try:
        with Image.open(BytesIO(raw), formats=['PNG']) as image:
            pixels = image.convert('RGB').tobytes()
    except (OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(422, 'Recorte de imagem inválido.') from None
    letters = bytes(255 if red >= 160 and green >= 145 and min(red, green) - blue >= 54
                    and red - 105 <= green <= red + 35 else 0
                    for red, green, blue in zip(pixels[::3], pixels[1::3], pixels[2::3]))
    width, height = size
    rows = (letters[row * width:(row + 1) * width].count(255) >= 7 for row in range(height))
    bands = []
    start = 0
    for occupied, group in groupby(rows):
        end = start + sum(1 for _ in group)
        if occupied and end - start >= 7:
            bands.append((start, end))
        start = end
    if len(bands) != 1:
        return None
    top, bottom = bands[0]
    if bottom - top > 32:
        return None
    # A few colored pixels from the stats bar above do not belong to the title.
    top = max(0, top - 1)
    bottom = min(height, bottom + 1)
    band = Image.frombytes('L', (width, bottom - top), letters[top * width:bottom * width])
    mask = Image.new('L', size)
    mask.paste(band, (0, top))
    box = mask.getbbox()
    return mask if box is not None and box[2] - box[0] >= 9 else None


def highlight_for_ocr(mask, encoded):
    line = mask.crop(mask.getbbox())
    line = line.resize((line.width * 3, line.height * 3), Image.Resampling.LANCZOS)
    with BytesIO() as output:
        ImageOps.expand(ImageOps.invert(line), border=12, fill=255).save(output, format='PNG')
        return {'revealed_card': base64.b64encode(output.getvalue()).decode('ascii'), 'raw_title': encoded}

def read_board_frame(encoded):
    try:
        pixels = base64.b64decode(encoded, validate=True)
        with Image.open(BytesIO(pixels), formats=['JPEG']) as frame:
            if frame.size != BOARD_FRAME_SIZE:
                raise HTTPException(422, 'Dimensão do campo inválida.')
            frame.load()
            details = read_board_details(frame)
    except (OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(422, 'Imagem do campo inválida.') from None
    if details is None:
        return None, {}
    board, positions = details
    if not isinstance(board, dict) or any(
        not isinstance(board.get(zone), list) or len(board[zone]) != size
        or any(value not in BOARD_VALUES for value in board[zone])
        for zone, size in BOARD_ZONES.items()
    ):
        return None, {}
    return {zone: board[zone] for zone in BOARD_ZONES}, positions


@dataclass
class Duel:
    profile: str
    context: dict
    started_at: str
    requested_at: float
    id: str = field(default_factory=lambda: uuid4().hex)
    visible: dict = field(default_factory=dict)
    samples: dict = field(default_factory=dict)
    seen_at: dict = field(default_factory=dict)
    events: list = field(default_factory=list)
    generation: int = 0
    armed: bool = True
    observing: bool = False
    ever_live: bool = False
    manual_mode: bool = False
    unreadable_samples: int = 0
    last_sample_at: float | None = None
    reason: str | None = None
    detected_result: str | None = None
    last_card: dict | None = None
    source: str = 'window_ocr'
    game_identity: tuple | None = None
    game_ended: bool = False
    board_observing: bool = False
    board_seen_at: float | None = None
    board_status: str | None = None
    board_readings: dict = field(default_factory=dict)
    board_confirmed: dict = field(default_factory=dict)
    board_baseline: set = field(default_factory=set)
    highlight_reading: tuple | None = None
    highlight_card: dict | None = None
    highlight_observing: bool = False
    highlight_retry_at: float = 0

    def pause(self, reason):
        changed = self.armed or self.reason != reason
        self.armed = False
        self.generation += 1
        self.samples.clear()
        self.seen_at.clear()
        self.board_seen_at = None
        self.board_readings.clear()
        self.highlight_reading = None
        self.highlight_card = None
        self.reason = reason
        if changed:
            log_event("warning" if reason == "ocr_unavailable" else "info", "duel", "tracker_paused",
                      "Monitoramento do duelo pausado.", source=self.source,
                      reason=reason or "result_detected", duel_session=self.id)

    def resume(self, stamp):
        self.armed = True
        self.manual_mode = False
        self.unreadable_samples = 0
        self.generation += 1
        self.requested_at = stamp
        self.last_sample_at = None
        self.samples.clear()
        self.seen_at.clear()
        self.reason = None
        log_event("info", "duel", "tracker_resumed", "Monitoramento do duelo retomado.",
                  source=self.source, duel_session=self.id)

    def read(self, recognized, stamp):
        self.last_sample_at = stamp
        changed = []
        for key in LIVE_FIELDS + ('result', 'revealed_card'):
            reading = recognized.get(key) if key == 'revealed_card' else parse_region(key, recognized.get(key))
            previous, count = self.samples.get(key, (None, 0))
            count = count + 1 if reading == previous else 1
            self.samples[key] = (reading, min(count, 2))
            if count < 2 or reading is None:
                continue
            if key in ('result', 'revealed_card'):
                continue
            previous = self.visible.get(key)
            if key == 'turn' and previous is not None and not previous <= reading <= previous + 1:
                # Allow skipped turns after a lapse, while rejecting numbers going backward.
                if reading < previous or stamp - self.seen_at.get(key, 0) < FIELD_TIMEOUT:
                    continue
            self.seen_at[key] = stamp
            if reading != previous:
                self.visible[key] = reading
                changed.append((key, reading, previous))

        context = self.event_context(stamp)
        for key, reading, previous in changed:
            self.add_event(key, reading, previous, context)

        result, count = self.samples['result']
        hud = all(self.values(stamp)[key] is not None for key in HUD_FIELDS)
        if not self.ever_live:
            if hud:
                self.ever_live = True
                self.add_event('start', None, None, context)
            elif all(key in recognized for key in HUD_FIELDS):
                readable = all(self.samples[key][0] is not None for key in HUD_FIELDS)
                self.unreadable_samples = 0 if readable else min(self.unreadable_samples + 1, HUD_UNREADABLE_SAMPLES)
        card, matches = self.samples['revealed_card']
        if self.ever_live and matches >= 2 and card != self.last_card:
            if card is not None:
                self.add_event('revealed_card', card, None, context)
            self.last_card = card
        if self.ever_live and result is not None and count >= 2:
            self.detected_result = result
            self.add_event('result', result, None, context)
            self.pause(None)

    def event_context(self, stamp):
        return self.context_from_values(self.values(stamp))

    @staticmethod
    def context_from_values(values):
        context = {'turn': values['turn']}
        if values['turn_owner'] is not None:
            context['turn_owner'] = values['turn_owner']
        if any(values[key] is not None for key in HUD_FIELDS):
            context['lp'] = {'player': values['player_lp'], 'opponent': values['opponent_lp']}
        return context

    def add_event(self, kind, value, previous, context):
        event = {'kind': kind, 'value': value, 'at': now(), 'source': self.source, **context}
        if kind.endswith('_lp') and previous is not None:
            event['delta'] = value - previous
        self.events.append(event)
        log_event("debug", "duel", "hud_changed", "Uma informação do duelo mudou.",
                  kind=kind, source=self.source, turn=context["turn"], duel_session=self.id)

    def read_game(self, sample, stamp):
        self.last_sample_at = stamp
        context = self.context_from_values({key: getattr(sample, key) for key in LIVE_FIELDS})
        for key in LIVE_FIELDS:
            reading = getattr(sample, key)
            if reading is None:
                continue
            previous = self.visible.get(key)
            self.seen_at[key] = stamp
            if reading != previous:
                self.visible[key] = reading
                self.add_event(key, reading, previous, context)
        if not self.ever_live:
            self.ever_live = True
            self.add_event('start', None, None, context)

    def read_board(self, board, positions, stamp, context):
        if self.board_seen_at is None or stamp - self.board_seen_at > BOARD_TIMEOUT or board is None:
            self.board_readings.clear()
            self.board_baseline.update(self.board_confirmed)
        self.board_seen_at = stamp
        status = 'visible' if board is not None else 'out_of_view'
        if status != self.board_status:
            log_event("debug", "duel", "board_visibility_changed", "Visibilidade do campo mudou.",
                      status=status, duel_session=self.id)
        self.board_status = status
        if board is None:
            return
        for zone, values in board.items():
            zone_positions = positions.get(zone, (None,) * len(values))
            for slot, value in enumerate(values, start=1):
                key = (zone, slot)
                if value is None:
                    self.board_readings.pop(key, None)
                    continue
                position = zone_positions[slot - 1] if value == 'face_up' else None
                observation = (value, position)
                reading, count = self.board_readings.get(key, (None, 0))
                count = min(count + 1, 2) if observation == reading else 1
                self.board_readings[key] = (observation, count)
                if count < 2:
                    continue
                previous, previous_position = self.board_confirmed.get(key, (None, None))
                if key in self.board_baseline:
                    self.board_baseline.remove(key)
                    self.board_confirmed[key] = (value, position)
                    continue
                if value == 'occupied' and previous == 'face_up':
                    # Losing detail on an occupied zone does not establish a flip or removal.
                    continue
                self.board_confirmed[key] = (value, position or (previous_position if value == previous else None))
                if previous == 'occupied' and position:
                    kind = 'position_change'
                elif value != previous and (previous is not None or value != 'empty'):
                    kind = 'zone_change'
                elif value == previous and position and position != previous_position:
                    kind = 'position_change'
                else:
                    continue
                event = {'kind': kind, 'source': 'board_vision', 'zone': zone, 'slot': slot,
                         'value': value, 'at': now(), **context}
                if previous is not None:
                    event['previous'] = previous
                if position is not None:
                    event['position'] = position
                self.events.append(event)
                log_event("debug", "duel", "board_changed", "Uma mudança no campo foi confirmada.",
                          kind=kind, source="board_vision", slot=slot, turn=context["turn"], duel_session=self.id)

    def visible_board(self, stamp):
        if self.board_seen_at is None or stamp - self.board_seen_at > BOARD_TIMEOUT:
            return None, None
        if self.board_status == 'out_of_view':
            return None, self.board_status
        zones = {}
        for zone, size in BOARD_ZONES.items():
            zones[zone] = []
            for slot in range(1, size + 1):
                reading, count = self.board_readings.get((zone, slot), (None, 0))
                zones[zone].append(reading[0] if count == 2 else None)
        return zones, self.board_status

    def add_annotation(self, body, detail, stamp):
        self.events.append({'kind': body.kind, 'side': body.side, 'source': 'user_observed', 'at': now(),
                            **self.event_context(stamp), **detail})
        log_event("info", "duel", "annotation_added", "Anotação de jogada registrada.",
                  kind=body.kind, duel_session=self.id)

    def values(self, stamp):
        return {key: self.visible.get(key) if stamp - self.seen_at.get(key, float('-inf')) <= FIELD_TIMEOUT else None
                for key in LIVE_FIELDS}

    def state(self, stamp):
        values = self.values(stamp)
        if self.detected_result:
            status, reason = 'review', None
        elif not self.armed:
            status, reason = 'paused', self.reason
        elif stamp - (self.last_sample_at if self.last_sample_at is not None else self.requested_at) > SAMPLE_TIMEOUT:
            status, reason = 'paused', 'no_signal'
        elif any(values[key] is None for key in HUD_FIELDS):
            if self.ever_live:
                status, reason = 'paused', 'unclear'
            else:
                status = 'waiting'
                reason = 'hud_unreadable' if self.unreadable_samples >= HUD_UNREADABLE_SAMPLES else None
        else:
            status, reason = 'live', None
        shared_context = {key: value for key, value in self.context.items() if key != 'deck_composition'}
        public_kinds = ('revealed_card', 'set_card', 'effect', 'summon', 'attack', 'destroy', 'activate', 'revive')
        if self.source == 'game_native':
            public_kinds += (*LIVE_FIELDS, 'zone_change', 'position_change')
        public_events = [event for event in self.events
                         if event['kind'] in public_kinds and event['source'] != 'card_panel'][-12:]
        zones, board_status = self.visible_board(stamp)
        return {**shared_context, **values, 'status': status, 'reason': reason, 'started_at': self.started_at,
                'source': 'manual' if self.manual_mode else self.source,
                'detected_result': self.detected_result, 'observed_events': len(self.events),
                'public_events': public_events, 'zones': zones, 'board_status': board_status,
                'opponent_archetype': None}


def tally(results):
    counts = Counter(results)
    decided = counts['win'] + counts['loss'] + counts['draw']
    return {'played': sum(counts.values()), 'wins': counts['win'], 'losses': counts['loss'], 'draws': counts['draw'],
            'abandoned': counts['abandoned'], 'decided': decided,
            'win_rate': round(100 * counts['win'] / decided, 1) if decided else None}


def deck_association(deck, key=None, source=None):
    composition = {part: sorted(deck[part]) for part in DECK_SECTIONS} if deck is not None else None
    version = hashlib.sha256(json.dumps(composition, sort_keys=True).encode()).hexdigest() if composition else None
    return {'deck_key': key, 'deck_name': deck['name'] if deck else None, 'deck_version': version,
            'deck_composition': composition, 'deck_source': source}


def different_game_duel(previous, previous_turn, identity, turn):
    # Missing deck evidence is allowed to recover without splitting a live duel.
    return (previous[:4] != identity[:4]
            or (previous[4] is not None and identity[4] is not None and previous[4] != identity[4])
            or (turn is not None and previous_turn is not None and turn < previous_turn))


@dataclass
class ClosedGameDuel:
    identity: tuple
    turn: int | None


class DuelTracker:
    def __init__(self, monitor, catalog, recognize=None, clock=time.monotonic, game_reader=None, *, records=None):
        self.monitor = monitor
        self.catalog = catalog
        self.recognize = WindowsRecognition() if recognize is None else recognize
        self.clock = clock
        self.lock = threading.RLock()
        self.active = None
        self.game_reader = game_reader
        self.game_watch = None
        self.closed_game = None
        self.records = records
        self.game_stop = threading.Event()
        self.game_worker = None
        self.campaign_duels = defaultdict(list)
        for series, episodes in getattr(catalog, 'campaign', {}).items():
            for slot, episode in episodes.items():
                if episode.get('duel_id') is not None:
                    self.campaign_duels[episode['duel_id']].append((series, slot, episode))
        self.card_names = {}
        for card_id, card in getattr(catalog, 'cards', {}).items():
            name = card.get('name')
            key = normalize(name)
            if key:
                self.card_names[key] = None if key in self.card_names else {'id': card_id, 'name': name}
        history = Path(monitor.store.path)
        self.path = history.with_name(f'{history.stem}-duel-journal.sqlite3')
        with self.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS preferences (
                    profile TEXT PRIMARY KEY, share_live INTEGER NOT NULL, gallery INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS duels (
                    profile TEXT NOT NULL, id TEXT NOT NULL, started_at TEXT NOT NULL,
                    finished_at TEXT NOT NULL, mode TEXT NOT NULL, opponent_id INTEGER, played_as_id INTEGER,
                    deck_version TEXT, result TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(profile, id)
                );
                CREATE INDEX IF NOT EXISTS journal_finish ON duels(profile, finished_at DESC, id DESC);
                CREATE INDEX IF NOT EXISTS journal_opponent ON duels(profile, opponent_id, result);
                CREATE INDEX IF NOT EXISTS journal_played_as ON duels(profile, played_as_id);
            ''')

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            yield db

    def close(self):
        self.game_stop.set()
        if self.game_worker is not None:
            self.game_worker.join(timeout=6)
        if isinstance(self.recognize, WindowsRecognition):
            self.recognize.close()

    def track_game(self, body: GameTracking):
        with self.monitor.lock, self.lock:
            profile = self.profile(body.profile)
            if body.enabled:
                if not self.game_reader or not getattr(self.catalog, 'game_dir', None):
                    raise HTTPException(409, 'A leitura direta precisa da instalação Steam reconhecida.')
                if self.active and self.active.profile == profile:
                    raise HTTPException(409, 'Encerre a ficha aberta antes de acompanhar outro duelo.')
                if getattr(self.monitor, 'auto_discover', False):
                    raise HTTPException(409, 'Aguarde o Companion identificar o perfil do jogo.')
                self.game_watch = (profile, object())
                self.closed_game = None
                if self.game_worker is None:
                    self.game_worker = threading.Thread(target=self.watch_game, daemon=True)
                    self.game_worker.start()
            else:
                self.game_watch = None
                self.closed_game = None
                if self.active and self.active.profile == profile and self.active.source == 'game_native' and self.active.armed:
                    self.active.pause('source_ended')
            log_event("info", "duel", "watch_changed", "Leitura direta do jogo alterada.",
                      state="enabled" if body.enabled else "disabled")
            return self.state(True)

    def watch_game(self):
        while not self.game_stop.is_set():
            self.poll_game()
            self.game_stop.wait(.7)

    def poll_game(self):
        with self.monitor.lock, self.lock:
            watch = self.game_watch
            if watch is None:
                return
            profile = self.profile()
            if watch[0] != profile:
                self.game_watch = None
                self.closed_game = None
                if self.active and self.active.source == 'game_native':
                    self.active.pause('source_ended')
                return
            save = self.monitor.save
        sample = self.game_reader(save, self.catalog.game_dir)
        with self.monitor.lock, self.lock:
            if self.game_stop.is_set() or watch is not self.game_watch or profile != self.profile():
                return
            session = self.active if self.active and self.active.profile == profile else None
            stamp = self.clock()
            if sample is None:
                outside = getattr(self.game_reader, 'outside_duel', False)
                if session and (outside or stamp - session.last_sample_at > FIELD_TIMEOUT):
                    if outside:
                        session.game_ended = True
                    if session.armed:
                        session.pause('source_ended')
                if outside:
                    self.closed_game = None
                return
            selection = sample.player_deck_slot if not sample.story_deck else 'story'
            identity = (sample.mode, sample.campaign_duel_id, sample.player_avatar_id, sample.opponent_id, selection)
            if session is not None:
                if different_game_duel(session.game_identity, session.visible.get('turn'), identity, sample.turn):
                    session.game_ended = True
                    if session.armed:
                        session.pause('source_ended')
                    return
                if not session.armed:
                    return
                if selection is not None and session.game_identity[4] is None:
                    session.game_identity = identity
                if session.context['deck_key'] is None:
                    association = self.game_deck_association(sample, session.context)
                    if association['deck_key'] is not None:
                        session.context.update(association)
                        log_event('info', 'duel', 'deck_detected', 'Baralho do duelo identificado pelo jogo.',
                                  duel_session=session.id)
            else:
                previous = self.closed_game
                if previous and not different_game_duel(previous.identity, previous.turn, identity, sample.turn):
                    if sample.turn is not None:
                        previous.turn = sample.turn
                    return
                self.closed_game = None
                self.active = session = Duel(profile, self.game_context(sample), now(), stamp,
                                             source='game_native', game_identity=identity)
                log_event("info", "duel", "tracker_started", "Monitoramento do duelo iniciado.",
                          source=session.source, mode=session.context["mode"], duel_session=session.id)
            session.read_game(sample, stamp)

    def game_context(self, sample):
        opponent_id = sample.opponent_id
        mode = sample.mode
        series = slot = episode_name = played_as = None
        candidates = self.campaign_duels.get(sample.campaign_duel_id, ()) if mode == 'campaign' else ()
        if len(candidates) == 1:
            indexed_series, indexed_slot, episode = candidates[0]
            protagonist, antagonist = episode['protagonist_id'], episode['opponent_id']
            avatars = sample.player_avatar_id, opponent_id
            custom_avatar = (sample.player_avatar_id is not None and sample.player_deck is not None
                             and sample.player_deck.get('owner_id') == sample.player_avatar_id
                             and opponent_id in (protagonist, antagonist))
            if protagonist != antagonist and (custom_avatar or avatars in ((protagonist, antagonist),
                                                                            (antagonist, protagonist))):
                mode = NORMAL if opponent_id == antagonist else REVERSE
                series, slot, episode_name = indexed_series, indexed_slot, episode['name']
                played_as = antagonist if mode == REVERSE else None
        opponent = self.character(opponent_id)
        context = {'mode': mode, 'opponent_id': opponent_id if opponent else None, 'opponent': opponent,
                'played_as_id': played_as, 'series': series, 'slot': slot, 'episode': episode_name,
                'context_source': 'game_native',
                'portrait': f'/api/campaign/portraits/{opponent_id}'
                if opponent_id in getattr(self.catalog, 'character_portraits', {}) else None}
        return {**context, **self.game_deck_association(sample, context)}

    def game_deck_association(self, sample, context):
        if sample.player_deck is not None and sample.player_deck['slot'] == sample.player_deck_slot:
            return deck_association(sample.player_deck, f'game-{sample.player_deck_slot}', 'game_native')
        if sample.story_deck:
            key, deck = self.story_association(context['mode'], context['series'], context['slot'])
            if deck is not None:
                return deck_association(deck, key, 'game_native')
        return deck_association(None)

    def profile(self, expected=None):
        profile = self.monitor.store.profile
        if expected is not None and expected != profile:
            raise HTTPException(409, 'O perfil do jogo mudou. Abra o tracker novamente.')
        return profile

    def preferences(self, profile):
        with self.connect() as db:
            row = db.execute('SELECT share_live, gallery FROM preferences WHERE profile=?', (profile,)).fetchone()
        return {'share_live': bool(row and row['share_live']), 'gallery': bool(row and row['gallery'])}

    def update_preferences(self, body: TrackerPreferences):
        with self.monitor.lock:
            profile = self.profile(body.profile)
            previous = self.preferences(profile)
            with self.connect() as db:
                db.execute('INSERT INTO preferences VALUES (?, ?, ?) ON CONFLICT(profile) DO UPDATE SET '
                           'share_live=excluded.share_live, gallery=excluded.gallery',
                           (profile, body.share_live, body.gallery))
            if previous['gallery'] != body.gallery:
                self.monitor.revision += 1
            if (previous['share_live'], previous['gallery']) != (body.share_live, body.gallery):
                log_event("info", "duel", "tracker_preferences_changed", "Preferências do monitoramento alteradas.",
                          remote=body.share_live)
        return self.preferences(profile)

    def character(self, character_id):
        row = getattr(self.catalog, 'characters', {}).get(character_id, {})
        return row.get('name') or None

    def challenge_characters(self):
        gallery = getattr(self.catalog, 'gallery', None) or build_gallery(self.catalog)
        return {item['id']: item['name'] for item in gallery['items'].values()
                if any(ref['mode'] == CHALLENGE for ref in item['references'])}

    def decks(self):
        result = {f'game-{item["slot"]}': item for item in self.monitor.data().get('decks', ())}
        if self.records is not None:
            result.update({str(item['id']): item for item in self.records.all()['decks']})
        return result

    def story_deck(self, episode, side):
        deck = getattr(self.catalog, 'duelist_decks', {}).get(episode[f'{side}_deck_id'])
        if deck and deck['status'] == 'available' and deck['owner_id'] == episode[f'{side}_id']:
            return deck
        return None

    def story_association(self, mode, series, slot):
        episode = getattr(self.catalog, 'campaign', {}).get(series, {}).get(slot)
        if episode is None or mode not in (NORMAL, REVERSE):
            return None, None
        side = 'protagonist' if mode == NORMAL else 'opponent'
        deck = self.story_deck(episode, side)
        return (f"story-{episode[f'{side}_deck_id']}", deck) if deck is not None else (None, None)

    def selected_deck(self, key, mode, series, slot):
        if key is None:
            return deck_association(None)
        if key == 'story' or key.startswith('story-'):
            story_key, deck = self.story_association(mode, series, slot)
            if key != 'story' and key != story_key:
                deck = None
            key = story_key
        else:
            deck = self.decks().get(key)
        if deck is None:
            raise HTTPException(422, 'A composição do baralho selecionado está indisponível.')
        return deck_association(deck, key, 'user_selected')

    def options(self):
        with self.monitor.lock:
            profile, decks = self.profile(), self.decks()
        episodes = [{'series': series, 'series_name': SERIES[series][0], 'slot': slot, 'name': data['name'],
                     'normal_opponent': self.character(data['opponent_id']),
                     'reverse_opponent': self.character(data['protagonist_id']),
                     'normal_story': self.story_deck(data, 'protagonist') is not None,
                     'reverse_story': self.story_deck(data, 'opponent') is not None}
                    for series, rows in sorted(getattr(self.catalog, 'campaign', {}).items())
                    for slot, data in sorted(rows.items())]
        challenges = [{'id': key, 'name': name} for key, name in self.challenge_characters().items()]
        return {'profile': profile, 'preferences': self.preferences(profile), 'episodes': episodes,
                'challenges': sorted(challenges, key=lambda item: (item['name'].casefold(), item['id'])),
                'decks': [{'id': key, 'name': item['name']} for key, item in decks.items()]}

    def context(self, body):
        episode = opponent_id = player_id = None
        if body.mode == CHALLENGE:
            if body.series is not None or body.slot is not None:
                raise HTTPException(422, 'Selecione um oponente de Desafio.')
            if body.opponent_id is not None and body.opponent_id not in self.challenge_characters():
                raise HTTPException(422, 'Oponente de Desafio indisponível.')
            opponent_id = body.opponent_id
        elif body.opponent_id is not None:
            raise HTTPException(422, 'Selecione o episódio para identificar o oponente.')
        elif body.series is not None or body.slot is not None:
            episode = getattr(self.catalog, 'campaign', {}).get(body.series, {}).get(body.slot)
            if episode is None:
                raise HTTPException(422, 'Episódio indisponível.')
            player_side, opponent_side = ('protagonist', 'opponent') if body.mode == NORMAL else ('opponent', 'protagonist')
            opponent_id, player_id = episode[f'{opponent_side}_id'], episode[f'{player_side}_id']

        return {'mode': body.mode, 'opponent_id': opponent_id if self.character(opponent_id) else None,
                'opponent': self.character(opponent_id), 'character_id': player_id if self.character(player_id) else None,
                'played_as_id': player_id if body.mode == REVERSE and self.character(player_id) else None,
                'character': self.character(player_id), 'episode': episode['name'] if episode else None,
                'series': body.series, 'slot': body.slot, 'context_source': 'user_selected',
                **self.selected_deck(body.deck, body.mode, body.series, body.slot),
                'portrait': f'/api/campaign/portraits/{opponent_id}' if opponent_id in getattr(self.catalog, 'character_portraits', {}) else None}

    def state(self, local):
        with self.monitor.lock, self.lock:
            profile = self.profile()
            session = self.active
            if not local and not self.preferences(profile)['share_live']:
                return {'status': 'idle'}
            if session is None or session.profile != profile:
                return {'status': 'idle', **({'profile': profile, 'manual_mode': False,
                                            'game_tracking': bool(self.game_watch and self.game_watch[0] == profile)} if local else {})}
            public = session.state(self.clock())
            if local:
                public.update(profile=profile, session_id=session.id, scan_enabled=session.armed and session.source == 'window_ocr',
                              game_tracking=bool(self.game_watch and self.game_watch[0] == profile),
                              manual_mode=session.manual_mode, events=session.events[-50:].copy())
            return public

    def start(self, body: StartDuel):
        with self.monitor.lock, self.lock:
            profile = self.profile(body.profile)
            if getattr(self.monitor, 'auto_discover', False):
                raise HTTPException(409, 'Aguarde o Companion identificar o perfil do jogo.')
            if self.active and self.active.profile == profile:
                raise HTTPException(409, 'Finalize ou descarte a partida aberta antes de iniciar outra.')
            self.game_watch = None
            self.closed_game = None
            self.active = Duel(profile, self.context(body), now(), self.clock(), manual_mode=not body.capture)
            log_event("info", "duel", "tracker_started", "Monitoramento do duelo iniciado.",
                      source=self.active.source, mode=body.mode,
                      state="capture" if body.capture else "manual", duel_session=self.active.id)
            if not body.capture:
                self.active.pause('manual')
            return self.state(True)

    def get_session(self, body):
        profile = self.profile(body.profile)
        if not self.active or self.active.id != body.session_id or self.active.profile != profile:
            raise HTTPException(409, 'Esta sessão de duelo já foi encerrada.')
        return self.active

    def pause(self, body: PauseDuel):
        with self.monitor.lock, self.lock:
            session = self.get_session(body)
            if session.source == 'game_native':
                self.game_watch = None
                self.closed_game = None
            session.pause(body.reason)
            return self.state(True)

    def resume(self, body: DuelCommand):
        with self.monitor.lock, self.lock:
            session = self.get_session(body)
            if session.source == 'game_native':
                raise HTTPException(409, 'Encerre esta ficha antes de compartilhar a janela.')
            if session.detected_result:
                raise HTTPException(409, 'Confirme o resultado do duelo antes de retomar a leitura.')
            session.resume(self.clock())
            return self.state(True)

    def discard(self, body: DuelCommand):
        with self.monitor.lock, self.lock:
            session = self.get_session(body)
            self.close_active_session(session)
            log_event("info", "duel", "tracker_discarded", "Ficha de duelo descartada.",
                      source=session.source, event_count=len(session.events), duel_session=session.id)
            return self.state(True)

    def close_active_session(self, session):
        self.active = None
        if self.game_watch and session.source == 'game_native' and not session.game_ended:
            self.closed_game = ClosedGameDuel(session.game_identity, session.visible.get('turn'))

    def annotate(self, body: AnnotateDuel):
        text, card, target = (' '.join((value or '').split()) for value in (body.text, body.card, body.target))
        if any(value and not value.isprintable() for value in (text, card, target)):
            raise HTTPException(422, 'Use apenas texto legível para descrever a jogada.')
        if body.kind == 'set_card' and (text or card or target or body.position):
            raise HTTPException(422, 'Cartas baixadas são registradas sem nome ou efeito.')
        if body.kind == 'effect' and not text:
            raise HTTPException(422, 'Descreva brevemente o efeito público observado.')
        if ((text and body.kind != 'effect') or (target and body.kind != 'attack')
                or ((body.position is not None) != (body.kind == 'summon'))
                or (bool(card) != (body.kind not in ('set_card', 'effect')))):
            raise HTTPException(422, 'Preencha os dados da jogada observada.')
        detail = {'value': text or None}
        for key, name in (('card', card), ('target', target)):
            if name:
                match = self.card_names.get(normalize(name))
                detail[key] = match['name'] if match else name
                if match:
                    detail[f'{key}_id'] = match['id']
        if body.position is not None:
            detail['position'] = body.position
        with self.monitor.lock, self.lock:
            self.get_session(body).add_annotation(body, detail, self.clock())
            return self.state(True)

    def observe(self, body: ObserveFrame):
        with self.monitor.lock, self.lock:
            session = self.get_session(body)
            if session.source != 'window_ocr' or not session.armed or session.observing:
                return self.state(True)
            generation = session.generation
            enforce_png(body.regions)
            session.observing = True
        try:
            recognized = self.recognize(body.regions, body.language)
        except RecognitionUnavailable:
            recognized = None
        except BaseException:
            with self.lock:
                session.observing = False
            raise
        with self.monitor.lock, self.lock:
            session.observing = False
            if session is self.active and session.generation == generation and session.profile == self.profile():
                if recognized is None:
                    session.pause('ocr_unavailable')
                else:
                    recognized = {key: recognized.get(key) for key in body.regions}
                    recognized['revealed_card'] = self.card_names.get(normalize(recognized.get('revealed_card')))
                    session.read(recognized, self.clock())
            return self.state(True)

    def observe_board(self, body: ObserveBoard):
        with self.monitor.lock, self.lock:
            session = self.get_session(body)
            if session.source != 'game_native' or not session.armed:
                raise HTTPException(409, 'O campo precisa de um duelo offline em andamento.')
            if session.board_observing:
                return self.state(True)
            generation = session.generation
            stamp = self.clock()
            context = session.event_context(stamp)
            session.board_observing = True
        try:
            board, positions = read_board_frame(body.frame)
        except BaseException:
            with self.lock:
                session.board_observing = False
            raise
        with self.monitor.lock, self.lock:
            session.board_observing = False
            if (session is self.active and session.generation == generation and session.profile == self.profile()
                    and self.clock() - stamp <= BOARD_TIMEOUT):
                session.read_board(board, positions, stamp, context)
            return self.state(True)

    def observe_highlight(self, body: ObserveHighlight):
        mask = highlight_mask(body.highlight)
        signature = (int.from_bytes(mask.convert('1', dither=Image.Dither.NONE).tobytes(), 'big')
                     if mask else None)
        with self.monitor.lock, self.lock:
            session = self.get_session(body)
            if session.source != 'game_native' or not session.armed:
                raise HTTPException(409, 'O nome da carta precisa de um duelo offline em andamento.')
            stamp = self.clock()
            if session.highlight_observing or stamp < session.highlight_retry_at:
                return self.state(True)
            observed = session.highlight_reading
            same = False
            if observed and stamp - observed[1] <= BOARD_TIMEOUT:
                previous = observed[0]
                same = (signature == previous or (signature is not None and previous is not None
                                                  and (signature ^ previous).bit_count() <= 24))
            if same and signature is None:
                session.highlight_card = None
            processed = same and observed[2]
            session.highlight_reading = (signature, stamp, processed)
            if not same or signature is None or processed:
                return self.state(True)
            generation = session.generation
            at = now()
            context = session.event_context(stamp)
            session.highlight_observing = True
        try:
            recognized = self.recognize(highlight_for_ocr(mask, body.highlight), body.language)
        except RecognitionUnavailable:
            recognized = None
        except BaseException:
            with self.lock:
                session.highlight_observing = False
            raise
        with self.monitor.lock, self.lock:
            session.highlight_observing = False
            if session is self.active and session.generation == generation and session.profile == self.profile():
                if recognized is None:
                    session.highlight_retry_at = self.clock() + 10
                else:
                    session.highlight_reading = (signature, self.clock(), True)
                    matches = {}
                    for key in ('revealed_card', 'raw_title'):
                        card = self.card_names.get(normalize(recognized.get(key)))
                        if card is not None:
                            matches[card['id']] = card
                    if len(matches) == 1 and self.clock() - stamp <= BOARD_TIMEOUT:
                        card = next(iter(matches.values()))
                        if card != session.highlight_card:
                            session.events.append({'kind': 'revealed_card', 'value': card,
                                                   'at': at, 'source': 'card_panel', **context})
                            session.highlight_card = card
                            log_event('debug', 'duel', 'visible_card_identified', 'Nome de carta lido pela visão.',
                                      duel_session=session.id)
            return self.state(True)

    def finish(self, body: FinishDuel):
        with self.monitor.lock, self.lock, self.connect() as db:
            profile = self.profile(body.profile)
            row = db.execute('SELECT result, payload FROM duels WHERE profile=? AND id=?', (profile, body.session_id)).fetchone()
            if row:
                if row['result'] != body.result:
                    raise HTTPException(409, 'O resultado desta sessão já foi registrado.')
                return json.loads(row['payload'])
            session = self.get_session(body)
            finished = now()
            duel = {'id': session.id, 'source': SOURCE, 'started_at': session.started_at, 'finished_at': finished,
                    **session.context, 'live_source': session.source, 'result': body.result, 'detected_result': session.detected_result,
                    'result_source': 'ocr_confirmed' if body.result == session.detected_result else 'user_confirmed',
                    'last_observed': session.visible, 'events': session.events,
                    'damage_taken': None, 'damage_dealt': None, 'maximum_damage': None}
            db.execute('INSERT INTO duels VALUES (?,?,?,?,?,?,?,?,?,?)',
                       (profile, session.id, session.started_at, finished, duel['mode'], duel['opponent_id'],
                        duel['played_as_id'], duel['deck_version'], body.result, json.dumps(duel, ensure_ascii=False)))
            db.commit()
            self.close_active_session(session)
            self.monitor.revision += 1
            log_event("info", "duel", "tracker_finalized", "Resultado do duelo registrado.",
                      source=session.source, mode=duel["mode"], result=body.result,
                      event_count=len(session.events), duel_session=session.id)
            return duel

    def journal(self, limit, before, deck=None, mode=None, result=None):
        with self.monitor.lock, self.connect() as db:
            profile = self.profile()
            clauses, params = ['profile=?'], [profile]
            for value, clause in ((before, 'rowid < ?'), (mode, 'mode=?'), (result, 'result=?')):
                if value is not None:
                    clauses.append(clause)
                    params.append(value)
            if deck == 'unassigned':
                clauses.append('deck_version IS NULL')
            elif deck is not None:
                clauses.append("json_extract(payload, '$.deck_key')=?")
                params.append(deck)
            where = ' AND '.join(clauses)
            rows = db.execute(f'SELECT rowid, payload FROM duels WHERE {where} ORDER BY rowid DESC LIMIT ?',
                              (*params, limit + 1)).fetchall()
        return {'source': SOURCE, 'profile': profile, 'items': [json.loads(row['payload']) for row in rows[:limit]],
                'next_before': rows[limit - 1]['rowid'] if len(rows) > limit else None}

    def assign_deck(self, duel_id, body: JournalDeckAssignment):
        with self.monitor.lock, self.lock, self.connect() as db:
            profile = self.profile(body.profile)
            row = db.execute('SELECT payload FROM duels WHERE profile=? AND id=?', (profile, duel_id)).fetchone()
            if row is None:
                raise HTTPException(404, 'Partida não encontrada neste perfil.')
            duel = json.loads(row['payload'])
            requested = body.deck
            current = duel.get('deck_key')
            if requested == 'story' and current and current.startswith('story-'):
                requested = current
            if requested is not None and requested == current:
                return duel  # Keep the recorded composition even if the named slot changed afterwards.
            association = self.selected_deck(requested, duel['mode'], duel.get('series'), duel.get('slot'))
            if all(duel.get(key) == value for key, value in association.items()):
                return duel
            duel.update(association)
            db.execute('UPDATE duels SET deck_version=?, payload=? WHERE profile=? AND id=?',
                       (duel['deck_version'], json.dumps(duel, ensure_ascii=False), profile, duel_id))
            db.commit()
            self.monitor.revision += 1
            log_event('info', 'duel', 'journal_deck_updated', 'Vínculo de baralho atualizado no histórico.',
                      status='assigned' if requested is not None else 'cleared', duel_session=duel_id)
            return duel

    def gallery_win_ids(self, profile):
        if not self.preferences(profile)['gallery']:
            return set()
        with self.connect() as db:
            return {row['opponent_id'] for row in db.execute(
                "SELECT DISTINCT opponent_id FROM duels WHERE profile=? AND result='win' AND opponent_id IS NOT NULL", (profile,))}

    def last_gallery_win(self, profile):
        with self.connect() as db:
            return db.execute('''SELECT d.opponent_id, d.finished_at FROM duels d
                JOIN preferences p ON p.profile=d.profile AND p.gallery=1
                WHERE d.profile=? AND d.result='win' AND d.opponent_id IS NOT NULL
                ORDER BY d.finished_at DESC, d.rowid DESC LIMIT 1''', (profile,)).fetchone()

    def gallery_stats(self, profile, character_id):
        if not self.preferences(profile)['gallery']:
            return None
        with self.connect() as db:
            rows = db.execute('SELECT opponent_id, played_as_id, result FROM duels '
                              'WHERE profile=? AND (opponent_id=? OR played_as_id=?)',
                              (profile, character_id, character_id)).fetchall()
        return {'source': SOURCE, 'against': tally(row['result'] for row in rows if row['opponent_id'] == character_id),
                'played_as': tally(row['result'] for row in rows if row['played_as_id'] == character_id)}

    def statistics_for(self, profile):
        with self.connect() as db:
            rows = db.execute('SELECT mode, opponent_id, deck_version, finished_at, result, '
                              "json_extract(payload, '$.opponent') AS opponent, json_extract(payload, '$.deck_name') AS deck_name, "
                              "json_extract(payload, '$.deck_key') AS deck_key, json_extract(payload, '$.deck_source') AS deck_source "
                              'FROM duels WHERE profile=? ORDER BY finished_at, id', (profile,)).fetchall()
        modes, opponents, decks, periods = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
        for row in rows:
            modes[row['mode']].append(row)
            periods[(row['finished_at'][:7], row['mode'])].append(row['result'])
            if row['opponent_id'] is not None:
                opponents[row['opponent_id']].append(row)
            if row['deck_version'] is not None:
                decks[row['deck_key'], row['deck_version']].append(row)

        def groups(items, key, name=None):
            results = [{key: identity, **({name: group[-1][name]} if name else {}),
                        **tally(row['result'] for row in group)} for identity, group in items.items()]
            return sorted(results, key=lambda row: (-row['played'], row[key]))

        deck_stats = []
        for (key, version), group in decks.items():
            deck_modes, deck_opponents = defaultdict(list), defaultdict(list)
            for row in group:
                deck_modes[row['mode']].append(row)
                if row['opponent_id'] is not None:
                    deck_opponents[row['opponent_id']].append(row)
            sources = {row['deck_source'] for row in group}
            deck_stats.append({'deck_key': key, 'deck_version': version, 'deck_name': group[-1]['deck_name'],
                               'deck_source': next(iter(sources)) if len(sources) == 1 else 'mixed',
                               'by_mode': groups(deck_modes, 'mode'),
                               'by_opponent': groups(deck_opponents, 'opponent_id', 'opponent'),
                               **tally(row['result'] for row in group)})
        deck_stats.sort(key=lambda row: (-row['played'], row['deck_name'] or '', row['deck_key'] or '', row['deck_version']))
        return {'source': SOURCE, 'from': rows[0]['finished_at'] if rows else None,
                'through': rows[-1]['finished_at'] if rows else None, 'total': tally(row['result'] for row in rows),
                'by_mode': groups(modes, 'mode'), 'by_opponent': groups(opponents, 'opponent_id', 'opponent'),
                'by_deck': deck_stats,
                'by_mode_period': [{'period': month, 'mode': mode, **tally(periods[month, mode])}
                                   for month, mode in sorted(periods)]}


def register_duel_tracker(app, monitor, catalog, *, recognize=None, clock=time.monotonic, game_reader=None):
    tracker = app.state.duel_tracker = DuelTracker(monitor, catalog, recognize, clock, game_reader,
                                                  records=getattr(app.state, 'records', None))
    prefix = '/api/duel-tracker'

    def local(request: Request):
        if not getattr(request.state, 'is_local', False):
            raise HTTPException(403, 'Esta ação precisa ser feita no computador do Companion.')

    @app.get(prefix + '/state')
    def state(request: Request):
        return tracker.state(getattr(request.state, 'is_local', False))

    @app.get(prefix + '/journal', dependencies=[Depends(local)])
    def journal(limit: int = Query(20, ge=1, le=50), before: int | None = Query(None, ge=1),
                deck: str | None = Query(None, pattern=JOURNAL_DECK_KEY, max_length=80),
                mode: JournalMode | None = None, result: Result | None = None):
        return tracker.journal(limit, before, deck, mode, result)

    @app.put(prefix + '/journal/{duel_id}/deck', dependencies=[Depends(local)])
    def assign_deck(duel_id: Annotated[str, ApiPath(pattern=r'^[a-f0-9]{32}$')], body: JournalDeckAssignment):
        return tracker.assign_deck(duel_id, body)

    async def capture_body(request, model, limit):
        data = bytearray()
        async for chunk in request.stream():
            if len(data) + len(chunk) > limit + 1024:
                raise HTTPException(413, 'O recorte excede o tamanho permitido.')
            data.extend(chunk)
        try:
            return model.model_validate_json(data)
        except ValidationError:
            raise HTTPException(422, 'Envie um recorte válido do duelo ativo.') from None

    @app.post(prefix + '/observe-board', dependencies=[Depends(local)])
    async def observe_board(request: Request):
        body = await capture_body(request, ObserveBoard, BOARD_FRAME_LIMIT)
        return await run_in_threadpool(tracker.observe_board, body)

    @app.post(prefix + '/observe-highlight', dependencies=[Depends(local)])
    async def observe_highlight(request: Request):
        body = await capture_body(request, ObserveHighlight, HIGHLIGHT_LIMIT)
        return await run_in_threadpool(tracker.observe_highlight, body)

    for path, method, handler in (
        ('/options', 'GET', tracker.options), ('/preferences', 'PUT', tracker.update_preferences),
        ('/start', 'POST', tracker.start), ('/game-track', 'POST', tracker.track_game),
        ('/observe', 'POST', tracker.observe), ('/pause', 'POST', tracker.pause),
        ('/resume', 'POST', tracker.resume), ('/finish', 'POST', tracker.finish), ('/discard', 'POST', tracker.discard),
        ('/annotate', 'POST', tracker.annotate),
    ):
        app.add_api_route(prefix + path, handler, methods=[method], dependencies=[Depends(local)])
