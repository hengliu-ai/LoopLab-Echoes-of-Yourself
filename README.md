# LoopLab: Echoes of Yourself

A command-line time-loop puzzle game where you cooperate with your past self.
Each loop gives you a limited number of moves. When the loop resets, your
previous actions return as a "shadow" character that repeats them. Use the
shadow to hold buttons and open doors so the current you can reach the exit.

## How to Run

Requires Python 3.8+ (standard library only — no third-party packages).

    python3 looplab.py

This plays the full campaign in order: after you escape Level 1 you are
prompted to continue to Level 2. Press Q at any time to quit, or R to
restart the level you are currently on (only the current level — earlier
victories are not undone).

You can also play a single level directly:

    python3 looplab.py levels/level2.txt

## How to Play

| Key | Action          |
|-----|-----------------|
|  W  | Move up         |
|  A  | Move left       |
|  S  | Move down       |
|  D  | Move right      |
|  R  | Restart level   |
|  Q  | Quit            |

Type one key and press Enter to take one step. The screen redraws after
every step. Unknown keys are ignored. When a loop's step budget is used
up, the next loop begins automatically.

## Map Symbols

| Symbol  | Meaning                                            |
|---------|----------------------------------------------------|
|   #     | Wall (impassable)                                  |
|   .     | Empty floor                                        |
|   P     | Your current self                                  |
|   @     | Shadow — your past self replaying                  |
| B C D…  | Buttons in the map file (all drawn as `B` on screen)|
| b c d…  | Doors in the map file, each opened by its button   |
|   +     | A closed door (on screen) / legacy door for `B`    |
|   -     | An open door (on screen)                           |
|   E     | Exit — reach it to win                             |

The shadow appears starting from Loop 2 and replays the actions you took in
the previous loop. Wall-hit attempts are recorded too — they keep the shadow
in place, which is often what you need.

**Paired buttons and doors (map files):** each uppercase letter is a button
and its matching lowercase letter is the door it controls — `B` opens `b`,
`C` opens `c`, and so on. A door is only passable *while* its own button is
held down (by you or your shadow); stepping off the button closes it again.
This lets a single level use several independent locks.

**On screen** everything is drawn uniformly so the display stays clean: every
button (`B`, `C`, …) shows as `B`, every closed door shows as `+`, and every
open door shows as `-`. The distinct letters live only in the map files.

## Bundled Levels

Four levels ship with the project, played as a campaign in order. Pass a
specific path to play just one level (see "How to Run" above).

### Level 1: First Loop  (`levels/level1.txt`)

Small 5×9 grid, 6 steps per loop. Intended solution:

    Loop 1: DDDWWW       (walk to the button, then hit the wall to stay there)
    Loop 2: SSDDDD       (shadow holds the button while you go around and exit)

### Level 2: Down and Around  (`levels/level2.txt`)

Larger 7×9 grid, 9 steps per loop. The button is south-west and the exit is
south-east, with the door blocking the corridor between them. Intended
solution:

    Loop 1: SSSSSSSSS    (walk south to the button, then hit the south wall to stay)
    Loop 2: SSSSDDDDD    (walk down with the shadow, then right through the open door)

### Level 3: Standoff  (`levels/level3.txt`)

7×9 grid, 6 steps per loop. Two buttons mirror each other and any one of
them opens the door. You can pick either side:

    Loop 1: AAASAA       (left button — walk left and down, then wall-hit)
    Loop 1: DDDSDD       (right button — mirror image; equally valid)
    Loop 2: SSSSSS       (walk straight down; you'll be briefly blocked at
                          the door until your shadow reaches the button)

Demonstrates that any pressed button opens every door.

### Level 4: The Wait  (`levels/level4.txt`)

6×10 grid, 7 steps per loop. The button is far away along the top corridor
and the door blocks the only descent. The shadow needs many steps to
reach the button, so the player must "wait" at the door:

    Loop 1: DDDDDDW      (walk all the way right to the button, then wall-hit)
    Loop 2: SSSSSSS      (press S seven times; the player physically only
                          moves on steps 1, 6 and 7. Steps 2-5 are recorded
                          as wall-hits against the closed door while the
                          shadow runs along the top toward the button.)

Demonstrates that hitting a closed door is itself a wall-hit and is
recorded the same way.

### Level 5: Teamwork  (`levels/level5.txt`)

6×7 grid, 7 steps per loop. Two independent locks: button `B` controls door
`b`, and button `C` controls door `c`. The shadow handles one lock while you
handle the other:

    Loop 1: DDWWWWW    (walk to button B, then wall-hit to stay on it)
    Loop 2: SSSDDDD    (the shadow holds B so door b opens; you walk down,
                        reach button C, then step through door c right beside
                        it — pressing C as you cross)

Demonstrates paired buttons/doors and cooperation between you and your shadow:
one lock is held by the past self, the other by the present self.

## How to Run Tests

    python3 -m unittest test_looplab.py

The test suite covers level loading, blocking logic, button-press detection,
wall-hit action recording, and an end-to-end Loop 1 + Loop 2 solution.

## Project Structure

    looplab.py          # Game class and main entry point
    level.py            # Level class and level file loader
    test_looplab.py     # unittest test suite
    levels/
        level1.txt      # First Loop
        level2.txt      # Down and Around
        level3.txt      # Standoff
        level4.txt      # The Wait
        level5.txt      # Teamwork
    README.md

## Advanced Python Concepts Used

- **File I/O** — Levels are loaded from `.txt` files in `levels/`.
- **Multi-dimensional Lists** — The grid is a 2D list; shadow movements
  replay from a list of past actions.
- **Structured Control Flow** — The game loop uses nested iteration with
  `break` and `continue` to handle turns, win checks, and invalid input.
- **Testing** — `unittest`-based tests verify the core mechanics.

Classes (`Level`, `Game`) and exception handling (`try`/`except` around
file I/O) are also used for code organization and robustness, though they
are not on the COMP9001 advanced topics list.

## Level File Format

A level file has three metadata lines (in any order) followed by the grid:

    name: First Loop
    max_steps: 6
    start: row,col
    #########
    #...B...#
    #...#...#
    #...bE..#
    #########

Use the paired letters when designing maps (`B`/`b`, `C`/`c`, ...): an
uppercase button and its matching lowercase door. The grid must contain an
exit (`E`) and at least one door, and every door must have a matching button.
The `start` coordinate must point at a passable tile. (The legacy `+` symbol
still works as a door for button `B`.) On screen, every closed door is drawn
as `+` and every open door as `-`, regardless of which letter it uses.
