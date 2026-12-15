"""Проверка уже считанной разметки NanoPi Zero2 и подготовка только файлов на Mac. Нет доступа к USB."""
from pathlib import Path
import sys, os, re, zipfile, struct, hashlib, shutil, json, binascii
os.umask(0o077)
n=488554496
def parse(data,start,idx,alt):
 off=(idx-start)*512
 assert data[off:off+8]==b'EFI PART', 'GPT header missing'
 rev,length,crc=struct.unpack_from('<III',data,off+8)
 assert 92<=length<=512
 h=bytearray(data[off:off+length]);h[16:20]=bytes(4)
 assert binascii.crc32(h)==crc,'bad header CRC'
 cur,other,first,last,diskid,tbl,num,ss,expect=struct.unpack_from('<4Q16sQIII',h,24)
 assert cur==idx and other==alt
 print('header',cur,'OK, backup',other,'array',tbl,num,ss)
 assert ss>=128 and 0<num*ss<=16384 and tbl>=start
 i=(tbl-start)*512
 a=data[i:i+num*ss]
 assert len(a)==num*ss and binascii.crc32(a)==expect,'bad entry CRC'
 return (first,last,diskid,a,ss)

def layout(d,lastdata,verbose=False):
 assert d[510:512]==b'\x55\xaa' and d[450]==238
 a=parse(d,0,1,n-1)
 b=parse(lastdata,n-33,n-1,1)
 assert a==b
 first,last,_,entries,ss=a
 parts={};end=first-1
 for offset in range(0,len(entries),ss):
  entry=entries[offset:offset+ss]
  if not any(entry[:16]):continue
  begin,stop=struct.unpack_from('<QQ',entry,32)
  name=entry[56:128].decode('utf-16le').split('\0')[0]
  assert first<=begin<=stop<=last and begin>end and name not in parts
  end=stop
  if verbose:print('p',1+offset//ss,repr(name) if re.fullmatch('[a-z0-9_-]{1,14}',name) else 'unknown',begin,stop, (stop+1-begin)*512)
  parts[name]=(begin,stop-begin+1)
 assert list(parts)==['uboot','misc','dtbo','resource','kernel','boot','recovery','rootfs','userdata']
 return parts
def sha(p):
 with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def head(path):
 return path.read_bytes()[:34*512]
if not __debug__: raise RuntimeError("Enable checks")
zipname='rk3528-usb-ubuntu-noble-core-6.1-arm64-20260914.zip'
archive=Path(zipname)
digest='dbd2db2de74718e71cc66f3333442bc78c7fd21713ad92f8d127f1c05056082a'
prefix=zipname[:-4]+'/'
backup=Path('before-noble')
dest=Path('noble.raw')
def check_backup():
 lo=backup/'lba0-to-rootfs.bin'
 hi=backup/'gpt-secondary.bin'
 if lo.stat().st_size != 0x46000*512 or hi.stat().st_size!=33*512:raise ValueError("Размер сохранённых областей GPT")
 return layout(head(lo),hi.read_bytes())
def exact(f,n):
 data=f.read(n)
 if len(data)!=n: raise ValueError("truncated")
 return data
def unsparse(f,out,expected):
 header=struct.unpack('<I4H4I',exact(f,28))
 magic,major,minor,hs,cs,bs,blocks,chunks,checksum=header
 assert (magic,major,minor,hs,cs,bs)==(0xed26ff3a,1,0,28,12,4096)
 assert blocks*bs==expected and 0<chunks<10000
 crc=0
 for _ in range(chunks):
  t,_,k,tot=struct.unpack('<2H2I',exact(f,12))
  left=k*bs
  assert out.tell()+left<=expected
  if t==0xcac4:
   assert k==0 and tot==16 and struct.unpack('<I',exact(f,4))[0]==crc
   continue
  assert k>0 and t in (0xcac1,0xcac2,0xcac3)
  assert tot==12+{0xcac1:left,0xcac2:4,0xcac3:0}[t]
  pattern=exact(f,4) if t==0xcac2 else bytes(4)
  while left:
   n=min(left,1<<20)
   data=exact(f,n) if t==0xcac1 else pattern*(n//4)
   crc=binascii.crc32(data,crc)
   out.write(data)
   left-=n
 assert out.tell()==expected and not f.read(1) and (not checksum or checksum==crc)
def verify_ext4(p):
 with p.open('rb') as f:
  f.seek(1024)
  sb=exact(f,1024)
 assert sb[56:58]==b'\x53\xef'
 total=struct.unpack_from('<I',sb,4)[0]
 bs=1024<<struct.unpack_from('<I',sb,24)[0]
 assert total*bs==p.stat().st_size
 print(p.name,'ext4',total,bs)
def params(data):
 assert b'MACHINE_MODEL: RK3528\n' in data and b'MACHINE: nanopi-z2\n' in data and b'TYPE: GPT\n' in data
 spec=data.decode('ascii').split('CMDLINE: mtdparts=rk29xxnand:')[1].strip()
 part={}
 for item in spec.split(','):
  size,lba,name,grow=re.fullmatch(r'(0x[0-9a-f]+|-)@(0x[0-9a-f]+)\(([a-z]+)(:grow)?\)',item).groups()
  assert name not in part
  assert (name=='userdata')==(size=='-')==bool(grow)
  start=int(lba,0)
  part[name]=(start,n-33-start if grow else int(size,0))
 return part
def config(cfg,parts):
 assert len(cfg)==6129 and cfg[:4]==b'CFG\0'
 rows=[]
 for pos in range(29,len(cfg),610):
  r=cfg[pos:pos+610]
  assert struct.unpack_from('<H',r,0)[0]==610
  fname=r[82:400].decode('utf-16le',errors='replace').split('\x00')[0]
  start,enabled=struct.unpack_from('<II',r,602)
  assert enabled==1
  rows.append((fname,start))
 expected=[('MiniLoaderAll.bin',0),('parameter.txt',0)]+[(s+'.img',p[0]) for s,p in parts.items() if s!='recovery']
 assert rows[:-1]==expected[:-1]
 assert rows[-1]==('userdata.img',0x49e000) and expected[-1]==('userdata.img',0x4a6000)
 assert sum(parts['rootfs'])==parts['userdata'][0]==0x4a6000
 assert parts['rootfs']==(0x46000,0x460000)
 assert 512*(parts['userdata'][0]-rows[-1][1])==16*1024*1024
 print('config.cfg userdata 0x49e000 overlaps rootfs: rejected. Using checked parameter.txt + GPT 0x4a6000 only.')
def raw_header(p):
 with p.open('rb') as f: magic=struct.unpack('<I',exact(f,4))[0]
 assert magic not in (0xed26ff3a,0x23494255)
 assert p.stat().st_size%512==0
def prepare():
 assert archive.stat().st_size==741039946 and sha(archive)==digest
 assert f'{digest}  {zipname}' in Path('sha256sum.txt').read_text().splitlines()
 assert shutil.disk_usage('.').free>(4<<30)
 parts=check_backup()
 dest.mkdir(mode=0o700)
 entries={}
 with zipfile.ZipFile(archive) as z:
  assert len(z.namelist())==len(set(z.namelist()))
  def get(n): return z.read(prefix+n)
  assert get('info.conf').decode().splitlines()==['title=Ubuntu 24.04 Core','require-board=rk3528','version=20260914','os-id=ubuntu-noble-core-arm64']
  assert get('MiniLoaderAll.bin')==Path('MiniLoaderAll.bin').read_bytes() and sha(Path('MiniLoaderAll.bin'))=='ec7b40d8fda20ebfc5fc81b5add9515793c987b45376c8deb85be0cc29e01a52'
  assert params(get('parameter.txt'))==parts
  config(get('config.cfg'),parts)
  assert all(z.getinfo(prefix+k).file_size<1000000 for k in ['info.conf','config.cfg','parameter.txt','MiniLoaderAll.bin'])
  for k in ['info.conf','config.cfg','parameter.txt','MiniLoaderAll.bin']:
   entries[k]=dict(length=len(get(k)),sha256=hashlib.sha256(get(k)).hexdigest())
  base=(backup/'lba0-to-rootfs.bin').read_bytes()
  assert not any(base[parts['recovery'][0]*512:])
  for name in ['idbloader','uboot','misc','dtbo','resource','kernel','boot','rootfs','userdata']:
   fn=name+'.img'
   p=dest/fn
   with z.open(prefix+fn) as f,p.open('xb') as out:
    if name in ('rootfs','userdata'):
     unsparse(f,out,2348810240 if name=='rootfs' else 209715200)
    else:
     assert z.getinfo(prefix+fn).file_size<=(40<<20)
     shutil.copyfileobj(f,out)
     assert out.tell()==dict(idbloader=309248,uboot=4194304,misc=49152,dtbo=880,resource=10523648,kernel=36132884,boot=8379340)[name]
     if name!='idbloader':out.truncate(parts[name][1]*512)
   start,count=(64,604) if name=='idbloader' else parts[name]
   size=p.stat().st_size
   assert 0<size<=count*512
   raw_header(p)
   if name in ('rootfs','userdata'):verify_ext4(p)
   hv=sha(p)
   if name=='idbloader':
    assert base[64*512:64*512+size]==p.read_bytes()
   if name=='resource':assert hv=='3e9da745a5ae9d5be2817b9c825834d972fdff320103c8f305059ac0d1bc7c64'
   same='N/A'
   if name=='rootfs':same=hv==(backup/'rootfs.sha256').read_text().strip().split()[0]
   if start<parts['rootfs'][0]: same=base[start*512:start*512+size]==p.read_bytes()
   print(fn,start,size,hv,'equal before',same)
   entries[fn]=dict(start=start,bytes=size,sha256=hv,source_bytes=z.getinfo(prefix+fn).file_size)
   if name not in ('userdata','misc','resource'):assert same is True
  assert all(s.startswith(prefix) for s in z.namelist())
  assert {s[len(prefix):] for s in z.namelist() if s.endswith('.img')}=={k for k in entries if k.endswith('.img')}
 assert entries['rootfs.img']['start']+entries['rootfs.img']['bytes']//512==entries['userdata.img']['start']==0x4a6000
 assert sha(Path('manifest.json'))=='f75f90cb70a167d43b85234f8b6cb929711a89bd3fc93004204774e16ff7ee72'
 assert json.loads(Path('manifest.json').read_text())==entries
 print('PREPARED',sha(Path('manifest.json')))
if __name__=='__main__':prepare()
