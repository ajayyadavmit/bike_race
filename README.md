# Bike Racing

A small top-down arcade racing game written in Python with pygame. Steer the
bike around traffic, stay on the tarmac (grass slows you down), and travel as
far as you can with three lives.

## Requirements

- Python 3
- macOS to build a `.dmg` installer (the build script uses Apple's `hdiutil`)
- An internet connection the first time you install the Python packages

The package list is in [`requirements.txt`](requirements.txt). It includes
pygame to run the game and PyInstaller to package it as a Mac application.

## Run from Python

From Terminal, go to the folder containing this README and run:

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 bike_racing.py
```

The virtual environment keeps the game's Python packages separate from other
Python projects. To leave it when you are done, run `deactivate`.

## Controls

| Key | Action |
|---|---|
| Up arrow / W | Accelerate; throttle builds while held |
| Down arrow / S | Brake |
| Left arrow / A | Steer left |
| Right arrow / D | Steer right |
| P | Pause or resume |
| Enter / Space | Start or restart |
| Esc | Quit |

- WASD keys works. 

- Steering needs some speed to take effect. Driving on the grass slows the bike.

## Customize the game

Most visual and gameplay settings are near the top of
[`bike_racing.py`](bike_racing.py), in the **Game settings** section.

### Colors

Colors are RGB tuples in the range 0–255: `(red, green, blue)`. For example,
`(255, 0, 0)` is red and `(0, 0, 255)` is blue.

- **Road:** change `ROAD`.
- **Grass:** change `GRASS` and `GRASS_DARK` (the base and stripe colors).
- **Bike:** change `BIKE_FRAME_COLOUR`, `BIKE_HANDLEBAR_COLOUR`,
  `BIKE_RIDER_COLOUR`, or `BIKE_HELMET_COLOUR`.
- **Traffic cars:** edit the RGB tuples in `CAR_COLOURS`; each new car picks
  one of those colors at random.
- **Other shared colors:** `RED`, `YELLOW`, `WHITE`, and `BLACK` are also
  used for road markings, the HUD, and overlays. Changing one may affect more
  than one part of the screen.

After changing a color, save the file and run `python3 bike_racing.py` again
to see the result.

### Window, road, and interface

- `WIDTH` and `HEIGHT` set the game window dimensions in pixels.
- `FPS` sets the target frame rate.
- `ROAD_W` sets the road width; `LANES` sets the number of traffic lanes.
- `Game._hud()` draws the speed, distance, lives, and accelerator display.
- `Game._overlay()` draws the start, pause, and game-over screens.
- `pygame.display.set_caption()` in `main()` sets the window title.

To change the interface layout or add another on-screen display, edit
`Game._hud()` or `Game._overlay()` and use pygame's drawing and font calls,
following the existing elements as examples.

## Build a macOS DMG

Run these commands in Terminal from the project folder on a Mac:

```sh
chmod +x build_mac_dmg.sh
./build_mac_dmg.sh
```

The script creates `.venv` if needed, installs the packages from
`requirements.txt`, builds `dist/BikeRacing.app` with PyInstaller, and wraps
the app in `BikeRacing.dmg` in the project folder. It uses `hdiutil`, so this
build step only works on macOS. Run the same two commands whenever you want
to rebuild the DMG.

The script removes and recreates the generated `build/`, `dist/`,
`BikeRacing.spec`, temporary `dmg_staging/`, and existing `BikeRacing.dmg`
as part of the build.

### Install the app from the DMG

Open `BikeRacing.dmg`, then drag `BikeRacing.app` into the Applications
folder. The app is not code-signed or notarized. On first launch, macOS may
block it: Control-click or right-click the app, choose **Open**, and confirm
**Open**. If needed, use **System Settings → Privacy & Security → Open Anyway**.
Public distribution generally requires Apple Developer signing and
notarization.

## Files to keep in GitHub

The source and instructions needed to run or rebuild the game are
`bike_racing.py`, `requirements.txt`, `build_mac_dmg.sh`, and `README.md`.
The `.gitignore` excludes local environments, Python cache files, and generated
build/DMG files so they are not added as new untracked files.

If a generated file was already committed before adding `.gitignore`, Git
continues tracking it; remove it from the Git index with
`git rm --cached <file>` (this keeps the local copy) and commit that change.
