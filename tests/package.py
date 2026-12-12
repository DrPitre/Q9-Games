"""Verify pin enforcement, offline staging and changes to the SD selection."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
import stories

with TemporaryDirectory() as tmp:
    dest = Path(tmp)/'DD/GAMES'
    with patch.object(stories, 'GAMES', dest):
        pins = stories.MANIFEST['infocom']['stories']
        assert len(pins) == 21
        with patch.object(stories, 'fetch', return_value=b'bad data'):
            with patch.dict(os.environ, {'INFOCOM_ROOT': ''}):
                try:
                    stories.catalog()
                except ValueError as error:
                    assert 'SHA-256' in str(error)
                else:
                    raise AssertionError('corrupt catalog accepted')
        selected = stories.stage(['beacon','beacon'])
        assert set(selected) == {'beacon.z3'}
        data = (dest/'beacon.z3').read_bytes()
        for name in ['raakatu', *pins]:
            try:
                stories.validate(name, data)
            except ValueError as error:
                assert 'SHA-256' in str(error)
            else:
                raise AssertionError('wrong release accepted')
        (dest/'personal.z3').write_bytes(b'keep')
        assert stories.stage([]) == {}
        assert list(dest.iterdir()) == [dest/'personal.z3']
print('PASS catalog integrity, story pins, deduplication and selection cleanup')
