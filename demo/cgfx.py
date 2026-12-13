"""Build CGFX from an immutable nitros9-c-libs tree, never from working files."""
import os
from pathlib import Path
import subprocess
import tempfile

REVISION = '893ba985419d479ed610e68130450a1bfd81ba7f'


def build(out, kernel, tools, cc):
    root = Path(__file__).resolve().parents[1]
    default = root.parent.parent/'coco-shelf/nitros9-c-libs'
    checkout = Path(os.environ.get('NITROS9_C_LIBS_ROOT', default))
    dest = out/'cgfx'/REVISION
    with tempfile.TemporaryDirectory() as tmp:
        if not (checkout/'.git').exists():
            raise SystemExit(f'Set NITROS9_C_LIBS_ROOT to a nitros9-c-libs checkout containing {REVISION}')
        archive = subprocess.check_output([
            'git', '-C', checkout, 'archive', REVISION, 'cgfx/portable',
            'cgfx/q9', 'cgfx/include/cgfx.h', 'c3/cgfx_names.json'])
        subprocess.run(['tar', '-x', '-C', tmp], input=archive, check=True)
        # The pinned makefile accepts one port directory. Supply the shared
        # native headers separately for its Q9 runtime adapter.
        includes = [kernel.parents[2]/'lib/q9rt/native', kernel.parents[1]/'native']
        env = os.environ.copy()
        env['CPATH'] = os.pathsep.join([*(str(p) for p in includes), *filter(None, [env.get('CPATH')])])
        subprocess.run(['make', '-s', '-C', Path(tmp)/'cgfx/q9', 'all',
                        f'OUT={dest}', f'KERNEL={kernel}', f'TOOLS={tools}/common/include',
                        f'Q9_CC={cc}'], check=True, env=env)
    return dest
