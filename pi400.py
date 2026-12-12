"""Assemble the Q9 SD partition contents and optionally install over USB."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

from games import sierra
from wildbits import themes
from install import CRC_RESIDUE, crc24, demo_plan, kernel, plan, root
from install_tool import InstallSerial, console_progress, install, plan as os_plan, usb_port


def allgames(files):
    """Derive the Q9 procedure from this collection, ignoring stale build files."""
    lines = ['window /w1 mosaic', 'window /w1 title Q9']
    games = [Path(path) for path, _ in files if path.startswith('GAMES/')]
    if len(games) > 18:
        raise ValueError('The overview has space for 18 games')
    for unit, game in enumerate(games, 2):
        interpreter = {'.agi': 'agi', '.z3': 'zmachine'}[game.suffix]
        device = f'/w{unit}' if unit <= 7 else '/w'
        lines += [f'{interpreter} {game.stem} <>>>{device} &',
                  f'window /w{unit} title {game.stem}']
    controls = len(games)+2
    lines += ['iniz -k w' if controls > 7 else f'iniz -k w{controls}',
              f'window /w{controls} title Controls', f'display 1b 71 00 0c <>/w{controls}']
    lines += [f'echo {hint} <>/w{controls}' for hint in
              ('Click a game', 'Alt-Enter zoom', 'Ctrl-Left or Right', 'Alt-M overview', 'Alt-F1 shell')]
    lines += ['window /w1 mosaic', 'window /w1 select']
    return ('\r'.join(lines)+'\r').encode('ascii')


def assemble(build, include_sierra, include_cgfx=False, include_walk=False, include_solitaire=False):
    files = os_plan(build)
    if [p for p, _ in files[-2:]] != ['q9boot', 'q9pi400.img']:
        raise ValueError('Expected an SD boot build')
    boot = files[-2:]
    files = files[:-2] + list(themes()) + demo_plan()
    if include_sierra:
        for name, spec in sierra.GAMES.items():
            path, data = plan(agi=name)[1]
            if hashlib.sha256(data).hexdigest() != spec['sha256']:
                raise ValueError('Unexpected Sierra package ' + name)
            files.append((path, data))
    files.append(('SCRIPTS/allgames', allgames(files)))
    menu = ['Q9 for Pi 400', 'allgames   Launch each game in its own window', ' ', 'q9demo     Window and game demo',
            'wcheck     Text and graphics', 'wlayer     Graphics overlay',
            'w80        Return to 80 columns', 'play       Audio test', ' ']
    if include_cgfx:
        module = (root/'build/DD/CMDS/cgfx').read_bytes()
        if not module or crc24(module) != CRC_RESIDUE:
            raise ValueError('Invalid cgfx module')
        files.append(('CMDS/cgfx', module))
        menu.append('cgfx       Animated landscape')
    if include_walk:
        from games.walk.upstream import HASHES
        module = (root/'build/DD/CMDS/walk').read_bytes()
        icons = (root/'build/DD/SYS/walk.ike').read_bytes()
        if not module or crc24(module) != CRC_RESIDUE:
            raise ValueError('Invalid Walk module')
        if hashlib.sha256(icons).hexdigest() != HASHES['sys/walk.ike']:
            raise ValueError('Unexpected Walk icons')
        files.extend([('CMDS/walk', module), ('SYS/walk.ike', icons)])
        menu.append('walk       Walk 1.2 screen saver')
    if include_solitaire:
        module = (root/'build/DD/CMDS/solitaire').read_bytes()
        if not module or crc24(module) != CRC_RESIDUE:
            raise ValueError('Invalid Solitaire module')
        files.append(('CMDS/solitaire', module))
        menu.append('solitaire  Pyramid Solitaire')
    for ext, command in [('.z3', 'zmachine'), ('.agi', 'agi')]:
        names = sorted(Path(path).stem for path, _ in files if path.endswith(ext))
        menu.append('Run ' + command + ' followed by a name')
        for i in range(0, len(names), 7):
            menu.append('  '.join(names[i:i+7]))
    files.append(('SCRIPTS/games', ''.join('echo '+line+'\r' for line in menu).encode('ascii')))
    files.extend(boot)
    paths = [path.lower() for path, _ in files]
    if len(set(paths)) != len(paths) or 'startup' not in paths or 'sys/startup' in paths:
        raise ValueError('Duplicate destination or incorrect startup location')
    return files


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--solitaire', action='store_true', help='include Pyramid Solitaire from local sources')
    parser.add_argument('--walk', action='store_true', help='include Walk 1.2 and icons')
    parser.add_argument('--cgfx', action='store_true', help='include the portable CGFX demo')
    parser.add_argument('--sierra', action='store_true', help='include the pinned Sierra catalog')
    parser.add_argument('--os-build', type=Path, help='use an existing Q9-OS Pi 400 SD build')
    parser.add_argument('--install', action='store_true', help='update an existing Q9 SD card over USB')
    parser.add_argument('--port')
    args = parser.parse_args()
    build = args.os_build.resolve() if args.os_build else kernel/'build/pi400-distro'
    if not args.os_build:
        subprocess.run(['sh', 'build.sh', build], check=True, cwd=kernel,
                       env=dict(os.environ, Q9A_BOARD='pi400', Q9A_BOOT_SOURCE='sd'))
    for flags in ([], ['--agi'] + (['--games', 'all'] if args.sierra else []), ['--demo']):
        subprocess.run([sys.executable, 'build.py', *flags], cwd=root, check=True)
    if args.cgfx:
        subprocess.run([sys.executable, 'build.py', '--cgfx'], cwd=root, check=True)
    if args.walk:
        subprocess.run([sys.executable, 'build.py', '--walk'], cwd=root, check=True)
    if args.solitaire:
        subprocess.run([sys.executable, 'build.py', '--solitaire'], cwd=root, check=True)
    files = assemble(build, args.sierra, args.cgfx, args.walk, args.solitaire)
    dest = root/'build'/('pi400-sierra.zip' if args.sierra else 'pi400.zip')
    with ZipFile(dest.with_suffix('.tmp'), 'w', ZIP_DEFLATED) as archive:
        for path, data in files:
            archive.writestr(path, data)
    dest.with_suffix('.tmp').replace(dest)
    dest.with_suffix('.json').write_text(json.dumps(
        {p: hashlib.sha256(data).hexdigest() for p, data in files}, indent=2)+'\n')
    print(f'{dest} ({len(files)} files, {sum(len(d) for _, d in files):,} bytes unpacked)')
    if args.install:
        link = InstallSerial(args.port or usb_port())
        try:
            link.write(b'usbinstall\rHELLO\r')
            install(link, files, (build/'q9pi400.q9u').read_bytes(),
                    progress=console_progress, hello_sent=True)
        finally:
            link.close()


if __name__ == '__main__':
    run()
