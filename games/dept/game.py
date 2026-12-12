"""Fetch Monotio's MIT-licensed Adventure Department without vendoring game data."""
import hashlib
from io import BytesIO
import subprocess
from zipfile import ZipFile

REV = '1a258f730af2a175d6b409ba1522151773c5a896'
URL = f'https://raw.githubusercontent.com/monotio/agi/{REV}/app/test/formats/tutorial-1.1.zip'
SHA256 = 'a8f13e84f2f267eee72f726fdb824cffaf578fb6e1733c8c4d797b65ef279fd2'


def resources(out):
    cache = out / 'dept.zip'
    data = cache.read_bytes() if cache.exists() else b''
    if hashlib.sha256(data).hexdigest() != SHA256:
        data = subprocess.check_output(['curl', '-fsSL', '--retry', '2', URL])
        if hashlib.sha256(data).hexdigest() != SHA256:
            raise ValueError('Adventure Department archive checksum mismatch')
        cache.write_bytes(data)
    with ZipFile(BytesIO(data)) as archive:
        return {name.lower(): archive.read(name) for name in
                ('LOGDIR', 'PICDIR', 'VIEWDIR', 'SNDDIR', 'OBJECT', 'WORDS.TOK', 'VOL.0')}
