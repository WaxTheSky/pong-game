# Neon Pong — Version 2

A two-player neon arcade version of classic Pong, built with Python and Pygame.

## Features
- Retro neon visual theme and animated scan-line background
- Main menu and instructions screen
- Local two-player gameplay
- Random power-ups: WIDE (larger paddle), SLOW (slower ball), and BOOST (faster ball)
- Sound effects generated at runtime
- First player to 7 points wins

## Controls
| Action | Control |
| --- | --- |
| Player 1 | W / S |
| Player 2 | Up / Down arrows |
| Menu navigation | Up / Down arrows or W / S |
| Select | Enter or Space |
| Pause | Space |
| Rematch | R |
| Return to menu | Esc |

## Run locally
Requires Python 3.10 or later.

```bash
python -m pip install pygame
python pong.py
```

## Build for Windows
The GitHub Actions workflow builds `NeonPong.exe` on a hosted Windows runner. Open **Actions**, select **Build Neon Pong for Windows**, and run the workflow. Download the `NeonPong-Windows` artifact from the completed run.
