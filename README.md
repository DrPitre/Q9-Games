# Q9-Games

`zmachine` is a native ARM64 Q9 command for raw version 3 Z-machine stories.
It includes **Beacon**, a short original adventure. Start it with `zmachine`,
or supply a file such as `zmachine /dd/GAMES/raakatu.z3`. File extensions
are optional. Type `#status` for the location and score, or `#quit` to exit
even if a story has no quit command.

## Build

Use sibling checkouts of Q9-OS and Q9-Tools, or set `Q9_OS_ROOT` and
`Q9_TOOLS_ROOT`. This port uses the Q9-OS Pi window branch for
`Q9A_SS_WSIZE` and the ARM64 line bindings in
[Q9-Tools PR 35](https://github.com/Q9-Forge/Q9-Tools/pull/35).
Install Python 3, Clang with AArch64 support, ld.lld and llvm-nm.
Override the tool paths with `Q9A_CC`, `Q9A_LD` and `LLVM_NM`.

```sh
python3 build.py
```

Copy `build/DD/CMDS/zmachine` to `/dd/CMDS/zmachine` and story files
to a directory of your choice. Keep the binary files intact.

## USB install on a Pi 400

Leave the Q9 serial shell at its prompt and release the port in the Mac
terminal app. The installer uses the Q9-OS protocol 4 receiver. It sends
only the command and optional story. It leaves startup and boot files
alone and returns to the shell without rebooting.

```sh
python3 install.py --dry-run ../raakatu/raakatu.z3
python3 install.py ../raakatu/raakatu.z3
```

The receiver only accepts simple command names under CMDS. The installer
therefore stores the story as `/dd/CMDS/raakatu_z3`. The command to run is

```sh
zmachine /dd/CMDS/raakatu_z3
```

Omit the story argument to install only the interpreter with Beacon.
Use `--port` to override USB port detection.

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
python3 build.py --host --sanitize
python3 tests/host.py
```

For the guest test, build the ARM64 command first. Set
`Q9A_DRIVEWIRE_SERVER` to a DriveWire server executable or put
`drivewire-server` on PATH along with `qemu-system-aarch64`. With the
Q9-OS build prerequisites installed, run from this repository.

```sh
python3 build.py
Q9A_BOARD=virt Q9A_BOOT_SOURCE=memory sh ../Q9-OS/kernel/kernel_arm64/build.sh "$PWD/build/virt"
python3 tests/qemu.py
```

The guest test runs from a temporary disk share. Both tests exercise Beacon.
Setting `RAAKATU_ROOT` adds the 100-command walkthrough in the
[Raaka-Tu repository](https://github.com/DrPitre/raakatu) and checks
for 50/50. No Raaka-Tu data is included here.

## Sources

The C core is Ryan C. Gordon's [MojoZork](https://github.com/icculus/mojozork/tree/ff7e00742a00acec8e175ddefb97520fb270df2d),
under the [zlib license](interpreters/zmachine/vendor/LICENSE.txt).
The marked adaptation adds front-end hooks, uses byte-safe word copies,
checks call-frame space and implements the seeded random sequence used
by Frotz for Raaka-Tu. The Q9 front end handles terminal I/O, story loading
and checkpoints. To rebuild the included story with Inform 6, run
`inform6 -v3 games/beacon/beacon.inf games/beacon/beacon.z3` before building.
