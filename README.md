# Q9-Games

Q9-Games brings text adventures, graphical adventures and classic OS-9
games to Q9 on the Raspberry Pi Zero, Pi 400 and x86 PCs. It includes two original
games, [Beacon](games/beacon/beacon.inf) and [Bayou Crossing](games/bayou/demo.py).

Build alongside [Q9-OS](https://github.com/Q9-Forge/Q9-OS) and
[Q9-Tools](https://github.com/Q9-Forge/Q9-Tools). The build retrieves
additional interpreters, game sources and assets from pinned revisions.

## Licensing

The [MIT license](LICENSE) covers Boisy Gene Pitre’s original contributions.
Third-party code and game assets retain their own terms. See
[Third-party notices](THIRD_PARTY.md) before sharing a built collection.

## Shared game selection

The Pi 400 and Dell builds use [the same package list](game_package.py)
and [launcher generator](game_scripts.py). The OS manifest supplies the
shared commands and desktop files. The games menu shows optional programs
present in each build. `gamestack` selects the last game in the collection.

Run `python3 build.py` and `python3 build.py --agi` to select the four
default games. Use `python3 build.py --agi --games all` for the full AGI
collection. These builds write `build/stories.json` and `build/agi.json`.
Rebuild the PC stage after changing your selection. Files left from earlier
builds stay out of the menu and launcher. The PC stage links to the selected
packages and the Pi archive includes their contents.

Run [`kalah`](games/kalah/README.md) for Kalah or Pigeon Plague.
Both distributions build the same pinned C engine. Run
`python3 build.py --kalah` to build just that command for ARM64.

## Original Pi Zero and Zero W

Build the ARM32 SD distribution in Q9-OS first. From Q9-Games run

```sh
python3 build.py
python3 build.py --agi
python3 zero.py
python3 tests/zero.py
```

The first two commands select the games. Skip them to reuse an existing
verified selection. The ARM32 builder uses the same pinned sources and
launchers as the PC. Its `build/zero/DD` directory links to the selected
resources, private ARM32 commands and shared procedures. Copy the contents
with links dereferenced into the Zero's logical /dd. On a shared card built
with `Q9_DD_SUBDIR=ZERO` this is the ZERO directory. Keep the Pi 400 files
in the partition root. Use `Q9_ARM32_OUT=build/shared` for the test when
using the shared-card build.

The test uses QEMU and mtools with a disposable FAT32 image. It saves and
restores Beacon across two boots, checks both FATs and runs Raaka-Tu,
Kalah and Bayou Crossing. A writable build is required. At the shell run
`games` to list the selection, `allgames` for the overview or `gamestack`
to cascade open games. The Zero has no sound driver yet.

## Pi 400 SD distribution

With Q9-OS and Q9-Tools in sibling directories, run the following from
Q9-Games. The commands below build a personal collection from pinned
sources and verify its contents.

```sh
python3 pi400.py --sierra
python3 build.py --agi --host --sanitize
python3 tests/pi400.py
```

The output is `build/pi400-sierra.zip` with a SHA-256 index beside it.
Omit `--sierra` for the smaller `build/pi400.zip`. Both include Q9, commands,
fonts, cursor, window procedures, sound, the demo, both interpreters,
Beacon, Raaka-Tu, Bayou Crossing and Adventure Department. Sierra titles
are opt-in. Include only games you have rights to use. Keep the generated
collection private unless you have redistribution rights.

Extract the archive at the root of an existing Q9 Pi 400 FAT boot
partition. Keep the Pi firmware and config.txt already on the card.
The archive contains Q9 files only. Back up any custom startup before
updating. The script runs at `/dd/startup` and loads assets from `/dd/SYS`.

For live installation, leave the serial shell idle and run
`python3 pi400.py --sierra --install`. For a Pi still running `usbinstall` v4,
install `ddsync` once with
`python3 install.py --receiver-only ../Q9-OS/kernel/ports/arm64/build/pi400-distro`
after the first build. Use `--os-build PATH` with pi400.py to reuse an
existing Pi SD build. USB checks file contents and skips unchanged files.

At the Q9 prompt type `games` for available commands and short names.
Try `wcheck`, `wlayer`, `play`, `agi kq3` or `zmachine raakatu`.
See the [AGI packaging guide](interpreters/agi/README.md) for details.

Run `allgames` once after boot to launch each game in its own window.
Each game keeps its own window open until its last path closes.
After the six static game windows, each launch opens `/w` to reuse or
create a numbered descriptor. These descriptors remain in `mdir` until
reboot, even after a game exits. The full collection uses `iniz -k w` to allocate
the controls pane last. Release it with
`deiniz w20`. Use a matching build of Q9-OS and Q9-Tools with these commands.
The full collection runs 18 games on /w2 through /w19. Type `gamestack`
or press Alt-S to overlap the running windows. Alt-M restores the mosaic.
Click a pane or use Ctrl-Left and Ctrl-Right to change focus. Alt-Enter
toggles full screen and Alt-F1 returns focus to the shell.

## WildBits themes

The Pi 400 distribution reads nine WildBits color scripts from the pinned
NitrOS-9 checkout (set NITROS9_ROOT) and installs them under /dd/scripts.
Only the line ending changes to an OS-9 carriage return. The boot procedure
remains /dd/startup. Run `/dd/scripts/countchocula` in the target window,
then `display 0c` to clear it with the new background. WINMAN uses separate
foreground and background text palettes and selects the WildBits text cursor for each theme.
Pi systems using `usbinstall` v4 need the receiver-only update below before installing
the distribution.

## Pyramid Solitaire 1.4

Run `solitaire` or `solitaire <>>>/w4 &`. Click to start. Click the deck
to deal three cards. Select two uncovered cards totaling 13, or a king
on its own. The top waste card is also playable. Space or Enter starts
or deals, `c` cancels a selection, `r` redeals and `q` or Escape quits.
Run `solitaire demo` for an automatic round of moves.

Build with `python3 build.py --solitaire` or include the command in the SD
image with `python3 pi400.py --sierra --cgfx --walk --solitaire`. Use a
Q9-OS build with canvas mouse support. The build reads pinned revisions
from NITROS9_GAMES_ROOT (original C and card data), NITROS9_ROOT (Level 2
standard fonts) and NITROS9_C_LIBS_ROOT (CGFX). No game data is vendored.

Pyramid Solitaire is copyright 1989 Zack C. Sessions, ColorSystems.
Keep the original notices intact and observe the noncommercial distribution
terms. Run `solitaire -?` to read the original documentation and terms.

## Walk 1.2

Run `walk` in the current window or `walk <>>>/w4 &` in a separate pane.
Click the pane for keyboard control. Use `m` or `h` to walk, `t` to talk,
`r` or `l` to tap, `w` to wave and `b` to bloat. Any other
key exits. Run `walk demo` for one automatic sequence.

Build with the same CGFX checkout described below and a Q9-OS build with
native I/O ABI 23. The SD receiver must accept SYS/walk.ike. Upgrade
`usbinstall` v4 once with `python3 install.py --receiver-only /path/to/pi-build`.

```sh
python3 build.py --walk
python3 pi400.py --sierra --cgfx --walk
python3 tests/walk_hardware.py /dev/cu.usbmodemQ9PI4001
```

The last command tests eight concurrent copies on a freshly booted Pi with
Walk installed. It uses the serial shell, temporarily occupies /w2 through
/w9 and checks that the original GP allocation returns after killing them.

[Walk 1.2](https://github.com/nitros9project/nitros9-games/tree/896d2cdb5a273f51cfc6fb9dfd0dc8032cee1f8e/walk)
and its artwork are copyright 1992 James Delaney. The build uses the same
nitros9-games revision as the Sierra catalog. Set NITROS9_GAMES_ROOT to
use a local checkout. It verifies both C sources and the icon file by
SHA-256. Only the generated command and original icon file go on the SD
card. The original terms and notices still apply.

The Q9 adapter supplies the window, input, clock, caption drawing and
frame pacing. It keeps the original movement routines, gestures, phrases
and palette. Each active Walk window uses 32 packed Type 8 GP buffers in
one temporary group. `gplist` displays them as Packed.

## CGFX landscape

Add `--cgfx` to the Pi 400 build to include an animated lake at sunset.
The optional build reads the exact nitros9-c-libs commit specified in
`demo/cgfx.py` using git archive. Set NITROS9_C_LIBS_ROOT to a checkout
containing that commit. The default is next to the Q9 directory under
`coco-shelf/nitros9-c-libs`. Only the linked command goes on the SD card.

```sh
python3 build.py --cgfx
python3 pi400.py --sierra --cgfx
```

Run `cgfx` from the HDMI shell or `cgfx <>>>/w4 &` for a separate pane.
The demo uses the Q9 CGFX library for window size, graphics mode, pixel
uploads, line drawing, glyphs, palette animation and presentation. It
returns to text after about 12 seconds.

## Pi 400 window demo

Run `q9demo` from the HDMI shell or USB serial shell. It takes over all four
HDMI windows for about a minute, clears them and returns to 80×24 on /term.
Start from an idle desktop. Use `q9demo --trace` from serial for progress.

The demo runs four game processes with scripted moves, overlaps the two
AGI games with command output, shows each game full screen, then runs
commands in four overlapping windows. It uses real Q9 commands including
`procs`, `mdir`, `list` and `ident`. The camera effects, titles and soundtrack
belong to the edited video.

Build with the sibling Q9-OS and Q9-Tools trees and a Pi SD installation
with WINMAN graphics, SS.Ready, window procedures and the game-aware USB
receiver. Leave the USB serial shell at the prompt.

```sh
python3 build.py
python3 build.py --agi
python3 build.py --demo
python3 install.py --demo
```

For automated checks also build both hosts with `python3 build.py --host --sanitize`
and `python3 build.py --agi --host --sanitize`, then run `python3 tests/demo.py`.

## Play individual games

On the Pi 400 HDMI console, run `agi` for Bayou Crossing or `agi dept` for
Adventure Department. See the
[AGI guide](interpreters/agi/README.md) for controls, installation and packaging.

`zmachine` is a native ARM64 Q9 command for raw version 3 Z-machine stories.
Run `zmachine raakatu` to play Raaka-Tu or `zmachine` for Beacon, a short
original adventure. Bare names resolve to `/dd/GAMES/<name>.z3`. Explicit
paths such as `zmachine /dd/GAMES/raakatu.z3` also work. Type `#status`
for location and score or `#quit` to exit.

## Build the SD package

Use sibling checkouts of Q9-OS and Q9-Tools, or set `Q9_OS_ROOT` and
`Q9_TOOLS_ROOT`. Use the Pi window branch with the GAMES installer extension
and the ARM64 line bindings in [Q9-Tools PR 35](https://github.com/Q9-Forge/Q9-Tools/pull/35).
Install Python 3, Clang with AArch64 support, ld.lld and llvm-nm. Beacon
also needs Inform 6. Override the tools with `Q9A_CC`, `Q9A_LD`, `LLVM_NM`
and `INFORM6`.

```sh
python3 build.py
python3 install.py --dry-run
```

The default build stages the following files. Copy the contents of
`build/DD` to the SD root, preserving directories, or use USB below.

```text
DD/
  CMDS/zmachine
  GAMES/beacon.z3
  GAMES/raakatu.z3
```

The interpreter contains no story data. The build compiles Beacon from
source and fetches Raaka-Tu from its pinned Git revision. Only the sources
and [manifest](games/manifest.json) belong in Git. Build output is ignored.

## Select stories

```sh
python3 build.py --list
python3 build.py --games raakatu
python3 build.py --games beacon raakatu zork1
python3 build.py --games
```

Each selection replaces the previous package. The last example builds the
interpreter alone. USB updates leave existing unselected games on the SD card.

The [NitrOS-9 Mega recipe](https://github.com/nitros9project/nitros9/blob/bac9811b4e937f130d8aa30a2b8e453a3dcdc8fb/recipes/coco3/dw_mega/recipe.mak)
references a [21-title catalog](https://github.com/rlucente-retro/infocom-os9-port/blob/8f3bc2b6f67a7897eb426783c52a6cf8cc6c729f/masterpiece.csv).
These additional titles are opt-in. Select only stories you have rights to use.
The package checks the catalog and each external story against pinned SHA-256
values. It also checks the version, release and serial of catalog entries.

For offline builds, `RAAKATU_ROOT` and `INFOCOM_ROOT` point to Git checkouts
containing the corresponding pinned commits. `INFOCOM_STORY_DIR` supplies
catalog files locally by their short names (for example, `zork1.z3`).
The same integrity checks apply.

## USB install on a Pi 400

Leave the Q9 serial shell at its prompt and disconnect the Mac terminal app.
On a Pi running `usbinstall` v4, install `ddsync` from a current Pi SD build.
Skip this step if `ddsync` is already installed.

```sh
python3 install.py --receiver-only ../Q9-OS/kernel/ports/arm64/build/pi400-windows
```

Once the serial shell returns, install the selected package.

```sh
python3 install.py
```

Use `--port` to override USB detection. The receiver creates `/dd/GAMES`
if needed and skips unchanged files. Neither command changes startup,
replaces boot files or requests a reboot.

## Play and save

The command uses the current terminal's width, falling back to 80 columns.
It checks again after input, so it can run in a resized window. Status is
available on demand. There is no persistent status bar or split-screen UI.

Use the story's SAVE and RESTORE commands where supported. Each story gets
one private-format checkpoint named `zXXXXXXXX.sav` in the current data
directory, keyed by the story bytes. Use separate writable directories for
concurrent sessions of the same story. Saves are not Quetzal files. Use
trusted stories and saves only. The interpreter checks basic header and save
integrity but does not sandbox Z-code or implement every version 3 feature.

## Tests

```sh
export RAAKATU_ROOT=/path/to/raakatu
python3 build.py
python3 tests/package.py
python3 build.py --host --sanitize
python3 tests/host.py
```

For the guest test, build the ARM64 command first. Set
`Q9A_DRIVEWIRE_SERVER` to a DriveWire server executable or put
`drivewire-server` on PATH along with `qemu-system-aarch64`. With the
Q9-OS build prerequisites installed, run from this repository.

```sh
python3 build.py
Q9A_BOARD=virt Q9A_BOOT_SOURCE=memory sh ../Q9-OS/kernel/ports/arm64/build.sh "$PWD/build/virt"
python3 tests/qemu.py
```

The guest test runs from a temporary disk share. Both tests exercise Beacon.
Setting `RAAKATU_ROOT` adds the 100-command walkthrough in the
[Raaka-Tu repository](https://github.com/DrPitre/raakatu) and checks
for 50/50. Both tests read the staged stories. The host runner resolves bare names relative to its current GAMES directory.

## Sources

The C core is Ryan C. Gordon's [MojoZork](https://github.com/icculus/mojozork/tree/ff7e00742a00acec8e175ddefb97520fb270df2d),
under the [zlib license](interpreters/zmachine/vendor/LICENSE.txt).
The marked adaptation adds front-end hooks, uses byte-safe word copies,
checks call-frame space and implements the seeded random sequence used
by Frotz for Raaka-Tu. The Q9 front end handles terminal I/O, story loading
and checkpoints.
