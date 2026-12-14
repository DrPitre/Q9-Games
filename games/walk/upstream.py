"""Select the original Walk 1.2 animation routines from the pinned OS-9 C port."""
from hashlib import sha256
import io
import os
from pathlib import Path
import subprocess
import tarfile

from games.sierra import PIN

HASHES = {
    'walk.c': '22dbb41fd8d229f55d180e42e6d811af98801ab2ff8ef06edc989daff07aac45',
    'walkoth.c': 'c4444b09c394d3cdbac0dd824b767228369f3b0352b5c5bf58c16449405f9714',
    'sys/walk.ike': 'cbcfd2a5d0a3e90a442d7985abb49a63f5368480ee9e98f7e8ab116878382a61',
}


def inputs():
    checkout = os.getenv('NITROS9_GAMES_ROOT')
    if checkout:
        cmd = ['git', '-C', checkout, 'archive', PIN['revision'], 'walk']
    else:
        url = f"https://codeload.github.com/{PIN['repository']}/tar.gz/{PIN['revision']}"
        cmd = ['curl', '-fsSL', '--retry', '2', url]
    files = {}
    with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(cmd)), mode='r|*') as archive:
        for item in archive:
            path = item.name if checkout else item.name.partition('/')[2]
            name = path.removeprefix('walk/')
            if not path.startswith('walk/') or name not in HASHES or not item.isfile():
                continue
            data = archive.extractfile(item).read()
            if sha256(data).hexdigest() != HASHES[name]:
                raise ValueError('Unexpected Walk input ' + name)
            files[name] = data
    if files.keys() != HASHES.keys():
        raise ValueError('Incomplete Walk source archive')
    return files


def between(source, first, last):
    start = source.index(first)
    return source[start:source.index(last, start)]


def prepare(out):
    files = inputs()
    first = files['walk.c'].decode('ascii')
    second = files['walkoth.c'].decode('ascii')
    # Keep the animation, movement, key bindings, phrases and action selection.
    # Q9 provides its own startup, clock, text placement and device management.
    code = between(first, '/*  Walk', '#include') + between(first, '#define REST', 'extern long')
    code += between(second, 'static int palet', '/* These palet')
    body = between(first, 'Bloat()\n{', '\nThetime()\n{')
    body += '\n' + between(second, 'Tap(wtd)\n', '\nError()\n{')
    for name in ('Bloat', 'Wave', 'Talk', 'Walk'):
        body = body.replace(name+'()\n{', 'static void '+name+'(void)\n{')
    for name, arg in [('Tap','wtd'), ('Move','dir'), ('CalOfset','dir')]:
        result = 'int' if name == 'Move' else 'void'
        body = body.replace(f'{name}({arg})\nint {arg};', f'static {result} {name}(int {arg})')
    body = body.replace('KeyHit(hit)\nchar hit;', 'static int KeyHit(char hit)')
    body = body.replace('Error();', 'return 0;').replace('rand(', 'pick(')
    body = body.replace('Clear(wpath);', 'CGfxClear(wpath,0); CGfxPresent(wpath);')
    # The original relied on 6809 execution speed to pace its walking frames.
    body = body.replace('PutBlk(wpath,pid,lopx+ofset,manx,many);\n               }',
                        'PutBlk(wpath,pid,lopx+ofset,manx,many);\n               tsleep(3);\n               }')
    body = body.replace('CurXY(wpath,curx,cury);\n     printf("%s\\n",says);', 'caption(curx,cury,says);')
    body = body.replace('CurXY(wpath,0,cury);\n     printf("                                        \\n");',
                        'caption(0,cury,0);')
    body = body.replace('sleep(paus);', 'pause_seconds(paus);')
    action = between(first, 'switch (wtd)', '\n          }\n}')
    code += '\n' + body + '\nstatic void perform(int wtd)\n{\n' + action + '\n}\n'
    folder = out/'walk'
    folder.mkdir(exist_ok=True)
    (folder/'walk.inc').write_text(code)
    icons = out/'DD/SYS/walk.ike'
    icons.parent.mkdir(parents=True, exist_ok=True)
    icons.write_bytes(files['sys/walk.ike'])
    return folder
