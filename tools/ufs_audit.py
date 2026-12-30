import mmap,struct,hashlib,stat,re,json
from pathlib import Path
BASE=Path(__file__).parent
class UFS:
 def __init__(self,p):
  self.f=open(p,'rb');self.b=mmap.mmap(self.f.fileno(),0,access=mmap.ACCESS_READ)
  assert self.b[0x255c:0x2560]==bytes.fromhex('19540119')
  s=struct.unpack_from('>52I',self.b,8192);self.ib=s[4];self.bs=s[12];self.fs=s[13];self.ipg=s[46];self.fpg=s[47];self.ncg=s[11]
 def inode(self,n):
  cg,k=divmod(n,self.ipg); assert cg<self.ncg
  o=(cg*self.fpg+self.ib)*self.fs+k*256
  d=self.b[o:o+256];return struct.unpack_from('>H',d)[0],struct.unpack_from('>Q',d,16)[0],struct.unpack_from('>15Q',d,112)
 def read(self,n):
  mode,size,ptr=self.inode(n); rem=size;out=bytearray()
  def blk(p,depth):
   nonlocal rem
   if not rem:return
   if depth==0:
    k=min(rem,self.bs);off=p*self.fs
    if p: assert off+k<=len(self.b);out.extend(self.b[off:off+k])
    else:out.extend(b'\0'*k)
    rem-=k
   else:
    if not p:
     k=min(rem,self.bs*(self.bs//8)**depth);out.extend(b'\0'*k);rem-=k;return
    off=p*self.fs
    for v in struct.unpack_from('>'+str(self.bs//8)+'Q',self.b,off):
     if not rem:break
     blk(v,depth-1)
  for p in ptr[:12]:blk(p,0)
  for depth,p in enumerate(ptr[12:],1):blk(p,depth)
  assert not rem;return out
 def walk(self,n=2,prefix='',seen=None):
  seen=set() if seen is None else seen
  if n in seen:return
  seen.add(n);d=self.read(n);o=0
  while o+8<=len(d):
   ino,rec,typ,nlen=struct.unpack_from('>IHBB',d,o)
   if rec<8 or o+rec>len(d):raise ValueError((prefix,n,o,rec))
   name=bytes(d[o+8:o+8+nlen]).decode('utf8','replace');o+=rec
   if not ino or name in ('.','..'):continue
   path=prefix+'/'+name;mode,size,_=self.inode(ino)
   yield path,ino,mode,size
   if stat.S_ISDIR(mode):yield from self.walk(ino,path,seen)
patterns=[b'with-dvb-t2',b'is-uk-model',b'IC6750',b'ic6750',b'HEVC',b'H.265',b'H265',b'DVB-T2',b'dvb-t2',b'dvbt2',b'DVBT2',b'IPTV',b'YouTube']
for version in ['1323','1224']:
 records=[]; hits=[]
 for part,mount in [('fma4',''),('fma5','/usr'),('fma6','/lsidata')]:
  u=UFS(BASE/version/(part+'.bin')); count=0
  for path,ino,mode,size in u.walk(prefix=mount):
   row={'path':path,'inode':ino,'part':part,'size':size,'mode':oct(mode)}
   if stat.S_ISREG(mode):
    data=u.read(ino);row['sha256']=hashlib.sha256(data).hexdigest();count+=1
    if data.startswith(b'\x7fELF'):row['elf']={'class':data[4],'endian':data[5],'machine':int.from_bytes(data[18:20],'big' if data[5]==2 else 'little')}
    for pat in patterns:
     occ=[m.start() for m in re.finditer(re.escape(pat),data)]
     if occ:
      hits.append({'path':path,'part':part,'term':pat.decode(),'count':len(occ),'offsets':occ[:100]})
   records.append(row)
  print(version,part,count,flush=True)
 (BASE/version/'files.json').write_text(json.dumps(records,indent=2));(BASE/version/'hits.json').write_text(json.dumps(hits,indent=2))
