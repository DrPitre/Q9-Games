"""Send the selected Q9-Games package to a Pi running Q9."""
import argparse
import os
from pathlib import Path
import re
import json
import hashlib
from stories import GAMES, validate
import sys

root = Path(__file__).resolve().parent
kernel = Path(os.getenv('Q9_OS_ROOT', root.parent/'Q9-OS'))/'kernel/kernel_arm64'
sys.path[:0] = [str(kernel), str(kernel/'pi400/native')]
from module_format import crc24, CRC_RESIDUE
from install_tool import InstallSerial, usb_port, console_progress, install


def plan(receiver=None):
    if receiver:
        command = 'usbinstall'
        module = (receiver/'rootfs/DD/CMDS/usbinstall').read_bytes()
    else:
        command = 'zmachine'
        module = (root/'build/DD/CMDS/zmachine').read_bytes()
    if not module or len(module) > 0x100000 or crc24(module) != CRC_RESIDUE:
        raise ValueError('invalid module: ' + command)
    files = [('CMDS/' + command, module)]
    if not receiver:
        for name, digest in json.loads((root/'build/stories.json').read_text()).items():
            if not re.fullmatch(r'[a-z0-9_-]{1,24}\.z3', name):
                raise ValueError('invalid story filename: ' + name)
            data = (GAMES/name).read_bytes()
            validate(name[:-3], data)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError('staged story changed: ' + name)
            files.append(('GAMES/' + name, data))
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receiver-only', type=Path, metavar='PI_BUILD',
                        help='install only the USB receiver from a Pi SD build')
    parser.add_argument('--port')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    files = plan(args.receiver_only)
    for name, data in files:
        print(f'/dd/{name} ({len(data)} bytes)')
    if not args.dry_run:
        link = InstallSerial(args.port or usb_port())
        try:
            link.write(b'usbinstall\rHELLO\r')
            install(link, files, progress=console_progress, hello_sent=True)
        finally:
            link.close()
    for path, _ in files[1:]:
        print('Q9 command: zmachine ' + Path(path).stem)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
