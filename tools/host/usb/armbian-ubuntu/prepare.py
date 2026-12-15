"""Проверка штатного образа NanoPi Zero2, без доступа к устройствам."""
import binascii
import hashlib
import lzma
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

if not __debug__:
    raise RuntimeError("Нельзя отключать проверки Python")
os.umask(0o077)

archive = Path('Armbian_community_26.11.0-trunk.137_Nanopi-zero2_resolute_current_6.18.64_minimal.img.xz')
raw = archive.with_suffix('')
archive_hash = '85ded87b0e541657481cadf1a05b9bf4ca7e01c605e700f1bfb1581e8bdd71cc'
image_hash = '18b9b1428a7f6f9eb176ab34e2bc6883ec96acbb571c6545c5763c11788c66f1'
size = 2592079872
fingerprint = 'DF00FAF1C577104B50BF1D0093D6889F9F0E78D5'
loader_hash = 'ec7b40d8fda20ebfc5fc81b5add9515793c987b45376c8deb85be0cc29e01a52'
boot = [
    (32768, 311296, '71f9407dc18a5a9f6afca54bc1d4bd5237deb78ba7a7bf92c4380bbd3c1c0a27'),
    (8388608, 1313280, '0641ee200ea68740fc2d96978d896401d23868ef7c3dc3556785418e874925f7')
]
parts = [('bootfs', 32768, 1081343), ('rootfs', 1081344, 5060607)]


def sha(path):
    assert path.is_file() and not path.is_symlink()
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify_sources():
    assert sha(Path('MiniLoaderAll.bin')) == loader_hash
    assert archive.stat().st_size == 372862608 and sha(archive) == archive_hash
    assert Path('archive.sha').read_text().split() == [archive_hash, archive.name]
    status = subprocess.run(
        ['gpgv', '--keyring', str(Path('image.gpg').resolve()), '--status-fd', '1',
         'archive.asc', str(archive)], capture_output=True, check=True, text=True
    ).stdout
    assert re.findall(r'^\[GNUPG:\] VALIDSIG ([0-9A-F]+) ', status, re.M) == [fingerprint]
    print('Подпись, SHA-256 архива и MiniLoader проверены')


def extract():
    assert shutil.disk_usage('.').free > size + (1 << 30)
    total = 0
    with lzma.open(archive, 'rb') as src, raw.open('xb') as dst:
        while chunk := src.read(4 << 20):
            total += len(chunk)
            assert total <= size
            dst.write(chunk)
        assert total == size
        dst.flush()
        os.fsync(dst.fileno())


def gpt(f, lba, sectors):
    f.seek(512*lba)
    h = bytearray(f.read(512))
    assert h[:8] == b'EFI PART'
    rev, length, crc = struct.unpack_from('<III', h, 8)
    assert rev == 65536 and 92 <= length <= 512
    h[16:20] = bytes(4)
    assert binascii.crc32(h[:length]) == crc
    here, other, first, last, uid, start, count, entry, check = struct.unpack_from('<4Q16sQIII', h, 24)
    assert (here, other) == (lba, sectors-lba)
    assert start == (2 if lba == 1 else sectors-33)
    assert (count, entry) == (128, 128)
    f.seek(start*512)
    data = f.read(count*entry)
    assert len(data) == count*entry and binascii.crc32(data) == check
    layout = []
    end = first - 1
    for i in range(0, len(data), entry):
        row = data[i:i+entry]
        if not any(row[:16]):
            continue
        a, b = struct.unpack_from('<QQ', row, 32)
        assert first <= a <= b <= last <= sectors-34 and end < a
        end = b
        label = row[56:128].decode('utf-16le').split('\0')[0]
        layout.append((label, a, b))
    return uid, first, last, data, layout


def verify_raw():
    assert raw.stat().st_size == size and sha(raw) == image_hash
    sectors = size // 512
    with raw.open('rb') as f:
        mbr = f.read(512)
        assert mbr[:4] == bytes(4) and mbr[450] == 238 and mbr[-2:] == b'\x55\xaa'
        primary = gpt(f, 1, sectors)
        assert primary == gpt(f, sectors-1, sectors) and primary[-1] == parts
        for offset, length, digest in boot:
            f.seek(offset)
            assert hashlib.sha256(f.read(length)).hexdigest() == digest
        for part, label in zip(parts, (b'armbi_boot', b'armbi_root')):
            f.seek(512*part[1]+1024)
            sb = f.read(1024)
            assert sb[56:58] == b'S\xef' and sb[120:136].rstrip(b'\0') == label
            blocks, = struct.unpack_from('<I', sb, 4)
            shift, = struct.unpack_from('<I', sb, 24)
            assert shift == 2 and blocks*4096 == (part[2]+1-part[1])*512
    print('Обе GPT, bootfs, rootfs, idbloader.img, u-boot.itb проверены')
    print('RAW OK', size, image_hash)


if __name__ == '__main__':
    if sys.argv[1:] not in (['extract'], ['check']):
        raise SystemExit('prepare.py extract | check')
    verify_sources()
    if sys.argv[1:] == ['extract']:
        extract()
    verify_raw()
