"""Normalize seven-byte AGI volume entries for the five-byte Q9 loader."""


def lzw(src, size):
    # AGI codes are stored low bit first. Codes 256 and 257 clear and stop.
    base = [bytes([n]) for n in range(256)] + [None, None]
    table = base.copy()
    bits = 9
    previous = b''
    out = bytearray()
    pending = count = 0
    for byte in src:
        pending |= byte << count
        count += 8
        if count < bits:
            continue
        code = pending & ((1 << bits) - 1)
        pending >>= bits
        count -= bits
        if code == 256:
            table = base.copy()
            bits = 9
            previous = b''
            continue
        if code == 257:
            break
        if code < len(table):
            value = table[code]
        elif code == len(table) and previous:
            value = previous + previous[:1]
        else:
            raise ValueError(f'Invalid LZW code {code} at {len(table)}')
        if previous and len(table) < 2048:
            table.append(previous + value[:1])
            if len(table) == (1 << bits) and bits < 11:
                bits += 1
        out.extend(value)
        if len(out) > size:
            raise ValueError('Overlong LZW resource')
        previous = value
    if len(out) != size:
        raise ValueError(f'LZW size mismatch {len(out)} vs {size}')
    return out


def picture(src, size):
    # Packed pictures use a four-bit colour after F0 or F2.
    out = bytearray()
    nibbles = iter(n for b in src for n in (b >> 4, b & 15))
    try:
        while len(out) < size:
            op = next(nibbles) * 16 + next(nibbles)
            out.append(op)
            if op in (0xf0, 0xf2):
                out.append(next(nibbles))
    except StopIteration:
        raise ValueError('Truncated packed picture') from None
    if len(out) != size:
        raise ValueError('Packed picture size mismatch')
    return out


def expand(data, size, kind, packed):
    if packed:
        return picture(data, size)
    if len(data) == size:
        return data
    out = lzw(data, size)
    if kind == 'logdir':
        # LZW logic messages are plain. Q9's v2 reader expects encoded text.
        header = 2 + int.from_bytes(out[:2], 'little')
        if header + 3 > size:
            raise ValueError('Truncated message header')
        start = header + 3 + 2 * out[header]
        if start > size:
            raise ValueError('Truncated message table')
        key = b'Avis Durgan'
        for i in range(start, size):
            out[i] ^= key[(i-start) % len(key)]
    return out
