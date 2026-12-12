"""Exercise the disk module in an ARM64 Q9 guest with a temporary DriveWire share."""
import os
from pathlib import Path
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import time

root = Path(__file__).resolve().parents[1]
kernel = Path(os.getenv('Q9_OS_ROOT',root.parent/'Q9-OS'))/'kernel/kernel_arm64'
build = Path(os.getenv('Q9A_TEST_BUILD_DIR',root/'build/virt'))
server = os.getenv('Q9A_DRIVEWIRE_SERVER','drivewire-server')
with tempfile.TemporaryDirectory() as tmp:
    dd = Path(tmp)/'DD'
    subprocess.run([sys.executable,kernel/'system_image.py',build,tmp],check=True)
    shutil.copy(root/'build/DD/CMDS/zmachine', dd/'CMDS/zmachine')
    shutil.copy(root/'games/beacon/beacon.z3',dd/'beacon.z3')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port = sock.getsockname()[1]
    dw = subprocess.Popen([server,'--tcp-port',str(port),'--rfm-root',tmp],stdout=subprocess.DEVNULL)
    guest = None
    try:
        for _ in range(100):
            try:
                with socket.create_connection(('127.0.0.1',port),timeout=.1): break
            except OSError:
                time.sleep(.05)
        else: raise RuntimeError('DriveWire startup failed')
        time.sleep(.15)
        guest = subprocess.Popen(['qemu-system-aarch64','-machine','virt,gic-version=2',
            '-cpu','cortex-a72','-m','128M','-kernel',build/'q9boot.elf','-display','none',
            '-monitor','none','-serial','stdio','-global','virtio-mmio.force-legacy=false',
            '-device','virtio-serial-device','-chardev',f'socket,id=dw,host=127.0.0.1,port={port}',
            '-device','virtconsole,chardev=dw'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT)
        pending = bytearray()
        def expect(marker, command=None):
            if command:
                guest.stdin.write(command.encode()+b'\r')
                guest.stdin.flush()
            deadline = time.monotonic()+12
            while marker not in pending:
                if time.monotonic()>deadline or guest.poll() is not None:
                    raise AssertionError((marker,bytes(pending[-600:])))
                if select.select([guest.stdout],[],[],.1)[0]:
                    pending.extend(os.read(guest.stdout.fileno(),4096))
            print('PASS',command,marker)
            del pending[:pending.index(marker)+len(marker)]
        expect(b'q9$ ')
        expect(b'BEACON\r\n','zmachine')
        expect(b'> ')
        expect(b'On the shore','DOWN')
        expect(b'Position ready.', 'save')
        expect(b'q9$ ', '#quit')
        expect(b'BEACON\r\n','zmachine /dd/beacon.z3')
        expect(b'Position ready.', 'restore')
        expect(b'You pocket the brass fuse.', 'take fuse')
        expect(b'Inside the signal tower','up')
        expect(b'Beacon restored in','fix lamp')
        expect(b'q9$ ')
        if 'RAAKATU_ROOT' in os.environ:
            src = Path(os.environ['RAAKATU_ROOT'])
            shutil.copy(src/'raakatu.z3',dd/'CMDS/raakatu_z3')
            moves = (src/'full_playthrough.txt').read_text().split('Full command list\n')[1].splitlines()[2:]
            expect(b'RAAKA-TU', 'zmachine /dd/CMDS/raakatu_z3')
            expect(b'> ')
            assert len(moves) == 100
            expect(b'dense damp dark jungle', 'north')
            expect(b'> ')
            expect(b'> ', 'save')
            expect(b'> ', 'south')
            expect(b'> ', 'restore')
            expect(b'dense damp dark jungle', 'look')
            expect(b'> ')
            expect(b'RAAKA-TU', 'restart')
            expect(b'> ')
            for move in moves[:-1]:
                expect(b'> ', move)
            expect(b'your score is 50.',moves[-1])
            expect(b'q9$ ', '#quit')
    finally:
        if guest:
            guest.terminate()
            guest.wait(timeout=5)
        dw.terminate()
        dw.wait(timeout=5)
