# Slingshot Smash

An offline 2D cartoon game for Windows. Stack objects on a metal table, then knock them off with a slingshot.

**To play:** double-click `SlingshotSmash.exe`. It needs no installation, Python or internet.

## Changing the game

1. Edit the code.
2. Double-click `run_game.bat` to try it.
3. Double-click `build_exe.bat` to make a new `SlingshotSmash.exe`.

The first run of either script needs Python 3.11 or 3.12. If the libraries are not installed yet, it also needs internet.

| I want to change... | Open |
|---|---|
| Colours, weights, gravity, slingshot power, table size | `game/settings.py` |
| The shapes of letters and digits | `game/glyphs.py` |
| How objects, balls and the playground look | `game/art.py` |
| Physics, shattering, how pieces hold together | `game/physics.py` |
| Creator mode | `game/creator.py` |
| Shooter mode, star limits | `game/shooter.py` |
| Main menu, help, setup screens | `game/menus.py` |
| Button and text style | `game/ui.py` |
| Sound effects | `game/sounds.py` |
| Saving | `game/storage.py` |

Easy first experiments in `settings.py`: set `GRAVITY = 300` for the moon, or `GLUE = 0` so letters crumble at once.

## Controls

| | |
|---|---|
| Shooter | Pull the ball back and let go. Right-click cancels. `1`-`4` change ball, `R` restarts |
| Creator | Click to place, drag to move, right-click to delete, `R` or wheel to turn, `Ctrl+Z` to undo, hold `Shift` to place without snapping |
| Everywhere | `M` sound, `F11` full screen, `Esc` back |

Structures and best scores are saved in `%APPDATA%\SlingshotSmash\save.json`.

## Checks

After bigger changes, run these with the environment's Python (`%LOCALAPPDATA%\SlingshotSmash\build-venv\Scripts\python.exe`):

- `tests/check_game.py`: every letter stands up and every ball can clear the table
- `tests/check_screens.py`: plays through every screen without opening a window
