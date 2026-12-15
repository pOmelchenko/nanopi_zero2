"""Проверка и запись USB-комплекта Debian 13 на тестовую NanoPi Zero2 с eMMC 250 ГБ."""
import hashlib
import json
from pathlib import Path
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import prepare as m
from prepare import sha, n, dest
if not __debug__: raise RuntimeError("Нельзя отключать проверки Python")
tool = './src/rkdeveloptool'
backup = Path('before-trixie')
stamp = Path('inspection.json')
manifest = Path('manifest.json')
manifest_sha = 'fccaf1afe9fc68faf26b7aec6d558974087f62e8623f1e5260e5af4645d0ae7c'
ubuntu_sha = '749baa054ae8e12c11da0e101f6c3ed2e0597dc116a771d9a9c1b6cec39098e1'
ubuntu_layout = dict(m.expected_layout, rootfs=(0x46000,0x460000), userdata=(0x4a6000,n-33-0x4a6000))

def query(*args):
    assert args[0] in ('ld','rid','rci','rfi','rl')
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

def validate_inputs():
    assert sha(manifest)==manifest_sha and sha(m.archive)==m.digest
    assert shutil.disk_usage('.').free>(1<<30)
    info=json.loads(manifest.read_bytes())
    for name in ['config.cfg','info.conf','parameter.txt','MiniLoaderAll.bin']:
        assert sha(dest/name)==info[name]['sha256']
    parts=m.params((dest/'parameter.txt').read_bytes())
    assert list(parts.items())==list(m.expected_layout.items())
    m.config((dest/'config.cfg').read_bytes(),parts)
    lo=dest/'gpt-primary.bin'
    hi=dest/'gpt-backup.bin'
    assert lo.stat().st_size==34*512 and hi.stat().st_size==33*512
    assert m.layout(lo.read_bytes(),hi.read_bytes())==parts
    jobs={'gpt-backup':(n-33,33,hi,sha(hi)), 'gpt-primary':(0,34,lo,sha(lo))}
    end=34
    for name in m.reference:
        fn=name+'.img'
        p=dest/fn
        entry=info[fn]
        start,count=(64,604) if name=='idbloader' else parts[name]
        assert entry['start']==start and start>=end
        size=entry['bytes']
        assert 0<size<=count*512 and start+count<=n-33
        assert name=='userdata' or size==count*512
        assert p.is_file() and not p.is_symlink() and p.stat().st_size==size
        assert sha(p)==entry['sha256']
        if name in ('rootfs','userdata'):m.verify_ext4(p)
        end=start+size//512
        jobs[name]=(start,size//512,p,entry['sha256'])
    for _,_,p,_ in jobs.values():m.raw_header(p)
    assert sum(jobs['rootfs'][:2])==jobs['userdata'][0]==0x3a6000
    return jobs

def read_old(tmp):
    lo=tmp/'lba0-to-rootfs.bin'
    hi=tmp/'gpt-secondary.bin'
    read(0,0x46000,lo)
    read(n-33,33,hi)
    assert m.layout(m.head(lo),hi.read_bytes())==ubuntu_layout
    with lo.open('rb') as f:
        f.seek(64*512)
        assert f.read(309248)==(dest/'idbloader.img').read_bytes()
    return [sha(lo),sha(hi)]

def inspect():
    assert not stamp.exists() and not Path('install-started').exists()
    instance=identify()
    backup.mkdir(mode=0o700)
    original=read_old(backup)
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        assert original==read_old(Path(tmp))
        assert stream_digest(Path(tmp),*ubuntu_layout['rootfs'])==ubuntu_sha
    assert identify()==instance
    stamp.write_text(json.dumps([instance,sha(Path(tool)),original]))
    print('Ubuntu и загрузочные данные проверены')

def guard(tmp):
    instance,tool_sha,old=json.loads(stamp.read_bytes())
    assert sha(Path(tool))==tool_sha and identify()==instance
    assert [sha(backup/f) for f in ('lba0-to-rootfs.bin','gpt-secondary.bin')]==old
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

def check_gpt(tmp,jobs):
    lo=tmp/'lo'
    hi=tmp/'hi'
    read(0,34,lo)
    read(n-33,33,hi)
    assert sha(lo)==jobs['gpt-primary'][3] and sha(hi)==jobs['gpt-backup'][3]
    assert m.layout(lo.read_bytes(),hi.read_bytes())==m.expected_layout
    lo.unlink()
    hi.unlink()

def install(tmp,jobs):
    instance=guard(tmp)
    with Path('install-started').open('x') as stampfile:
        stampfile.write(manifest_sha)
    t0=time.monotonic()
    erase()
    print('Очистка завершена за',round(time.monotonic()-t0,2),'с')
    finish_debian(tmp,jobs,instance,t0)

def finish_debian(tmp,jobs,instance,t0):
    assert identify()==instance
    path=tmp/'after-ef'
    read(0,0x46000,path)
    data=path.read_bytes()
    path.unlink()
    orig=(backup/'lba0-to-rootfs.bin').read_bytes()
    loader=(dest/'idbloader.img').read_bytes()
    keep=8<<20
    if data[:keep]==orig[:keep]:
        assert data[64*512:64*512+len(loader)]==loader
        assert data[1088*512:1088*512+len(loader)]==loader
        print('После ef сохранились первые 8 МиБ. Обе копии загрузчика совпали с Debian.')
    else:
        assert data[:keep] in (bytes(keep), b'\xff'*keep)
    assert data[keep:].count(0)==len(data)-keep or data[keep:].count(255)==len(data)-keep
    for start,count in [(0x46000,16),(0x3a6000,16),(0x4a6000,16),(n-33,33)]:
        read(start,count,path)
        sample=path.read_bytes()
        assert sample in (bytes(len(sample)),b'\xff'*len(sample)),start
        path.unlink()
    print('Проверены загрузочная область, начала файловых систем и конец eMMC')
    for name,job in jobs.items():
        assert identify()==instance
        if name not in ('gpt-primary','gpt-backup'):check_gpt(tmp,jobs)
        t1=time.monotonic()
        write_one(name,job)
        t2=time.monotonic()
        start,count,p,digest=job
        with p.open('rb') as f:
            assert stream_digest(tmp,start,count,f)==digest
        print('MATCH',name,start,count*512,round(t2-t1,2),round(time.monotonic()-t2,2))
    check_gpt(tmp,jobs)
    with jobs['idbloader'][2].open('rb') as f:
        assert stream_digest(tmp,64,604,f)==jobs['idbloader'][3]
    assert identify()==instance
    path=tmp/'checked'
    read(0,0x46000,path)
    expected=bytearray(data)
    for start,num,source,digest in jobs.values():
        if start<0x46000:
            expected[start*512:(start+num)*512]=source.read_bytes()
    assert path.read_bytes()==expected
    print('Область до rootfs совпала')
    print('VERIFIED 9 + GPT',round(time.monotonic()-t0,2))
    Path('verified').write_text(manifest_sha+'\n')

if __name__=='__main__':
    jobs=validate_inputs()
    if sys.argv[1:]==['inspect']:inspect()
    elif sys.argv[1:]==['check']:print('Файлы проверены')
    elif sys.argv[1:]==['--erase-emmc-install-debian']:
        with tempfile.TemporaryDirectory(dir='.') as tmp:install(Path(tmp),jobs)
    else:raise SystemExit('Режим не выбран')
