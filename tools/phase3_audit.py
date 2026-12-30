"""Read-only evidence scanner; run beside ufs_audit.py and 1323/1224 images."""
import csv, hashlib, json, re, struct
from pathlib import Path
BASE=Path(__file__).resolve().parent
# Load only class definitions, not the original script's top-level scan.
exec((BASE/'ufs_audit.py').read_text().split('patterns=')[0])
TARGETS={'initcfg','tvsh','surfer','ajaxceplay','hls_player','dlnad','play-market.lsp','pe50st30e.dat','pe50st30b.dat'}
PAT=re.compile(rb'mn10300|outer_model_id|inner_model_id|ext_model_id|read option|make_model_config|set_model_config|/tmp/MODEL_CONFIG|/work/fake_eeprom|/dev/dtv/ttuner0|pe50st30[eb]\.dat|PE50ST30[EB]/Ver1\.31|with-dvb-t2|hls_player|\.m3u8|only support AAC-LC|H264|HEVC|H\.265',re.I)
rows=[]; inventory=[]
for v in ['1323','1224']:
 fs={p:UFS(BASE/v/(p+'.bin')) for p in ['fma4','fma5','fma6']}
 def scan(path,data):
  for m in PAT.finditer(data):
   rows.append([v,path,hex(m.start()),m.group().decode('ascii','replace')])
 scan('fma3.bin',(BASE/v/'fma3.bin').read_bytes())
 for rec in json.loads((BASE/v/'files.json').read_text()):
  if 'sha256' not in rec or rec['path'].rsplit('/',1)[-1] not in TARGETS:continue
  data=fs[rec['part']].read(rec['inode']); assert hashlib.sha256(data).hexdigest()==rec['sha256']
  inventory.append([v,rec['path'],len(data),rec['sha256'],str(data[:4]==b'\x7fELF'),hex(struct.unpack_from('>H',data,18)[0]) if data[:4]==b'\x7fELF' else ''])
  scan(rec['path'],data)
for name,head,data in [('phase3_evidence.csv',['version','path','file_offset','term'],rows),('phase3_inventory.csv',['version','path','bytes','sha256','elf','machine'],inventory)]:
 with (BASE/name).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(head);w.writerows(data)
print(f'{len(inventory)} verified files, {len(rows)} string matches')
