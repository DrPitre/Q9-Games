"""Adapt Knudsen's two games from the same pinned checkout as Walk."""
import os
from pathlib import Path
import re
import subprocess
from games.sierra import PIN


def prepare(out, host=False):
    default = Path(__file__).resolve().parents[4]/'coco-shelf/nitros9-games'
    repo = Path(os.getenv('NITROS9_GAMES_ROOT', default))
    def read(name):
        path = 'kalah/'+name+'.c'
        if (repo/'.git').exists():
            data = subprocess.check_output(['git','-C',repo,'show',PIN['revision']+':'+path])
        else:
            url = f"https://raw.githubusercontent.com/{PIN['repository']}/{PIN['revision']}/{path}"
            data = subprocess.check_output(['curl','-fsSL','--retry','2',url])
        return data.decode('ascii').replace('\r\n','\n').replace('\r','\n')

    # Convert C3 declarations before compiling one translation unit. Preserve
    # signed scores on ARM and use the portable move generator, never move.a.
    source = '\n'.join(read(name) for name in ('movesrc','eval','show','kalah'))
    source = source.split('/* Only decimal integer input')[0]
    source = re.sub(r'extern char makel\(\).*?;', '', source)
    source = re.sub(r'\bdirect ', '', source)
    source = re.sub(r'\babort\b', 'restart_game', source)
    for old,new in [
        (r'char count\(board\) char \*board;', 'char count(char *board)'),
        (r'char makel\(move,oldbrd,newbrd\)\s+char move, oldbrd\[\], newbrd\[\];',
         'char makel(char move,char *oldbrd,char *newbrd)'),
        (r'char eval\(board,ply,movout,stuck,sofar,when\)\s+char board\[\],ply, \*movout,stuck,sofar;',
         'char eval(char *board,char ply,char *movout,char stuck,char sofar,int when)'),
        (r'show\(board\) char board\[\];', 'void show(char *board)'),
        (r'swap\(brd,nbrd\) char \*brd,\*nbrd;', 'void swap(char *brd,char *nbrd)'),
        (r'main\(\)\s*\{', 'int main(void) {'),
        (r'(humove|comove)\(\)\s*\{', r'void \1(void) {'),
        (r'c = getchar\(\);  getchar\(\);', 'c = read_choice();'),
        (r'getchar\(\);\s*/\* eat the newline \*/', ''),
        (r'scanword\(&word\); getchar\(\);', 'scanword(&word);'),
        (r'getchar\(\);', '(void)read_choice();'),
        (r'setbuf\(stdout,0\);', ''),
        (r'putchar\(cursor\);', ''),
        (r'_strass\(', 'memcpy('),
    ]:
        source, count = re.subn(old,new,source)
        if not count:
            raise ValueError('Unexpected Kalah source near '+old)
    source = source.replace('exit(0);','return 0;')
    if not host:
        # Q9 printf expands CR into CRLF. Leave character constants alone.
        source = re.sub(r'"(?:[^"\\]|\\.)*"', lambda m: m[0].replace(r'\n', r'\r'), source)
    dest = out/'kalah-src'
    dest.mkdir(exist_ok=True, parents=True)
    (dest/'engine.inc').write_text(source)
    return ['-I'+str(dest),'-fsigned-char']
