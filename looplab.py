"""LoopLab: Echoes of Yourself — main game module.

A command-line time-loop puzzle game. The player has a limited number of moves
per loop; once a loop ends, the previous loop's actions become a "shadow" that
replays them. Use the shadow to hold buttons so the current player can pass
through doors and reach the exit.

Run with:  python3 looplab.py
"""

import os
import sys

from level import load_level, door_button, is_button


DIRECTIONS = {
    "W": (-1, 0),
    "S": (1, 0),
    "A": (0, -1),
    "D": (0, 1),
}


def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def show_intro():
    """Print the goal, controls and symbol legend once, then wait for Enter."""
    clear_screen()
    print("LoopLab: Echoes of Yourself")
    print("===========================")
    print()
    print("Cooperate with your past self to escape each level.")
    print()
    print("Each loop gives you a limited number of moves. When the loop resets,")
    print("your previous moves replay as a shadow (@). Use the shadow to hold")
    print("buttons down so you can pass through doors and reach the exit (E).")
    print()
    print("Controls:")
    print("  W / A / S / D   move up / left / down / right (one key, then Enter)")
    print("  R               restart the current level")
    print("  Q               quit")
    print()
    print("Map symbols:")
    print("  P   you                  @   your shadow (past self)")
    print("  B   button               #   wall")
    print("  +   closed door          -   open door")
    print("  E   exit")
    print()
    input("Press Enter to start...")


class Game:
    """Runtime state and main loop for a single level playthrough."""

    def __init__(self, level):
        self.level = level
        self.player_pos = level.player_start
        self.shadow_pos = None
        self.previous_actions = []
        self.current_actions = []
        self.step_count = 0
        self.loop_count = 1
        self.total_steps = 0
        self.won = False

    def is_button_pressed(self, button_char):
        """True if player or shadow is standing on a tile equal to button_char."""
        pr, pc = self.player_pos
        if self.level.base_map[pr][pc] == button_char:
            return True
        if self.shadow_pos is not None:
            sr, sc = self.shadow_pos
            if self.level.base_map[sr][sc] == button_char:
                return True
        return False

    def is_blocked(self, row, col):
        """True if (row, col) is a wall, out of bounds, or a door whose button is not pressed."""
        if not (0 <= row < self.level.rows and 0 <= col < self.level.cols):
            return True
        tile = self.level.base_map[row][col]
        if tile == "#":
            return True
        button = door_button(tile)
        if button is not None and not self.is_button_pressed(button):
            return True
        return False

    def try_move(self, pos, command):
        """Return the new position after one step in `command` direction, or `pos` if blocked."""
        dr, dc = DIRECTIONS[command]
        new_row, new_col = pos[0] + dr, pos[1] + dc
        if self.is_blocked(new_row, new_col):
            return pos
        return (new_row, new_col)

    def move_player(self, command):
        # Record the action even if the move is blocked — shadow must replay
        # the player's input faithfully, including wall-hit attempts.
        self.player_pos = self.try_move(self.player_pos, command)
        self.current_actions.append(command)

    def move_shadow(self):
        """Replay the previous loop's action at the current step index, if any remain."""
        if self.shadow_pos is None:
            return
        if self.step_count < len(self.previous_actions):
            command = self.previous_actions[self.step_count]
            self.shadow_pos = self.try_move(self.shadow_pos, command)

    def step(self, command):
        """One full step: shadow moves first, then player. Returns True if player won."""
        self.move_shadow()
        self.move_player(command)
        self.step_count += 1
        self.total_steps += 1
        return self.check_win()

    def check_win(self):
        """True if the current player is standing on the exit tile 'E'."""
        r, c = self.player_pos
        return self.level.base_map[r][c] == "E"

    def render_grid(self):
        """Return a 2D list copy of base_map with door state and P/@ overlaid.

        Every door is drawn uniformly: '+' when closed, '-' when open, no matter
        which button (b/c/...) controls it. The map file keeps the paired letters.
        """
        grid = [row[:] for row in self.level.base_map]
        for r in range(self.level.rows):
            for c in range(self.level.cols):
                tile = grid[r][c]
                button = door_button(tile)
                if button is not None:
                    grid[r][c] = "-" if self.is_button_pressed(button) else "+"
                elif is_button(tile):
                    grid[r][c] = "B"
        if self.shadow_pos is not None:
            sr, sc = self.shadow_pos
            grid[sr][sc] = "@"
        pr, pc = self.player_pos
        grid[pr][pc] = "P"
        return grid

    def display(self):
        """Clear the screen and print the HUD + current grid frame."""
        clear_screen()
        print("LoopLab: Echoes of Yourself")
        print()
        print(f"Loop {self.loop_count} / Step {self.step_count} of {self.level.max_steps}")
        if self.previous_actions:
            actions_line = "  ".join(self.previous_actions)
            label = "Previous actions:  "
            print(f"{label}{actions_line}")
            if self.step_count < len(self.previous_actions):
                arrow_offset = len(label) + self.step_count * 3
                print(" " * arrow_offset + "^ shadow next")
        if self.current_actions:
            inputs_line = "  ".join(self.current_actions)
            print(f"Your inputs so far: {inputs_line}")
        print()
        for row in self.render_grid():
            print("".join(row))
        print()
        print("Legend: P you  @ shadow  B button  + closed door  - open door  E exit  # wall")
        print()

    def end_loop(self):
        """Roll current loop's actions into shadow data and reset positions for next loop."""
        self.previous_actions = self.current_actions
        self.current_actions = []
        self.player_pos = self.level.player_start
        self.shadow_pos = self.level.player_start if self.previous_actions else None
        self.step_count = 0
        self.loop_count += 1

    def restart_level(self):
        """Reset the entire game (clears shadow and all loop history)."""
        self.__init__(self.level)

    def run(self):
        """Main game loop. Returns 'won' if the player reached the exit, 'quit' if Q was pressed."""
        self.display()
        while not self.won:
            raw = input("Move (W/A/S/D, R restart, Q quit): ").strip().upper()
            if raw == "":
                # Empty input — just redraw the same frame so the prompt is fresh.
                self.display()
                continue
            command = raw[0]
            if command == "Q":
                return "quit"
            if command == "R":
                self.restart_level()
                self.display()
                continue
            if command not in DIRECTIONS:
                # Silently ignore unknown keys — redraw the current frame, no state change.
                self.display()
                continue
            won_now = self.step(command)
            self.display()
            if won_now:
                self.won = True
                return "won"
            if self.step_count >= self.level.max_steps:
                # Auto-advance to next loop. The HUD's Loop counter and the new
                # previous_actions line tell the player what just happened.
                self.end_loop()
                self.display()
        return "won"


CAMPAIGN = [
    "levels/level1.txt",
    "levels/level2.txt",
    "levels/level3.txt",
    "levels/level4.txt",
    "levels/level5.txt",
]


def main():
    # No argument: play the full campaign in order.
    # One argument: play just that level (useful for testing or replaying one map).
    if len(sys.argv) > 1:
        level_paths = [sys.argv[1]]
    else:
        level_paths = CAMPAIGN

    show_intro()

    for index, level_path in enumerate(level_paths):
        try:
            level = load_level(level_path)
        except FileNotFoundError:
            print(f"Level file not found: {level_path}")
            sys.exit(1)
        except ValueError as exc:
            print(f"Invalid level file: {exc}")
            sys.exit(1)

        game = Game(level)
        result = game.run()
        if result == "quit":
            print("Goodbye.")
            return

        print(f"You escaped {level.name}!  "
              f"({game.loop_count} loop(s), {game.total_steps} steps)")
        is_last = index == len(level_paths) - 1
        if is_last:
            print("\nYou've completed all levels. Press Enter to exit.")
            input()
            return
        print("\nPress Enter to continue...")
        input()


if __name__ == "__main__":
    main()
