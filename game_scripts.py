"""Build the game overview from the titles in the selected distribution."""
from pathlib import Path


def allgames(files, *, wildcard=True):
    """Derive the Q9 procedure from this collection, ignoring stale build files."""
    lines = ['window /w1 mosaic', 'window /w1 title Q9']
    games = [Path(path) for path, _ in files if path.startswith('GAMES/')]
    if len(games) > 18:
        raise ValueError('The overview has space for 18 games')
    if not wildcard and len(games) + 2 > 4:
        lines.insert(0, 'load -d /dd/SYS/gamewins')
    for unit, game in enumerate(games, 2):
        interpreter = {'.agi': 'agi', '.z3': 'zmachine'}[game.suffix]
        device = f'/w{unit}' if not wildcard or unit <= 7 else '/w'
        lines += [f'{interpreter} {game.stem} <>>>{device} &',
                  f'window /w{unit} title {game.stem}']
    controls = len(games)+2
    lines += ['iniz -k w' if wildcard and controls > 7 else f'iniz -k w{controls}',
              f'window /w{controls} title Controls', f'display 1b 71 00 0c <>/w{controls}']
    lines += [f'echo {hint} <>/w{controls}' for hint in
              ('Click a game', 'Alt-Enter zoom', 'Ctrl-Left or Right', 'Alt-M overview', 'Alt-F1 shell')]
    lines += ['window /w1 mosaic', 'window /w1 select']
    return ('\r'.join(lines)+'\r').encode('ascii')
