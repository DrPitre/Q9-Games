"""Send just the interpreter and an optional local story to a Pi running Q9."""
import argparse
import os
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parent
kernel = Path(os.getenv('Q9_OS_ROOT', root.parent/'Q9-OS'))/'kernel/kernel_arm64'
sys.path[:0] = [str(kernel), str(kernel/'pi400/native')]
from module_format import crc24, CRC_RESIDUE
from install_tool import InstallSerial, usb_port, console_progress, install


def plan(story):
    module = (root/'build/DD/CMDS/zmachine').read_bytes()
    if not module or len(module) > 0x100000 or crc24(module) != CRC_RESIDUE:
        raise ValueError('invalid module, run python3 build.py first')
    files = [('CMDS/zmachine', module)]
    if story:
        # The Pi receiver allows only simple CMDS names without dots.
        if not re.fullmatch('[a-zA-Z0-9_-]{1,21}', story.stem):
            raise ValueError('use a short story name containing letters, digits, _ or -')
        data = story.read_bytes()
        if not 64 <= len(data) <= 131072 or data[0] != 3:
            raise ValueError('expected a raw version 3 story')
        files.append(('CMDS/' + story.stem.lower() + '_z3', data))
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('story', nargs='?', type=Path)
    parser.add_argument('--port')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    files = plan(args.story)
    for name, data in files:
        print(f'/dd/{name} ({len(data)} bytes)')
    if not args.dry_run:
        link = InstallSerial(args.port or usb_port())
        try:
            link.write(b'usbinstall\rHELLO\r')
            install(link, files, progress=console_progress, hello_sent=True)
        finally:
            link.close()
    print('Q9 command: zmachine' + (' /dd/' + files[1][0] if args.story else ''))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
