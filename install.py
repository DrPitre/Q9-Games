"""Send the selected Q9-Games package to a Pi running Q9."""
import argparse
import os
from pathlib import Path
from game_package import FREE_AGI, agi_file, story_files
import sys

root = Path(__file__).resolve().parent
kernel = Path(os.getenv('Q9_OS_ROOT', root.parent/'Q9-OS'))/'kernel/ports/arm64'
sys.path[:0] = [str(kernel), str(kernel/'pi400/native')]
sys.path.insert(0, str(kernel.parents[2] / 'tools'))
from q9build.module_format import crc24, CRC_RESIDUE
from install_tool import bootstrap, InstallSerial, usb_port, console_progress, install


def plan(receiver=None, agi=None):
    if receiver:
        command = 'ddsync'
        module = (receiver/'rootfs/DD/CMDS/ddsync').read_bytes()
    elif agi:
        command = 'agi'
        module = (root/'build/DD/CMDS/agi').read_bytes()
    else:
        command = 'zmachine'
        module = (root/'build/DD/CMDS/zmachine').read_bytes()
    if not module or len(module) > 0x100000 or crc24(module) != CRC_RESIDUE:
        raise ValueError('invalid module: ' + command)
    files = [('CMDS/' + command, module)]
    if agi and receiver:
        raise ValueError('Choose a game or a receiver')
    if not receiver:
        sources = [agi_file(agi)] if agi else story_files()
        files.extend(('GAMES/'+path.name, path.read_bytes()) for path in sources)
    return files


def demo_plan():
    files = plan()
    if not {'GAMES/beacon.z3', 'GAMES/raakatu.z3'} <= {p for p, _ in files}:
        raise ValueError('Build both default stories with python3 build.py before installing the demo')
    for game in FREE_AGI:
        module, package = plan(agi=game)
        if game == FREE_AGI[0]:
            files.append(module)
        files.append(package)
    launcher = (root/'build/DD/CMDS/q9demo').read_bytes()
    if not launcher or crc24(launcher) != CRC_RESIDUE:
        raise ValueError('Invalid q9demo module')
    return files + [('CMDS/q9demo', launcher)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument('--demo', action='store_true', help='install q9demo, both interpreters and games')
    choice.add_argument('--agi', nargs='?', const='bayou', metavar='NAME', help='install AGI and a staged game')
    choice.add_argument('--receiver-only', type=Path, metavar='PI_BUILD',
                        help='upgrade usbinstall v4 to ddsync from a Pi SD build')
    parser.add_argument('--port')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    files = demo_plan() if args.demo else plan(args.receiver_only, args.agi)
    for name, data in files:
        print(f'/dd/{name} ({len(data)} bytes)')
    if not args.dry_run:
        link = InstallSerial(args.port or usb_port())
        try:
            if args.receiver_only:
                bootstrap(link, files[0][1])
            else:
                install(link, files, progress=console_progress)
        finally:
            link.close()
    if args.demo:
        print("Q9 command: q9demo")
        return
    for path, _ in files[1:]:
        print('Q9 command:', 'agi' if args.agi else 'zmachine', Path(path).stem)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
