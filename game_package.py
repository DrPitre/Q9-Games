"""Resolve selected games once for both disk staging and SD archives."""
import hashlib
import json
import re

from games import sierra
from stories import GAMES, DEFAULT, validate
from wildbits import themes
from game_scripts import allgames, gamestack, menu

FREE_AGI = ('bayou', 'dept')
GAME_COMMANDS = ('zmachine', 'agi', 'kalah')


def story_files():
    for name, digest in json.loads((GAMES.parents[1]/'stories.json').read_text()).items():
        if not re.fullmatch(r'[a-z0-9_-]{1,24}\.z3', name):
            raise ValueError('Invalid story filename '+name)
        source = GAMES/name
        data = source.read_bytes()
        validate(source.stem, data)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('Staged story changed '+name)
        yield source


def agi_file(name):
    if not re.fullmatch(r'[a-z0-9_-]{1,24}', name):
        raise ValueError('Invalid AGI name '+name)
    source = GAMES/(name+'.agi')
    validate_agi(name, source.read_bytes())
    return source


def validate_agi(name, data):
    if not 96 <= len(data) <= 0x200000 or not data.startswith(b'Q9AGI2\r\n'):
        raise ValueError('Invalid AGI bundle '+name)
    if name in sierra.GAMES and hashlib.sha256(data).hexdigest()!=sierra.GAMES[name]['sha256']:
        raise ValueError('Unexpected Sierra package '+name)


def selection(include_sierra=None):
    if include_sierra is not None:
        return [*FREE_AGI, *(sierra.GAMES if include_sierra else ())]
    index = GAMES.parents[1]/'agi.json'
    if index.exists():
        return json.loads(index.read_text())
    # Compatibility with existing builds that predate the AGI selection index.
    return [name for name in (*FREE_AGI, *sierra.GAMES) if (GAMES/(name+'.agi')).is_file()]


def package(commands, *, include_sierra=None):
    """Return source references so a symlink stage never copies game resources."""
    stories = list(story_files())
    if 'q9demo' in commands and not set(DEFAULT) <= {p.stem for p in stories}:
        raise ValueError('Build both default stories for q9demo')
    titles = stories + [agi_file(name) for name in selection(include_sierra)]
    entries = [('GAMES/'+p.name, p) for p in sorted(titles)]
    if not entries:
        raise ValueError('No games selected')
    yield from themes()
    yield from entries
    yield 'SCRIPTS/allgames', allgames(entries)
    yield 'SCRIPTS/gamestack', gamestack(len(entries))
    yield 'SCRIPTS/games', menu(commands, entries)
