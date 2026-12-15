"""USB-C, RK3528. Armbian Ubuntu после FriendlyElec Debian 13 либо повтор того же выпуска."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare as m
from prepare import sha

if not __debug__:
    raise RuntimeError("Нельзя отключать проверки Python")
tool = './src/rkdeveloptool'
backup = Path('before-resolute')
stamp = Path('inspection.json')
n = 488554496
source_digest = '19f00dd8d665e4e13b7e8548c3b66699b6871c88d9e561b1056a456f5a8d22bc'
source_loader = '1b85c9fc51728c3673aa2473f79b0db9d43ea157940f8636a5c4dbd0ebaf3553'
old_layout = [
    ('uboot', 16384, 24575), ('misc', 24576, 32767), ('dtbo', 32768, 40959),
    ('resource', 40960, 73727), ('kernel', 73728, 155647), ('boot', 155648, 221183),
    ('recovery', 221184, 286719), ('rootfs', 286720, 3825663), ('userdata', 3825664, n-34)
]

repeat = sys.argv[1:] in (['inspect-ubuntu'], ['--reinstall-ubuntu'])
expanded = [('bootfs', 32768, 1081343), ('', 1081344, 483655679)]
start_file = 'first-16MiB.bin' if repeat else 'lba0-to-rootfs.bin'


def query(*args):
    assert args[0] in ('ld','rid','rci','rfi','rl','rcb')
    r=subprocess.run([tool,*args],capture_output=True,timeout=90,check=True)
    data=r.stdout.decode(errors='replace').strip()
    if 'fail' in data.lower(): raise RuntimeError(args[0])
    return data

def identify():
    instance=query('ld')
    if not re.fullmatch(r'DevNo=1\s+Vid=0x2207,Pid=0x350c,LocationID=\d+\s+(Maskrom|Loader)',instance):
        raise RuntimeError("Нужна единственная плата RK3528")
    assert '38 32 35 33' in query('rci')
    assert '45 4D 4D 43' in query('rid')
    assert re.search(r'Flash Size:\s+488554496 Sectors\b',query('rfi'))
    assert re.search(r"Direct LBA:\s+enabled", query("rcb"))
    return instance

def read(start,count,path):
    assert not path.exists() and 0<=start<n and 0<count<=0x46000 and start+count<=n
    query('rl',str(start),str(count),str(path))
    assert path.stat().st_size==512*count

def stream_digest(tmp,start,count,orig=None):
    h=hashlib.sha256()
    path=tmp/'readback'
    for offset in range(0,count,262144):
        size=min(262144,count-offset)
        read(start+offset,size,path)
        with path.open('rb') as actual:
            while data:=actual.read(1<<20):
                if orig and data!=orig.read(len(data)):
                    raise ValueError(f'Несовпадение в блоке с сектора {start+(orig.tell()-len(data))//512}')
                h.update(data)
        path.unlink()
        if count>262144 and ((offset+size)%1048576==0 or offset+size==count):
            print('Прочитано МиБ',(offset+size)//2048)
    if orig: assert orig.read(1)==b''
    return h.hexdigest()


def read_old(tmp):
    lo = tmp/start_file
    hi = tmp/'gpt-secondary.bin'
    read(0, 32768 if repeat else 0x46000, lo)
    read(n-33, 33, hi)
    with lo.open('rb') as f:
        layout = m.gpt(f, 1, n)
        if repeat:
            assert layout[-1] == expanded
            # После расширения в испытанном выпуске p2 не имеет имени в GPT.
            import uuid
            assert uuid.UUID(bytes_le=layout[3][128:144]) == uuid.UUID('0fc63daf-8483-4772-8e79-3d69d8477de4')
            with m.raw.open('rb') as raw:
                source = m.gpt(raw, 1, m.size//512)
                assert layout[0] == source[0] and layout[3][:128] == source[3][:128]
                raw.seek(34*512)
                f.seek(34*512)
                assert f.read() == raw.read((32768-34)*512)
            for offset, length, digest in m.boot:
                f.seek(offset)
                assert hashlib.sha256(f.read(length)).hexdigest() == digest
            for part, label in zip(expanded, (b'armbi_boot', b'armbi_root')):
                p = tmp / 'superblock'
                read(part[1]+2, 2, p)
                sb = p.read_bytes()
                p.unlink()
                assert sb[56:58] == b'S\xef' and sb[120:136].rstrip(b'\0') == label
                assert int.from_bytes(sb[24:28], 'little') == 2
                assert int.from_bytes(sb[4:8], 'little') * 8 == part[2] + 1 - part[1]
        else:
            assert layout[-1] == old_layout
            for start in (64, 1088):
                f.seek(start*512)
                assert hashlib.sha256(f.read(309248)).hexdigest() == source_loader
            f.seek(40960*512)
            assert hashlib.sha256(f.read(16 << 20)).hexdigest() == '3e9da745a5ae9d5be2817b9c825834d972fdff320103c8f305059ac0d1bc7c64'
    with hi.open('rb') as f:
        class Tail:
            def seek(self, pos):
                return f.seek(pos - (n-33)*512)
            def read(self, length):
                return f.read(length)
        assert m.gpt(Tail(), n-1, n) == layout
    return [sha(lo), sha(hi)]


def inspect(tmp):
    assert not stamp.exists() and not Path('install-started').exists()
    instance = identify()
    if not backup.exists():
        backup.mkdir(mode=0o700)
        original = read_old(backup)
    else:
        original = [sha(backup/f) for f in (start_file, 'gpt-secondary.bin')]
    assert read_old(tmp) == original
    if not repeat:
        assert stream_digest(tmp, 286720, 3538944) == source_digest
    assert identify() == instance
    stamp.write_text(json.dumps([instance, sha(Path(tool)), original]))
    print('INSPECT OK.', 'Armbian Ubuntu' if repeat else 'FriendlyElec Debian', '— проверены GPT и копия загрузочной области')


def guard(tmp):
    instance,tool_sha,old=json.loads(stamp.read_bytes())
    assert sha(Path(tool))==tool_sha and identify()==instance
    assert [sha(backup/f) for f in (start_file,'gpt-secondary.bin')]==old
    assert read_old(tmp)==old
    assert identify()==instance
    return instance

def erase():
    proc=subprocess.Popen([tool,'ef'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    last=0
    success=False
    for line in proc.stdout:
        found=re.search(rb'Erase Flash total (\d+), current (\d+)',line)
        if found:
            total,done=map(int,found.groups())
            value=100*done//total
            if value>=last+10 or value==100:
                print('Очистка',value,'%')
                last=value
        elif b'Erasing flash complete.' in line:
            success=True
        elif line.strip():print(line.decode(errors='replace')[-160:])
    if proc.wait()!=0 or not success: raise RuntimeError('ef: очистка не подтверждена')

def write_one(name,job):
    start,count,p,digest=job
    assert sha(p)==digest and p.stat().st_size==count*512
    print('Запись',name,start,count*512)
    last=0
    proc=subprocess.Popen([tool,'wl',str(start),str(p)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    for line in proc.stdout:
        found=re.search(rb'Write LBA from file \((\d+)%\)',line)
        if found:
            value=int(found[1])
            if value>=last+20 and count>500000:print(name,'записано',value,'%')
            if value>=last+20 or value==100:last=value
        elif line.strip():print(line.decode(errors='replace')[-150:])
    code=proc.wait()
    if code or last!=100:raise RuntimeError(f'{name} wl returned {code} at {last}')


def empty(tmp, start, count):
    p = tmp/'probe'
    read(start, count, p)
    data = p.read_bytes()
    p.unlink()
    assert data.count(0) == len(data) or data.count(255) == len(data)


def verify_target(tmp, instance):
    assert identify() == instance
    with m.raw.open('rb') as f:
        actual = stream_digest(tmp, 0, m.size//512, f)
    assert actual == m.image_hash
    empty(tmp, n-33, 33)
    assert identify() == instance
    Path('verified').write_text(actual+'\n')
    print('VERIFIED', m.size, actual)


def install(tmp):
    instance = guard(tmp)
    with Path('install-started').open('x') as stampfile:
        stampfile.write(m.image_hash)
    start = time.monotonic()
    erase()
    print('ef', round(time.monotonic()-start, 1), 'с')
    assert identify() == instance
    probe = tmp/'first'
    read(0, 16384, probe)
    before = probe.read_bytes()
    with (backup/start_file).open('rb') as f:
        if before == f.read(8 << 20):
            print('ef сохранила первые 8 МиБ. Образ заменит их с LBA 0.')
        else:
            assert before.count(0) == len(before) or before.count(255) == len(before)
    samples = [(16384, 0x46000-16384), (n-33, 33)]
    samples += [(1081344, 16), (m.size//512-33, 33)] if repeat else [(286720, 16), (3825664, 16)]
    for sector, length in samples:
        empty(tmp, sector, length)
    assert identify() == instance
    write_one('Armbian Ubuntu', (0, m.size//512, m.raw, m.image_hash))
    print('ef + wl', round(time.monotonic()-start, 1), 'с')
    verify_target(tmp, instance)
    print('ef + wl + сверка', round(time.monotonic()-start, 1), 'с')


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ('check','inspect','--erase-debian-install-resolute','inspect-ubuntu','--reinstall-ubuntu','verify'):
        raise SystemExit('transfer.py check | inspect | --erase-debian-install-resolute | inspect-ubuntu | --reinstall-ubuntu | verify')
    assert shutil.disk_usage('.').free > (1 << 30)
    assert sha(Path('MiniLoaderAll.bin')) == m.loader_hash
    if sys.argv[1] != 'inspect':
        m.verify_sources()
        m.verify_raw()
    if sys.argv[1] == 'check':
        return
    with tempfile.TemporaryDirectory(dir='.') as folder:
        tmp = Path(folder)
        if sys.argv[1] in ('inspect', 'inspect-ubuntu'):
            inspect(tmp)
        elif sys.argv[1] == 'verify':
            assert Path('install-started').read_text() == m.image_hash
            verify_target(tmp, json.loads(stamp.read_bytes())[0])
        else:
            install(tmp)


if __name__ == '__main__':
    main()
