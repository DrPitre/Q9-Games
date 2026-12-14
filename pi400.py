"""Assemble the Q9 SD partition contents and optionally install over USB."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

from game_package import GAME_COMMANDS, package
from install import CRC_RESIDUE, crc24, kernel, root
from install_tool import InstallSerial, console_progress, install, plan as os_plan, usb_port


sys.path.insert(0, str(kernel.parents[2]/'tools/image/common'))
from distribution import manifest
from verify_distribution import read_archive, verify_collection


def assemble(build, include_sierra, include_cgfx=False, include_walk=False, include_solitaire=False):
    files = os_plan(build)
    if [p for p, _ in files[-2:]] != ['q9boot', 'q9pi400.img']:
        raise ValueError('Expected an SD boot build')
    base, boot = files[:-2], files[-2:]
    # Older OS builds shipped a fixed 18-game cascade procedure.
    base = [(name,data) for name,data in base if name!='SCRIPTS/gamestack']
    apps = [*GAME_COMMANDS, 'q9demo']
    extras = []
    if include_cgfx:
        apps.append('cgfx')
    if include_walk:
        from games.walk.upstream import HASHES
        icons = (root/'build/DD/SYS/walk.ike').read_bytes()
        if hashlib.sha256(icons).hexdigest() != HASHES['sys/walk.ike']:
            raise ValueError('Unexpected Walk icons')
        extras.append(('SYS/walk.ike', icons))
        apps.append('walk')
    if include_solitaire:
        apps.append('solitaire')
    for name in apps:
        module = (root/'build/DD/CMDS'/name).read_bytes()
        if not module or crc24(module)!=CRC_RESIDUE:
            raise ValueError('Invalid module '+name)
        extras.append(('CMDS/'+name,module))
    commands = {Path(p).name for p,_ in base+extras if p.startswith('CMDS/')}
    files = manifest(base, extras, package(commands, include_sierra=include_sierra), boot=boot)
    return [(path, src.read_bytes() if isinstance(src, Path) else src) for path,src in files.items()]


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
    for flags in ([], ['--agi'] + (['--games', 'all'] if args.sierra else []), ['--demo'], ['--kalah']):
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
    options = [name for name in ('cgfx','walk','solitaire') if getattr(args, name)]
    verify_collection('pi400', read_archive(dest.with_suffix('.tmp')), files, options)
    dest.with_suffix('.tmp').replace(dest)
    dest.with_suffix('.json').write_text(json.dumps(
        {p: hashlib.sha256(data).hexdigest() for p, data in files}, indent=2)+'\n')
    print(f'{dest} ({len(files)} files, {sum(len(d) for _, d in files):,} bytes unpacked)')
    if args.install:
        link = InstallSerial(args.port or usb_port())
        try:
            install(link, files, (build/'q9pi400.q9u').read_bytes(),
                    progress=console_progress)
        finally:
            link.close()


if __name__ == '__main__':
    run()
