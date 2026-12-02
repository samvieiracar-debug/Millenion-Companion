"""Reference cases for recognition of public duel-board zones."""

from io import BytesIO
from pathlib import Path
import unittest

from PIL import Image, ImageDraw

from field_vision import BOARD_SIZE, ROWS, SEAMS, _monster_position, read_board, read_board_details


FIXTURES = Path(__file__).resolve().parent.parent / 'tracker-hud-qa'


class BoardVisionTests(unittest.TestCase):
    def browser_crop(self, number, size):
        path = FIXTURES / f'steam-hud-{number}.jpg'
        if not path.is_file():
            self.skipTest('Steam HUD reference screenshots are kept outside the package')
        with Image.open(path) as source:
            frame = source.convert('RGB')
        if frame.size != size:
            frame = frame.resize(size, Image.Resampling.LANCZOS)
        width, height = size
        extent = (520 * width / 1920, 150 * height / 1080, 1400 * width / 1920, 825 * height / 1080)
        cropped = frame.transform(BOARD_SIZE, Image.Transform.EXTENT, extent, Image.Resampling.BILINEAR)
        ImageDraw.Draw(cropped).rectangle((0, 0, BOARD_SIZE[0] - 1, 13), fill='black')
        with BytesIO() as data:
            cropped.save(data, format='JPEG', quality=78)
            data.seek(0)
            with Image.open(data) as jpeg:
                return jpeg.copy()

    def test_rejects_non_board_images(self):
        self.assertIsNone(read_board(Image.new('RGB', (480, 270), 'black')))
        self.assertIsNone(read_board(Image.new('RGB', BOARD_SIZE, '#789cad')))
        bands = Image.new('RGB', BOARD_SIZE, '#193cc8')
        ImageDraw.Draw(bands).rectangle((0, 0, 879, 240), fill='#bd3a26')
        self.assertIsNone(read_board(bands))

    def test_synthetic_grid_detects_one_back_and_leaves_other_slots_empty(self):
        frame = Image.new('RGB', BOARD_SIZE, '#6a7a77')
        draw = ImageDraw.Draw(frame)
        for _, row, columns in ROWS:
            top, far = SEAMS[row]
            bottom, near = SEAMS[row + 1]
            for column in columns:
                corners = ((far[column] - 520, top - 150), (near[column] - 520, bottom - 150),
                           (near[column + 1] - 520, bottom - 150), (far[column + 1] - 520, top - 150))
                draw.polygon(corners, fill='#9caba9')
                draw.line((*corners, corners[0]), fill='#be4936' if row < 2 else '#2978dd', width=5)

        # A stylized test surface reproduces the ring and dark center of a card back.
        left, top, right, bottom = (401, 22, 479, 103)
        draw.rectangle((left, top, right, bottom), fill='#603514', outline='#e8aa55')
        for inset in range(3, 28, 3):
            draw.ellipse((left + inset, top + inset, right - inset, bottom - inset), outline='#ef8f31', width=2)
        draw.ellipse((left + 20, top + 19, right - 20, bottom - 19), fill='#070502')

        board = read_board(frame)
        self.assertIsNotNone(board)
        self.assertEqual(board['opponent_spells'], ['empty', 'empty', 'face_down', 'empty', 'empty'])
        for name in ('opponent_monsters', 'extra', 'player_monsters', 'player_spells'):
            self.assertEqual(set(board[name]), {'empty'})

    def test_recovers_clean_board_and_reversed_card_geometry(self):
        expected = {
            'opponent_spells': ['empty', 'empty', 'face_down', 'empty', 'empty'],
            'opponent_monsters': ['empty', 'face_down', 'occupied', 'empty', 'empty'],
            'extra': ['empty', 'empty'],
            'player_monsters': ['empty', 'occupied', 'occupied', 'face_down', 'empty'],
            'player_spells': ['face_up', 'empty', 'face_up', 'empty', 'empty'],
        }
        for size in ((1920, 1080), (1280, 720)):
            with self.subTest(size=size):
                self.assertEqual(read_board(self.browser_crop(1, size)), expected)

    def test_does_not_announce_cards_under_pendulum_effect(self):
        for size in ((1920, 1080), (1280, 720), (960, 540)):
            with self.subTest(size=size):
                board = read_board(self.browser_crop(5, size))
                self.assertEqual(board['opponent_spells'][1:3], ['face_down', 'face_down'])
                self.assertEqual(board['player_spells'], [None] * 5)

    def test_monster_position_requires_one_active_stat_on_a_visible_plate(self):
        for row, top in ((1, 1), (3, 49)):
            for position, offset in (('attack', 1), ('defense', 8)):
                with self.subTest(row=row, position=position):
                    tile = Image.new('RGB', (64, 64), '#294364')
                    draw = ImageDraw.Draw(tile)
                    draw.rectangle((2, top, 61, top + 13), fill='#ddd3ce')
                    draw.ellipse((3, top + 2, 14, top + 11), fill='#df924e')
                    for x in (21, 32, 43):
                        draw.rectangle((x, top + offset, x + 2, top + offset + 4), fill='#221e1b')
                    self.assertEqual(_monster_position(tile, row), position)
                    draw.rectangle((22, top, 24, top + 13), fill='#221e1b')
                    draw.rectangle((27, top, 30, top + 13), fill='#221e1b')
                    self.assertIsNone(_monster_position(tile, row))

    def test_reference_positions_do_not_expose_hidden_cards(self):
        zones, positions = read_board_details(self.browser_crop(1, (1920, 1080)))
        self.assertEqual(zones['opponent_monsters'][1:3], ['face_down', 'face_up'])
        self.assertEqual(positions['opponent_monsters'][1:3], [None, 'attack'])
        self.assertEqual(positions['player_monsters'][1:4], ['attack', 'defense', None])

    def test_ignores_large_card_preview_covering_seams(self):
        for size in ((1920, 1080), (1280, 720)):
            with self.subTest(size=size):
                board = read_board(self.browser_crop(6, size))
                if board is not None:
                    for row in board.values():
                        self.assertLessEqual(set(row), {None, 'empty'})


if __name__ == '__main__':
    unittest.main()
