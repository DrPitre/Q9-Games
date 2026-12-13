"""Build the game overview from the titles in the selected distribution."""
from pathlib import Path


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


def menu(commands, entries):
    """Advertise optional applications only when the profile supplies them."""
    lines = ['Q9 games', 'allgames   Launch AGI and Z-machine games',
             'gamestack  Cascade game windows']
    for name, description in [('q9demo', 'Window and game demo'), ('cgfx', 'Animated landscape'),
                              ('walk', 'Walk 1.2 screen saver'), ('solitaire', 'Pyramid Solitaire'),
                              ('kalah', 'Kalah or Pigeon Plague'), ('play', 'Audio test')]:
        if name in commands:
            lines.append(name.ljust(11)+description)
    lines.append('Type the interpreter followed by a game name')
    for extension, interpreter in [('.agi', 'agi'), ('.z3', 'zmachine')]:
        names = sorted(Path(path).stem for path, _ in entries if path.endswith(extension))
        if names and interpreter not in commands:
            raise ValueError('Missing interpreter '+interpreter)
        for pos in range(0, len(names), 6):
            lines.append(interpreter.ljust(11)+' '.join(names[pos:pos+6]))
    lines += ['Window demos   wgrid wstack wdraw wcheck wlayer w80', 'Press Ctrl-Q to leave AGI']
    return ''.join('echo '+line+'\r' for line in lines).encode('ascii')


def gamestack(count):
    return f'window /w1 cascade\rwindow /w{count+1} select\r'.encode('ascii')
