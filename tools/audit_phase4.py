"""Read-only inspection of files extracted locally in phase 3. No TV access."""
import argparse, csv, hashlib, re
from pathlib import Path

TERMS = [b'#EXTM3U', b'#EXTINF:', b'#EXT-X-TARGETDURATION:', b'#EXT-X-MEDIA-SEQUENCE:', b'#EXT-X-KEY:', b'#EXT-X-DISCONTINUITY', b'#EXT-X-PROGRAM-DATE-TIME:', b'#EXT-X-ENDLIST', b'#EXT-X-VERSION:', b'#EXT-X-STREAM-INF:', b'#EXT-X-MAP:', b'#EXT-X-PART:', b'hls_player_parse_playlist', b'hls_player_connect', b'H264', b'MPEG2', b'HEVC', b'H.265', b'HEAAC', b'only support AAC-LC', b'/tmp/MODEL_CONFIG', b'/work/fake_eeprom', b'with-dvb-t2', b'is-uk-model', b'/dev/dtv/ttuner0']
FILES = ('ajaxceplay', 'hls_player', 'surfer', 'initcfg', 'tvsh', 'play-market.lsp', 'timer-fun.lsp')

def audit(root, out):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for version in ('1323', '1224'):
        for name in FILES:
            path = root / version / name
            if not path.is_file():
                continue
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            for term in TERMS:
                offsets = [m.start() for m in re.finditer(re.escape(term), data)]
                rows.append([version, name, digest, term.decode(), len(offsets), ';'.join(hex(x) for x in offsets)])
    with (out / 'phase4_literals.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f); writer.writerow(['version','file','sha256','literal','count','file_offsets']); writer.writerows(rows)
    return rows

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('extracted', type=Path); p.add_argument('out', type=Path); a = p.parse_args(); rows = audit(a.extracted, a.out); print(f'{len(rows)} checks; {sum(r[4]>0 for r in rows)} positive file/term pairs')
