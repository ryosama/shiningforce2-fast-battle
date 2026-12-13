"""Generate a deterministic BPS patch from the verified US ROM and build output."""
from pathlib import Path
from struct import pack
from zlib import crc32
import argparse
import hashlib

ROOT = Path(__file__).resolve().parent
SOURCE_SHA = '9adf662d09881f58ec37d174ab01e87a7fcfb24700b5f84b26c0cd4f351509e9'
TARGET_SHA = '5eba9c84a789a369b93e63d1cdd64ab90d7abb5e87f18bdb0c29396362661fe2'


def number(n):
    """BPS integers use a high stop bit and a bias for each extra digit."""
    while n >= 128:
        yield n & 127
        n = (n >> 7) - 1
    yield n | 128


def patch(source, target):
    if len(source) != len(target):
        raise ValueError('This encoder expects equal-length files')
    result = bytearray(b'BPS1')
    for value in (len(source), len(target), 0):
        result.extend(number(value))
    start = 0
    while start < len(source):
        changed = source[start] != target[start]
        end = start + 1
        while end < len(source) and (source[end] != target[end]) == changed:
            end += 1
        # SourceRead references original bytes. TargetRead stores only edits.
        result.extend(number(((end - start - 1) << 2) | changed))
        if changed:
            result.extend(target[start:end])
        start = end
    result.extend(pack('<II', crc32(source), crc32(target)))
    result.extend(pack('<I', crc32(result)))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, nargs='?',
                        default=ROOT.parent / 'Shining Force II (U) [!].bin')
    source = parser.parse_args().source.read_bytes()
    target = (ROOT / 'build/SF2-Fast-Alpha6.bin').read_bytes()
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA:
        raise SystemExit('Incorrect source ROM')
    if hashlib.sha256(target).hexdigest() != TARGET_SHA:
        raise SystemExit('Build does not match Alpha 0.6')
    output = ROOT / 'patches/SF2-Fast-Battle-v0.6.bps'
    output.parent.mkdir(exist_ok=True)
    output.write_bytes(patch(source, target))
    print(output.name, hashlib.sha256(output.read_bytes()).hexdigest())
