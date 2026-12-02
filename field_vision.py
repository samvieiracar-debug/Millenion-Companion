"""Conservative visual reading of the visible Link Evolution field."""

from PIL import Image


BOARD_SIZE = (880, 675)
TILE_SIZE = 64
# Horizontal seams in the 1920×1080 duel view, from the far row to the near row.
# Keep the central extra slots and exclude the hand, piles and auxiliary zones.
SEAMS = (
    (165, (659, 779, 899, 1019, 1140, 1259)),
    (264, (646, 771, 896, 1023, 1149, 1275)),
    (376, (628, 755, 891, 1027, 1164, 1295)),
    (505, (595, 746, 886, 1031, 1173, 1318)),
    (650, (574, 731, 884, 1035, 1193, 1342)),
    (820, (543, 718, 880, 1042, 1208, 1371)),
)
ROWS = (
    ('opponent_spells', 0, range(5)),
    ('opponent_monsters', 1, range(5)),
    ('extra', 2, (1, 3)),
    ('player_monsters', 3, range(5)),
    ('player_spells', 4, range(5)),
)
PORTRAIT = (12, 5, 52, 59)
LANDSCAPE = (4, 16, 60, 49)
SEAM_BANDS = ((7, 0, 57, 5), (7, 59, 57, 64), (0, 5, 5, 59), (59, 5, 64, 59))
INTERIOR = ((5, 59), (16, 58), (5, 59), (4, 49), (5, 59))


def _tile(frame, row, column):
    top, far = SEAMS[row]
    bottom, near = SEAMS[row + 1]
    quadrilateral = (far[column] - 520, top - 150, near[column] - 520, bottom - 150,
                     near[column + 1] - 520, bottom - 150, far[column + 1] - 520, top - 150)
    return frame.transform((TILE_SIZE, TILE_SIZE), Image.Transform.QUAD, quadrilateral, Image.Resampling.BILINEAR)


def _rgb(tile):
    data = tile.tobytes()
    return zip(data[::3], data[1::3], data[2::3])


def _seams(tile, opponent):
    def team_pixel(red, green, blue):
        return red > green + 30 and red > blue + 14 if opponent else blue > red + 27 and blue > green + 16

    if max(high - low for low, high in tile.getextrema()) < 14:
        return 0
    return sum(
        sum(team_pixel(*pixel) for pixel in _rgb(tile.crop(box))) >= .15 * (box[2] - box[0]) * (box[3] - box[1])
        for box in SEAM_BANDS
    )


def _edges(tile):
    gray = tile.convert('L').tobytes()
    horizontal = [bytearray(TILE_SIZE) for _ in range(TILE_SIZE)]
    vertical = [bytearray(TILE_SIZE) for _ in range(TILE_SIZE)]
    for y in range(TILE_SIZE - 1):
        offset = y * TILE_SIZE
        for x in range(TILE_SIZE - 1):
            position = offset + x
            horizontal[y][x] = abs(gray[position] - gray[position + TILE_SIZE]) > 18
            vertical[x][y] = abs(gray[position] - gray[position + 1]) > 18
    return horizontal, vertical


def _visible_back(tile, landscape):
    left, top, right, bottom = LANDSCAPE if landscape else PORTRAIT
    pixels = _rgb(tile.crop((left, top, right, bottom)))
    width, height = right - left, bottom - top
    warm = 0
    dark = 0
    middle = 0
    for index, (red, green, blue) in enumerate(pixels):
        warm += red > green + 19 and green >= blue + 4
        row, column = divmod(index, width)
        if height // 3 <= row < height * 2 // 3 and width // 3 <= column < width * 2 // 3:
            dark += max(red, green, blue) < 71
            middle += 1
    return warm >= .39 * width * height and dark >= .65 * middle


def _card_outline(horizontal, vertical, row, landscape):
    if landscape:
        line_pairs = ((8, 56, 10, 19), (8, 56, 42, 53))
        edge_pairs = ((18, 43, 1, 10), (18, 43, 54, 63))
    else:
        start, end = ((16, 61) if row == 1 else (3, 53) if row == 3 else (4, 61))
        line_pairs = ((15, 49, start, start + 9), (15, 49, end - 10, end))
        edge_pairs = ((start + 9, end - 9, 8, 17), (start + 9, end - 9, 44, 56))

    def peak(edges, bounds):
        first, last, start, end = bounds
        return max(sum(edges[index][first:last]) for index in range(start, end)) / (last - first)

    return min(peak(horizontal, pair) for pair in line_pairs) >= .46 and min(peak(vertical, pair) for pair in edge_pairs) >= .40


def _front_description(tile):
    def pale_ratio(box):
        count = sum(red >= 145 and green >= 140 and blue >= 115 and max(red, green, blue) - min(red, green, blue) < 61
                    for red, green, blue in _rgb(tile.crop(box)))
        return count / ((box[2] - box[0]) * (box[3] - box[1]))

    # A verified near spell-card outline has a pale text box under the artwork.
    return pale_ratio((16, 45, 48, 54)) >= .70 and pale_ratio((16, 22, 48, 34)) <= .50


def _classify(tile, row, seams):
    if row != 2 and seams < 2:
        return None
    horizontal, vertical = _edges(tile)
    start, end = INTERIOR[row]
    texture = (sum(sum(line[5:58]) for line in horizontal[start:end])
               + sum(sum(line[start:end]) for line in vertical[5:58])) / (53 * (end - start))
    if texture <= (.075 if row == 2 else .06):
        _, brightest = tile.crop((16, 16, 48, 48)).convert('L').getextrema()
        if brightest < 45:
            return None
        return 'empty'
    if texture < .24:
        return None
    orientations = (False, True) if row in (1, 3) else (False,)
    if any(_visible_back(tile, landscape) for landscape in orientations):
        return 'face_down'
    if any(_card_outline(horizontal, vertical, row, landscape) for landscape in orientations):
        return 'face_up' if row == 4 and _front_description(tile) else 'occupied'
    return None


def _monster_position(tile, row):
    # The public stat plate uses dark glyphs for the active value and gray for
    # the inactive value. It stays upright even on the opponent's field.
    first, middle, last = (1, 8, 15) if row == 1 else (49, 56, 63)
    marker = sum(red >= 168 and 21 <= red - green <= 110 and green - blue >= 15
                 for red, green, blue in _rgb(tile.crop((2, first, 17, last))))
    if marker < 35:
        return None
    plate = tile.crop((20, first, 51, last))
    pale = 0
    dark_rows = []
    for y in range(plate.height):
        dark = 0
        for rgb in _rgb(plate.crop((0, y, plate.width, y + 1))):
            lightest, darkest = max(rgb), min(rgb)
            pale += darkest >= 140 and lightest - darkest <= 65
            dark += lightest < 85
        if dark >= 6:
            dark_rows.append(first + y)
    if pale < .48 * plate.width * plate.height or not 3 <= len(dark_rows) <= 7:
        return None
    if dark_rows[-1] - dark_rows[0] > len(dark_rows):
        return None
    center = sum(dark_rows) / len(dark_rows)
    if center < middle - 1:
        return 'attack'
    if center > middle + 1:
        return 'defense'
    return None


def _scan_board(frame, recognize_positions):
    if frame.size != BOARD_SIZE:
        return None
    frame = frame.convert('RGB')
    tiles = {name: [_tile(frame, row, column) for column in columns] for name, row, columns in ROWS}
    geometry = {name: [_seams(tile, row < 2) if row != 2 else 0 for tile in tiles[name]] for name, row, _ in ROWS}
    for zone in ('opponent', 'player'):
        anchors = sum(seams >= 2 for name in (f'{zone}_spells', f'{zone}_monsters') for seams in geometry[name])
        if anchors < 4:
            return None
    zones, positions = {}, {}
    for name, row, _ in ROWS:
        zones[name], positions[name] = [], []
        for tile, seams in zip(tiles[name], geometry[name]):
            kind = _classify(tile, row, seams)
            position = None
            if recognize_positions and kind == 'occupied' and row in (1, 3):
                position = _monster_position(tile, row)
            zones[name].append('face_up' if position else kind)
            positions[name].append(position)
    return zones, positions


def read_board_details(frame: Image.Image) -> tuple[dict, dict] | None:
    """Read visible zones and positions from the 880×675 board crop."""
    return _scan_board(frame, recognize_positions=True)


def read_board(frame: Image.Image) -> dict | None:
    """Read the legacy occupancy states in screen-left-to-right order."""
    details = _scan_board(frame, recognize_positions=False)
    return details[0] if details is not None else None
