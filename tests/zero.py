"""Run the Zero's selected games and exercise SD saves on disposable media."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

root = Path(__file__).resolve().parents[1]
port = Path(os.getenv('Q9_OS_ROOT', root.parent/'Q9-OS'))/'kernel/ports/arm32'
sys.path.insert(0, str(port))
from test_hid import boot, expect, disk_image, first
from fat_fixture import check_fats

build = port/os.getenv('Q9_ARM32_OUT', 'build')
volume = build/'rootfs/DD'
games = root/'build/zero/DD'


def command(vm, text, marker=b'q9$ '):
    vm.stdin.write(text.encode()+b'\r')
    vm.stdin.flush()
    reply = expect(vm, marker)
    assert b' - error ' not in reply and b'ended with status' not in reply
    return reply


def save(vm, execute):
    expect(vm, b'q9$ ')
    assert b'zmachine' in command(vm, 'games')
    command(vm, 'kalah', b'to quit: ')
    command(vm, 'q')
    command(vm, 'zmachine raakatu', b'> ')
    assert b'jungle' in command(vm, 'look', b'> ')
    command(vm, 'quit')
    command(vm, 'zmachine beacon', b'> ')
    assert b'On the shore' in command(vm, 'down', b'> ')
    assert b'Position ready.' in command(vm, 'save', b'> ')
    command(vm, 'quit')


def restore(vm, execute):
    expect(vm, b'q9$ ')
    command(vm, 'zmachine beacon', b'> ')
    assert b'Position ready.' in command(vm, 'restore', b'> ')
    assert b'brass fuse' in command(vm, 'take fuse', b'> ')
    command(vm, 'quit')
    vm.stdin.write(b'agi bayou\r')
    vm.stdin.flush()
    time.sleep(3)
    execute('screendump', filename=str(games.parent/'bayou.ppm'))
    picture = (games.parent/'bayou.ppm').read_bytes()
    pixels = picture.split(b'\n', 3)[-1]
    assert len(set(zip(pixels[::3], pixels[1::3], pixels[2::3]))) >= 8
    vm.stdin.write(b'\x11')
    vm.stdin.flush()
    data = expect(vm, b'q9$ ')
    assert len(data) < 1024 and b'Cannot open' not in data
    assert b'q9sh' in command(vm, 'procs')


with tempfile.TemporaryDirectory(dir='/tmp') as temp:
    work = Path(temp)
    (work/'kernel.elf').symlink_to((build/'kernel.elf').resolve())
    disk = work/'sd.img'
    image = disk_image()
    with disk.open('wb') as f:
        f.write(image)
        f.truncate(4 << 30)
    def copy(files, folder):
        subprocess.run(['mcopy','-s','-i',f'{disk}@@{first*512}',*files,'::/'+folder],
                       check=True,env=dict(os.environ,MTOOLS_SKIP_CHECK='1'))
    copy(sorted(volume.iterdir()), '')
    prefix = next(volume.rglob('startup')).parent.relative_to(volume).as_posix()+'/'
    if prefix == './':
        prefix = ''
    copy([games/'GAMES'], prefix)
    for folder in ('CMDS','SCRIPTS'):
        copy(sorted((games/folder).iterdir()), prefix+folder+'/')
    for exercise in (save, restore):
        boot(work, exercise, snapshot=False)
        with disk.open('rb') as f:
            changed = f.read(len(image))
        assert changed[:first*512] == image[:first*512]
        check_fats(changed)
    print('PASS ARM32 Kalah, both stories, persistent save, AGI and FAT consistency')
