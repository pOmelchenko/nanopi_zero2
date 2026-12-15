"""Подготовить USB-комплект Debian 13 для NanoPi Zero2. Только файлы, без доступа к устройству."""
from pathlib import Path
import sys, os, re, zipfile, struct, hashlib, shutil, json, binascii, uuid
if not __debug__: raise RuntimeError("Нельзя отключать проверки Python")
os.umask(0o077)
zipname='rk3528-usb-debian-trixie-core-6.1-arm64-20260914.zip'
archive=Path(zipname)
digest='3c261b1f3bee369f2bf299fb09b783153ee2000382a382002810f613071e9a9d'
prefix=zipname[:-4]+'/'
dest=Path('debian.raw')
n=488554496
reference={
 "idbloader": [
  309248,
  "1b85c9fc51728c3673aa2473f79b0db9d43ea157940f8636a5c4dbd0ebaf3553"
 ],
 "uboot": [
  4194304,
  "5e3c62cfca964715e9d21bfe2b36bbc63ee4a650bdac7e1615faa237d97aa0f6"
 ],
 "misc": [
  49152,
  "2aae7dc846aaf25f1cadf55f1666862046c6db9d65d84bdc07fa039dac405606"
 ],
 "dtbo": [
  880,
  "5f89c8259fd24b9e9e7885d29bbe95fe7c464bd6fe67d0d2780984344d960343"
 ],
 "resource": [
  10523648,
  "c24f49d0a75c4b936e58a960443f63499b3df290d32415200d269e23b9b0762e"
 ],
 "kernel": [
  36132884,
  "be7bc0b28ceef4f884061931b20be2a7b8f76018b966abcecb383b0b6bef6e27"
 ],
 "boot": [
  8379340,
  "0364dc5b66a036eb9284320e9c39e8327a47fed4489efaafc2aa4535ca5ccc55"
 ],
 "rootfs": [
  1811939328,
  "19f00dd8d665e4e13b7e8548c3b66699b6871c88d9e561b1056a456f5a8d22bc"
 ],
 "userdata": [
  209715200,
  "2c25bd0f37c202e36c9b05abfa722b775f5365a53d9a716cfa19c212ae105991"
 ]
}
expected_layout={
 'uboot':(0x4000,0x2000), 'misc':(0x6000,0x2000), 'dtbo':(0x8000,0x2000),
 'resource':(0xa000,0x8000), 'kernel':(0x12000,0x14000), 'boot':(0x26000,0x10000),
 'recovery':(0x36000,0x10000), 'rootfs':(0x46000,0x360000), 'userdata':(0x3a6000,n-33-0x3a6000)
}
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
 assert rows[-1]==('userdata.img',0x49e000) and expected[-1]==('userdata.img',0x3a6000)
 assert sum(parts['rootfs'])==parts['userdata'][0]==0x3a6000
 assert parts['rootfs']==(0x46000,0x360000)
 assert 512*(rows[-1][1]-parts['userdata'][0])==496*1024*1024
 print('Адрес userdata по parameter.txt — 0x3a6000. Поле config.cfg 0x49e000 пропущено.')
def raw_header(p):
 with p.open('rb') as f: magic=struct.unpack('<I',exact(f,4))[0]
 assert magic not in (0xed26ff3a,0x23494255)
 assert p.stat().st_size%512==0


def new_gpt(parts):
 # Имена и границы из parameter.txt. Как в rkdeveloptool, у разделов свои GUID типа и экземпляра.
 assert list(parts.items())==list(expected_layout.items())
 mbr=bytearray(512)
 struct.pack_into('<B3sB3sII',mbr,446,0,b'\x00\x02\x00',238,b'\xff'*3,1,n-1)
 mbr[510:]=b'\x55\xaa'
 entries=bytearray(128*128)
 disk=uuid.uuid4().bytes_le
 previous=63+604
 for i,(name,(start,count)) in enumerate(parts.items()):
  assert start>previous and count>0
  previous=start+count-1
  struct.pack_into('<16s16sQQQ72s',entries,128*i,uuid.uuid4().bytes_le,uuid.uuid4().bytes_le,
                   start,previous,0,name.encode('utf-16le'))
 assert previous==n-34
 def header(at,alt,array):
  data=bytearray(512)
  struct.pack_into('<8s4I4Q16sQ3I',data,0,b'EFI PART',65536,92,0,0,at,alt,34,n-34,disk,array,128,128,binascii.crc32(entries))
  struct.pack_into('<I',data,16,binascii.crc32(data[:92]))
  return data
 primary=mbr+header(1,n-1,2)+entries
 secondary=entries+header(n-1,1,n-33)
 assert layout(primary,secondary)==parts
 return primary,secondary

def prepare():
 assert archive.stat().st_size==637267267 and sha(archive)==digest
 assert f'{digest}  {zipname}' in Path('sha256sum.txt').read_text().splitlines()
 assert shutil.disk_usage('.').free>(4<<30)
 dest.mkdir(mode=0o700)
 entries={}
 with zipfile.ZipFile(archive) as z:
  assert len(z.namelist())==len(set(z.namelist()))
  def get(n): return z.read(prefix+n)
  assert get('info.conf').decode().splitlines()==['title=Debian 13 Core','require-board=rk3528','version=20260914','os-id=debian-trixie-core-arm64']
  for k in ['info.conf','config.cfg','parameter.txt','MiniLoaderAll.bin']:
   assert z.getinfo(prefix+k).file_size<1000000
   data=get(k)
   entries[k]=dict(length=len(data),sha256=hashlib.sha256(data).hexdigest())
   (dest/k).write_bytes(data)
  assert entries['MiniLoaderAll.bin']['sha256']=='ec7b40d8fda20ebfc5fc81b5add9515793c987b45376c8deb85be0cc29e01a52'
  parts=params(get('parameter.txt'))
  assert list(parts.items())==list(expected_layout.items())
  config(get('config.cfg'),parts)
  assert all(s.startswith(prefix) for s in z.namelist())
  assert {s[len(prefix):] for s in z.namelist() if s.endswith('.img')}=={k+'.img' for k in reference}
  for name,(expected_size,expected_sha) in reference.items():
   fn=name+'.img'
   p=dest/fn
   with z.open(prefix+fn) as f,p.open('xb') as out:
    if name in ('rootfs','userdata'):unsparse(f,out,expected_size)
    else:
     assert z.getinfo(prefix+fn).file_size==expected_size
     shutil.copyfileobj(f,out)
   assert p.stat().st_size==expected_size and sha(p)==expected_sha, name
   start,count=(64,604) if name=='idbloader' else parts[name]
   if name not in ('userdata','idbloader'):
    assert expected_size<=count*512
    with p.open('ab') as out:out.truncate(count*512)
   raw_header(p)
   if name in ('rootfs','userdata'):verify_ext4(p)
   size=p.stat().st_size
   assert 0<size<=count*512
   hv=sha(p)
   print(fn,start,size,hv)
   entries[fn]=dict(start=start,bytes=size,sha256=hv,source_bytes=z.getinfo(prefix+fn).file_size)
  assert entries['resource.img']['sha256']=='3e9da745a5ae9d5be2817b9c825834d972fdff320103c8f305059ac0d1bc7c64'
  assert sum(parts['rootfs'])==entries['userdata.img']['start']==0x3a6000
  lo,hi=new_gpt(parts)
  (dest/'gpt-primary.bin').write_bytes(lo)
  (dest/'gpt-backup.bin').write_bytes(hi)
 with Path('manifest.json').open('x') as out:out.write(json.dumps(entries,indent=2)+'\n')
 print('PREPARED',sha(Path('manifest.json')))
if __name__=='__main__':prepare()
