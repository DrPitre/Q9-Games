"""Build Zack C. Sessions' OS-9 sources from the user's pinned local tree."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess

from games.sierra import PIN

HASHES = {
    'solitaire.c': 'b196fa33b6d43d8bae5dfe61dd839f1650e5caeafb0aca534f563041ed617ca7',
    'solitaire.h': '2e1543fda7202af567718a7c7ac2d57f30a3b31050138f70fe14d5cac2dc3c09',
    'docs/solitaire.doc': '77a5d3b8d124a058e4686c6077e3fbc1dc157ecbfc40f75308d24e0e6d8cf55a',
}


def original(name):
    default = Path(__file__).resolve().parents[4]/'coco-shelf/nitros9-games'
    repo = Path(os.getenv('NITROS9_GAMES_ROOT', default))
    if not (repo/'.git').exists():
        raise SystemExit('Set NITROS9_GAMES_ROOT to your nitros9-games checkout')
    data = subprocess.check_output(['git', '-C', repo, 'show', PIN['revision']+':solitaire/'+name])
    if sha256(data).hexdigest() != HASHES[name]:
        raise ValueError('Unexpected Solitaire input '+name)
    return data.decode('ascii').replace('\r\n','\n').replace('\r','\n')


def between(s, start, end):
    return s[s.index(start):s.index(end, s.index(start))]


def fonts(folder):
    from wildbits import source
    data = source('level2/sys/stdfonts.asm')
    if sha256(data).hexdigest() != 'eaa7d4ffda321f4b4df3a7ab077b2073bb345bbc03ec55d8d4b6acc4e0fd2dbb':
        raise ValueError('Unexpected NitrOS-9 font source')
    with (folder/'fonts.inc').open('w') as out:
        for index, name in enumerate(('regular', 'small'), 1):
            section = between(data.decode('latin1'), f'set{index} ', f'set{index+1} ')
            rows = re.findall(r'\bfcb\s+%([01]{8})', section)
            if len(rows) != 128*8:
                raise ValueError('Invalid font size')
            out.write('static const uint8_t '+name+'[] = {'+','.join(str(int(r,2)) for r in rows)+'};\n')


def prepare(out):
    src, header = original('solitaire.c'), original('solitaire.h')
    notice = original('docs/solitaire.doc')
    folder = out/'solitaire'
    folder.mkdir(exist_ok=True)
    fonts(folder)
    # Use the existing data, drawing, deal and rule implementations. Supply
    # Q9 window setup and event handling in q9.c. Keep the original credits.
    code = src[:src.index('#define MAIN')]
    code += between(src, '#define TRUE', ' MSRET msinfo;')
    code += between(src, ' int x, y;', '#include "solitaire.h"')
    code += header[:header.index('sighandler(sig)')]
    code += header[header.index('check_loc(x, y, v, i, j)'):]
    code += '\n' + between(src, 'de_sel()\n{', 'main()\n{')
    code += 'static void play(void)\n{\n    int i, j, code;\n'
    code += src[src.index('/*\n    Introduction Routine'):]
    # Convert K&R declarations for the freestanding C11 toolchain.
    for name, args in {
        'd_suit':'char *p, int x, int y', 'd_card':'int i, int j, int card, int suit',
        'check_loc':'int x, int y, int *v, int *i, int *j', 'refresh':'int i, int j',
        'end_game':'char *name', 'dfn_stuff':'void', 'new_display':'void',
        'deal_deck':'void', 'de_sel':'void', 's_pile':'void', 's_pyr':'void'
    }.items():
        code, n = re.subn(r'^'+name+r' *\([^)]*\)\n(?: [^\n]+;\n)*\{',
                          'static void '+name+'('+args+')\n{', code, flags=re.M)
        if n != 1:
            raise ValueError('Expected one function '+name)
    # Avoid static pointer relocations and the original time-of-day seed.
    code = code.replace('char *letters[]', 'static const char letters[][3]')
    code = code.replace('    struct sgtbuf tim;', '')
    code = code.replace(between(code, '    getime(&tim);', '/*  shuffle'), '')
    code = code.replace('rand()/630', 'next_card()')
    code = code.replace('won_game = 0;', 'won_game = pisel = pysel = selcnt = 0;')
    # The original can deal beyond the end if the last waste card was removed.
    code = code.replace('if (some_used) {', 'if (some_used && pptr > 0) {')
    code = code.replace('for(i=0; i<3; ++i)', 'for(i=0; i<3 && dptr<52; ++i)')
    # The monitor is RGB. WINMAN owns the pointer and OS signal handling.
    code = re.sub(r'^ +(?:_ss_mous|_ss_msig|SetGC|Bell)\(.*?\);\n|^ +sigcode=0;\n', '', code, flags=re.M)
    code = code.replace('tsleep(0);','cwait(&x,&y);')
    code = code.replace('exit(0);','return;').replace('end_game("Pyramid Solitaire");','end_game("Pyramid Solitaire"); return;')
    code = code.replace('    dfn_stuff();','    dfn_stuff();\n    if (!cards_ready()) { failed = 207; return; }')
    code = code.replace('    int cx, cy;','').replace('    char card_name[3];','')
    code = re.sub(r'^ +c[xy] *[+=].*;\n','',code,flags=re.M)
    for name in ('puts','write','CurXY','FColor','BColor','Font','PSet','Clear','ErLine','ErEOLine'):
        code = re.sub(r'\b'+name+r'\(', 'game_'+name+'(', code)
    code = code.replace('cwait(&x,&y);','cwait(&x,&y); if (quit_requested) return;')
    code = re.sub(r'SetDPtr\(path,(\d+),(\d+)\);\s+Circle\(path,9\);',
                  lambda m: f'CGfxCircle(path,{int(m[1])//2},{int(m[2])-1},5,RED);', code)
    # Include original distribution terms in the command itself.
    code += '\nstatic const char notice[] = '+json.dumps(notice.replace('\n','\r\n'))+';\n'
    (folder/'solitaire.inc').write_text(code)
    return folder
