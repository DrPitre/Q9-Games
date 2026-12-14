"""Run on a clean Pi 400 desktop via the idle serial shell."""
import argparse
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from install import InstallSerial, kernel
sys.path.insert(0, str(kernel/'tests/usb'))
from window_hardware import command, usage


def test(link):
    initial = tuple(map(int, usage(link)))
    jobs = []
    def check():
        expected = (initial[0] + len(jobs)*16384, initial[1] + len(jobs)*32)
        for attempt in range(20):
            reply = command(link, 'gplist')
            values = re.search(r'(\d+) used, (\d+) buffers', reply)
            if values and tuple(map(int, values.groups())) == expected:
                frames = re.findall(r'^([0-9A-F]{2})  ([0-9A-F]{2})  Packed +32x32 +512', reply, re.M)
                assert len(set(frames)) == len(jobs)*32
                assert len({group for group, _ in frames}) == len(jobs)
                print('PASS', len(jobs), 'copies,', *expected, flush=True)
                return
            time.sleep(.1)
        raise AssertionError((expected, reply[-200:]))

    def stop():
        pid = jobs[-1]
        # Only signal a child still running Walk.
        if re.search(rf'^ *{pid} +.* walk\s*$', command(link,'procs'), re.M):
            command(link, f'kill {pid}')
        jobs.pop()

    command(link,'iniz -k w2')
    try:
        for unit in range(2,10):
            device = f'/w{unit}' if unit <= 7 else '/w'
            reply = command(link, f'walk <>>>{device} &', r'\+\d+')
            jobs.append(int(re.search(r'\+(\d+)', reply)[1]))
        check()
        while jobs:
            stop()
            if len(jobs) in (3,1,0):
                check()
    finally:
        while jobs:
            stop()
        command(link, 'deiniz w2')
    command(link,'window /w1 size','80 x 24')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('device')
    link = InstallSerial(parser.parse_args().device)
    try:
        test(link)
    finally:
        link.close()
