"""Level data and file loading for LoopLab.

A level file has three metadata lines (name, max_steps, start) followed by
the grid. Metadata order is flexible; the grid begins at the first line
that does not contain a colon.

Doors are paired with buttons: an uppercase letter is a button and its
matching lowercase letter is the door it opens (B opens b, C opens c, ...).
The legacy '+' tile is treated as a door for button 'B'.
"""


def door_button(tile):
    """Return the button char that opens this door tile, or None if it isn't a door."""
    if tile == "+":
        return "B"
    if tile.isalpha() and tile.islower():
        return tile.upper()
    return None


def is_button(tile):
    """True if the tile is a button (an uppercase letter other than the exit 'E')."""
    return tile.isalpha() and tile.isupper() and tile != "E"


class Level:
    """Static data for one level: name, grid, player start, and max steps per loop."""

    def __init__(self, name, base_map, player_start, max_steps):
        self.name = name
        self.base_map = base_map
        self.player_start = player_start
        self.max_steps = max_steps

    @property
    def rows(self):
        return len(self.base_map)

    @property
    def cols(self):
        return len(self.base_map[0]) if self.base_map else 0


def load_level(file_path):
    """Parse a level file and return a Level. Raises FileNotFoundError or ValueError."""
    with open(file_path, "r", encoding="utf-8") as f:
        lines = [line.rstrip("\n") for line in f]

    while lines and lines[-1].strip() == "":
        lines.pop()

    metadata = {}
    grid_start = None
    for i, line in enumerate(lines):
        if line.strip() == "":
            continue
        if ":" in line and not line.startswith("#"):
            key, _, value = line.partition(":")
            metadata[key.strip().lower()] = value.strip()
        else:
            grid_start = i
            break

    if grid_start is None:
        raise ValueError("Level file has no grid")

    grid_lines = [line for line in lines[grid_start:] if line.strip() != ""]
    if not grid_lines:
        raise ValueError("Level file has no grid")

    width = len(grid_lines[0])
    for row_index, row in enumerate(grid_lines):
        if len(row) != width:
            raise ValueError(
                f"Grid row {row_index} has width {len(row)}, expected {width}"
            )

    base_map = [list(row) for row in grid_lines]

    for key in ("name", "max_steps", "start"):
        if key not in metadata:
            raise ValueError(f"Missing '{key}' in level metadata")

    try:
        max_steps = int(metadata["max_steps"])
    except ValueError as exc:
        raise ValueError(
            f"max_steps must be an integer, got {metadata['max_steps']!r}"
        ) from exc
    if max_steps <= 0:
        raise ValueError("max_steps must be positive")

    try:
        row_str, col_str = metadata["start"].split(",")
        start = (int(row_str), int(col_str))
    except ValueError as exc:
        raise ValueError(
            f"start must be 'row,col', got {metadata['start']!r}"
        ) from exc

    if not (0 <= start[0] < len(base_map) and 0 <= start[1] < width):
        raise ValueError(f"start {start} is outside the grid")
    if base_map[start[0]][start[1]] in ("#", "+"):
        raise ValueError(
            f"start {start} is on impassable tile {base_map[start[0]][start[1]]!r}"
        )

    flat = "".join("".join(row) for row in base_map)
    if "E" not in flat:
        raise ValueError("Level must contain an exit 'E'")
    door_chars = {ch for ch in flat if door_button(ch) is not None}
    if not door_chars:
        raise ValueError("Level must contain at least one door ('+' or a lowercase letter)")
    for door in door_chars:
        button = door_button(door)
        if button not in flat:
            raise ValueError(f"Door '{door}' has no matching button '{button}'")

    return Level(
        name=metadata["name"],
        base_map=base_map,
        player_start=start,
        max_steps=max_steps,
    )
