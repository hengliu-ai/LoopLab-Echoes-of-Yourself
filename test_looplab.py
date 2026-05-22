"""Unit tests for LoopLab.

Run with:  python -m unittest test_looplab.py
"""

import os
import tempfile
import unittest

from level import Level, load_level, door_button
from looplab import Game


LEVEL1_PATH = os.path.join(os.path.dirname(__file__), "levels", "level1.txt")
LEVEL2_PATH = os.path.join(os.path.dirname(__file__), "levels", "level2.txt")
LEVEL3_PATH = os.path.join(os.path.dirname(__file__), "levels", "level3.txt")
LEVEL4_PATH = os.path.join(os.path.dirname(__file__), "levels", "level4.txt")
LEVEL5_PATH = os.path.join(os.path.dirname(__file__), "levels", "level5.txt")


def write_temp_level(content):
    """Write content to a temp .txt file and return its path. Caller deletes it."""
    fd, path = tempfile.mkstemp(suffix=".txt", text=True)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(content)
    return path


class TestLoadLevel(unittest.TestCase):

    def test_load_level_ok(self):
        level = load_level(LEVEL1_PATH)
        self.assertIsInstance(level, Level)
        self.assertEqual(level.name, "First Loop")
        self.assertEqual(level.max_steps, 6)
        self.assertEqual(level.player_start, (1, 1))
        self.assertEqual(level.rows, 5)
        self.assertEqual(level.cols, 9)
        self.assertEqual(level.base_map[1][4], "B")
        self.assertEqual(level.base_map[3][4], "b")
        self.assertEqual(level.base_map[3][5], "E")

    def test_load_level_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            load_level("levels/does_not_exist.txt")

    def test_load_level_missing_exit(self):
        content = (
            "name: Broken\n"
            "max_steps: 6\n"
            "start: 1,1\n"
            "#########\n"
            "#...B...#\n"
            "#...#...#\n"
            "#...+...#\n"
            "#########\n"
        )
        path = write_temp_level(content)
        try:
            with self.assertRaises(ValueError):
                load_level(path)
        finally:
            os.remove(path)

    def test_load_level2_ok(self):
        level = load_level(LEVEL2_PATH)
        self.assertEqual(level.name, "Down and Around")
        self.assertEqual(level.max_steps, 9)
        self.assertEqual(level.player_start, (1, 1))
        self.assertEqual(level.base_map[5][1], "B")
        self.assertEqual(level.base_map[5][3], "b")
        self.assertEqual(level.base_map[5][6], "E")

    def test_start_position_inside_wall_rejected(self):
        content = (
            "name: Bad Start\n"
            "max_steps: 6\n"
            "start: 0,0\n"
            "#########\n"
            "#...B...#\n"
            "#...#...#\n"
            "#...+E..#\n"
            "#########\n"
        )
        path = write_temp_level(content)
        try:
            with self.assertRaises(ValueError):
                load_level(path)
        finally:
            os.remove(path)

    def test_door_button_mapping(self):
        self.assertEqual(door_button("+"), "B")
        self.assertEqual(door_button("b"), "B")
        self.assertEqual(door_button("c"), "C")
        self.assertIsNone(door_button("#"))
        self.assertIsNone(door_button("."))
        self.assertIsNone(door_button("B"))
        self.assertIsNone(door_button("E"))

    def test_load_level_door_without_button_rejected(self):
        # Door 'c' present but no 'C' button anywhere — should be rejected.
        content = (
            "name: Orphan Door\n"
            "max_steps: 6\n"
            "start: 1,1\n"
            "#######\n"
            "#..B..#\n"
            "#..c..#\n"
            "#..E..#\n"
            "#######\n"
        )
        path = write_temp_level(content)
        try:
            with self.assertRaises(ValueError):
                load_level(path)
        finally:
            os.remove(path)


class TestGameMechanics(unittest.TestCase):

    def setUp(self):
        self.level = load_level(LEVEL1_PATH)
        self.game = Game(self.level)

    def test_is_blocked_wall_closed_door_open_door(self):
        # Wall in border row
        self.assertTrue(self.game.is_blocked(0, 0))
        # Wall in interior (2,4)
        self.assertTrue(self.game.is_blocked(2, 4))
        # Empty floor is not blocked
        self.assertFalse(self.game.is_blocked(1, 1))
        # Closed door blocks when no one is on the button
        self.assertTrue(self.game.is_blocked(3, 4))
        # Place player on button and the same door becomes passable
        self.game.player_pos = (1, 4)
        self.assertFalse(self.game.is_blocked(3, 4))

    def test_try_move_into_wall_stays_put_but_records_action(self):
        # Player at (1,1); moving W lands on (0,1) which is wall '#'
        self.assertEqual(self.game.player_pos, (1, 1))
        self.game.move_player("W")
        self.assertEqual(self.game.player_pos, (1, 1))
        self.assertEqual(self.game.current_actions, ["W"])

    def test_shadow_press_button_opens_door(self):
        # No shadow yet, door is blocked
        self.assertFalse(self.game.is_button_pressed("B"))
        self.assertTrue(self.game.is_blocked(3, 4))
        # Put shadow on the button — door should open even though player is not on it
        self.game.shadow_pos = (1, 4)
        self.assertTrue(self.game.is_button_pressed("B"))
        self.assertFalse(self.game.is_blocked(3, 4))

    def test_full_loop1_then_loop2_win(self):
        # Loop 1: DDDWWW (drives player to button, then wall-hit padding)
        for cmd in "DDDWWW":
            won = self.game.step(cmd)
            self.assertFalse(won, "Should not win during Loop 1")
        self.assertEqual(self.game.player_pos, (1, 4))
        self.assertEqual(
            self.game.current_actions, ["D", "D", "D", "W", "W", "W"]
        )

        # Loop boundary
        self.game.end_loop()
        self.assertEqual(self.game.loop_count, 2)
        self.assertEqual(self.game.player_pos, (1, 1))
        self.assertEqual(self.game.shadow_pos, (1, 1))
        self.assertEqual(
            self.game.previous_actions, ["D", "D", "D", "W", "W", "W"]
        )

        # Loop 2: SSDDDD — last step lands player on exit (3,5)
        won = False
        for cmd in "SSDDDD":
            won = self.game.step(cmd)
            if won:
                break
        self.assertTrue(won, "Loop 2 SSDDDD should reach the exit")
        self.assertEqual(self.game.player_pos, (3, 5))
        self.assertEqual(self.game.total_steps, 12)

    def test_full_level2_win(self):
        # Level 2: longer path, shadow holds button while player crosses door at (5,3)
        level2 = load_level(LEVEL2_PATH)
        game2 = Game(level2)
        # Loop 1: 9 S's (4 walks to button + 5 wall hits at south border)
        for cmd in "SSSSSSSSS":
            self.assertFalse(game2.step(cmd))
        self.assertEqual(game2.player_pos, (5, 1))
        game2.end_loop()
        # Loop 2: walk down with shadow, then right through door to exit
        won = False
        for cmd in "SSSSDDDDD":
            won = game2.step(cmd)
            if won:
                break
        self.assertTrue(won, "Loop 2 SSSSDDDDD should reach the exit")
        self.assertEqual(game2.player_pos, (5, 6))

    def test_full_level3_win_left_button(self):
        # Level 3 (Standoff): two buttons; pick the left one.
        level3 = load_level(LEVEL3_PATH)
        game3 = Game(level3)
        # Loop 1: 3 lefts + 1 down to reach button, then 2 wall-hits on the west border.
        for cmd in "AAASAA":
            self.assertFalse(game3.step(cmd))
        self.assertEqual(game3.player_pos, (2, 1))
        game3.end_loop()
        # Loop 2: straight down. One step blocks at the door waiting for shadow.
        won = False
        for cmd in "SSSSSS":
            won = game3.step(cmd)
            if won:
                break
        self.assertTrue(won, "Loop 2 SSSSSS should reach the exit via the door")
        self.assertEqual(game3.player_pos, (5, 4))

    def test_full_level3_win_right_button_mirror(self):
        # Mirror: pick the right button instead — same Loop 2 path still wins.
        level3 = load_level(LEVEL3_PATH)
        game3 = Game(level3)
        for cmd in "DDDSDD":
            self.assertFalse(game3.step(cmd))
        self.assertEqual(game3.player_pos, (2, 7))
        game3.end_loop()
        won = False
        for cmd in "SSSSSS":
            won = game3.step(cmd)
            if won:
                break
        self.assertTrue(won, "Mirror Loop 1 also unlocks the door for the same Loop 2")

    def test_full_level4_win_with_implicit_wait(self):
        # Level 4 (The Wait): shadow takes 6 steps to reach the button, so the
        # player is blocked at the closed door for 4 steps before crossing.
        level4 = load_level(LEVEL4_PATH)
        game4 = Game(level4)
        # Loop 1: 6 rights to reach the button, then 1 wall-hit on the north border.
        for cmd in "DDDDDDW":
            self.assertFalse(game4.step(cmd))
        self.assertEqual(game4.player_pos, (1, 7))
        game4.end_loop()
        # Loop 2: 7 souths. Player physically moves only at steps 1, 6 and 7;
        # steps 2-5 are recorded but blocked by the still-closed door.
        won = False
        for index, cmd in enumerate("SSSSSSS", start=1):
            won = game4.step(cmd)
            if index == 1:
                self.assertEqual(game4.player_pos, (2, 1))
            elif 2 <= index <= 5:
                self.assertEqual(game4.player_pos, (2, 1),
                    f"step {index} should be blocked at the closed door")
            if won:
                break
        self.assertTrue(won, "Player should reach the exit after the implicit wait")
        self.assertEqual(game4.player_pos, (4, 1))

    def test_full_level5_cooperative_win(self):
        # Level 5 (Teamwork): shadow holds button B (door b), and the player
        # opens door c by pressing button C right next to it (press-and-cross).
        level5 = load_level(LEVEL5_PATH)
        game5 = Game(level5)
        # Loop 1: 2 rights to reach button B, then wall-hits to stay on it.
        for cmd in "DDWWWWW":
            self.assertFalse(game5.step(cmd))
        self.assertEqual(game5.player_pos, (1, 3))
        game5.end_loop()
        # Loop 2: cross door b (shadow holds B), reach C, then step through c to exit.
        won = False
        for cmd in "SSSDDDD":
            won = game5.step(cmd)
            if won:
                break
        self.assertTrue(won, "Player should escape using shadow's button B and own button C")
        self.assertEqual(game5.player_pos, (4, 5))

    def test_two_buttons_open_only_their_own_doors(self):
        # In Level 5, pressing B must NOT open door c, and vice versa.
        level5 = load_level(LEVEL5_PATH)
        game5 = Game(level5)
        # Put shadow on button B (1,3); door b (3,1) opens, door c (4,4) stays shut.
        game5.shadow_pos = (1, 3)
        self.assertTrue(game5.is_button_pressed("B"))
        self.assertFalse(game5.is_button_pressed("C"))
        self.assertFalse(game5.is_blocked(3, 1))   # door b open
        self.assertTrue(game5.is_blocked(4, 4))    # door c still closed


if __name__ == "__main__":
    unittest.main()
