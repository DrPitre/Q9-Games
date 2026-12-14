"""Package a local, uncompressed AGI v2 directory without changing resources."""
from pathlib import Path
from struct import pack
import re

SLOTS = ['logdir','picdir','viewdir','snddir','object','words.tok'] + [f'vol.{i}' for i in range(16)]


def bundle(files):
    for name in ('logdir','object','words.tok','vol.0'):
        if not files.get(name):
            raise ValueError('Missing AGI v2 resource: '+name)
    parts=[files.get(n,b'') for n in SLOTS]
    if any(len(p)>0x110000 for p in parts):
        raise ValueError('AGI file too large')
    for d in parts[:4]:
        if len(d)%3 or len(d)>768:
            raise ValueError('Invalid AGI directory size')
        for i in range(0,len(d),3):
            entry=int.from_bytes(d[i:i+3],'big')
            if entry==0xffffff:
                continue
            vol,off=entry>>20,entry&0xfffff
            b=parts[6+vol]
            if (off+5>len(b) or b[off:off+3]!=bytes((18,52,vol)) or
                    off+5+int.from_bytes(b[off+3:off+5],'little')>len(b)):
                raise ValueError('Invalid AGI v2 volume entry')
    return b'Q9AGI2\r\n'+pack('<22I',*map(len,parts))+b''.join(parts)


def coco_resources(files):
    """Normalize CoCo volumes to AGI v2."""
    from games.coco import expand
    result = dict(files)
    offsets = {}
    volumes = {}
    for name in SLOTS[:4]:
        directory = bytearray(files.get(name, b''))
        if len(directory) % 3 or len(directory) > 768:
            raise ValueError('Invalid CoCo directory size')
        for i in range(0, len(directory), 3):
            entry = int.from_bytes(directory[i:i+3], 'big')
            if entry == 0xffffff:
                continue
            vol, off = entry >> 20, entry & 0xfffff
            key = f'vol.{vol}'
            if entry not in offsets:
                src = files.get(key, b'')
                if off + 7 > len(src) or src[off:off+2] != b"\x12\x34" or src[off+2] & 127 != vol:
                    raise ValueError(f'Invalid CoCo resource in {key} at {off}')
                size = int.from_bytes(src[off+3:off+5], 'little')
                stored = int.from_bytes(src[off+5:off+7], 'little')
                if not size or not stored or off + 7 + stored > len(src):
                    raise ValueError('Invalid CoCo resource length')
                data = expand(src[off+7:off+7+stored], size, name, src[off+2] & 128)
                dest = volumes.setdefault(key, bytearray())
                if len(dest) > 0xfffff:
                    raise ValueError('CoCo volume offset exceeds 20 bits')
                offsets[entry] = (vol << 20) | len(dest)
                dest.extend(bytes((18, 52, vol)) + src[off+3:off+5])
                dest.extend(data)
            directory[i:i+3] = offsets[entry].to_bytes(3, 'big')
        result[name] = directory
    result.update(volumes)
    return result


def stage(name,files):
    if not re.fullmatch('[a-z0-9_-]{1,24}',name):
        raise ValueError('Use a short lowercase game name')
    dest=Path(__file__).resolve().parent/'build/DD/GAMES'/(name+'.agi')
    dest.parent.mkdir(exist_ok=True,parents=True)
    dest.write_bytes(bundle(files))
    print(dest)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--coco', action='store_true', help='convert CoCo volumes')
    parser.add_argument('name')
    parser.add_argument('directory',type=Path)
    args=parser.parse_args()
    files = {p.name.lower(): p.read_bytes() for p in args.directory.iterdir()
             if p.is_file() and p.name.lower() in SLOTS}
    stage(args.name, coco_resources(files) if args.coco else files)
