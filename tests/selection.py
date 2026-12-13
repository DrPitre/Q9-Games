"""Exercise the game manifest with synthetic local packages and no network."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import game_package as games

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    folder = root/'DD/GAMES'
    folder.mkdir(parents=True)
    (root/'stories.json').write_text('{}')
    (root/'agi.json').write_text(json.dumps(['bayou','dept']))
    for name in ('bayou','dept','kq1','unselected'):
        (folder/(name+'.agi')).write_bytes(b'Q9AGI2\r\n'+bytes(100))
    with patch.object(games,'GAMES',folder), patch.object(games,'themes',return_value=[]):
        files = dict(games.package(['agi','walk']))
        assert {p for p in files if p.startswith('GAMES/')} == {'GAMES/bayou.agi','GAMES/dept.agi'}
        assert files['SCRIPTS/gamestack'].endswith(b'/w3 select\r')
        assert b'echo walk ' in files['SCRIPTS/games']
        assert b'echo cgfx ' not in files['SCRIPTS/games']
        assert b'unselected' not in files['SCRIPTS/allgames']
        assert games.selection(False)==list(games.FREE_AGI)
        for name in ('kq1','../outside'):
            (root/'agi.json').write_text(json.dumps([name]))
            try:
                list(games.package(['agi']))
            except ValueError:
                continue
            raise AssertionError('Accepted invalid package '+name)
print('PASS selected games, cascade, menu, path checks and Sierra pins')
