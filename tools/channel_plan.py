"""Offline catalog and compatibility planner; never connects to channel URLs."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

MODEL = 'TX-P50ST30E'
PROFILE_CODECS = {
    'h264-aac': ('h264', 'aac'),
    'h264-ac3': ('h264', 'ac3'),
    'mpeg2-mp2': ('mpeg2video', 'mp2'),
}
MAX_JSON = 1024 * 1024
MAX_CHANNELS = 500

def check(condition, message):
    if not condition:
        raise ValueError(message)

def read_json(path):
    try:
        with Path(path).open('rb') as stream:
            data = stream.read(MAX_JSON + 1)
        check(len(data) <= MAX_JSON, 'configuration exceeds 1 MiB')
        return json.loads(data.decode('utf-8-sig'))
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise ValueError('unable to read UTF-8 JSON configuration') from None

def plain_text(value, limit=120):
    return (isinstance(value, str) and 0 < len(value) <= limit
            and bool(value.strip()) and '://' not in value
            and all(c.isprintable() for c in value))

def valid_source(value):
    # Syntax check only. No DNS, connection, redirects or FFmpeg.
    if not isinstance(value, str) or not 1 <= len(value) <= 4096:
        return False
    if any(c.isspace() or not c.isprintable() or c == '\\' for c in value):
        return False
    try:
        url = urlsplit(value)
        port = url.port
        return (url.scheme in ('http', 'https') and bool(url.hostname)
                and url.username is None and url.password is None
                and not url.fragment and (port is None or 1 <= port <= 65535))
    except ValueError:
        return False

def catalog_rows(data):
    check(isinstance(data, dict) and type(data.get('schema')) is int
          and data['schema'] == 1, 'invalid catalog schema')
    rows = data.get('channels')
    check(isinstance(rows, list) and len(rows) <= MAX_CHANNELS, 'invalid channel list')
    seen = set()
    for i, row in enumerate(rows, 1):
        p = f'channel row {i}: '
        check(isinstance(row, dict), p+'expected object')
        ident = row.get('id')
        check(isinstance(ident, str) and re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,47}', ident),
              p+'invalid ID')
        check(ident not in seen, p+'duplicate ID')
        seen.add(ident)
        check(plain_text(row.get('name')), p+'invalid name')
        check(valid_source(row.get('source')), p+'invalid HTTP(S) source')
        auth = row.get('authorization')
        check(isinstance(auth, dict), p+'authorization object required')
        check(auth.get('status') in ('pending', 'confirmed'), p+'invalid authorization status')
        if auth['status'] == 'confirmed':
            basis = auth.get('basis')
            check(isinstance(basis, str) and 0 < len(basis) <= 2000 and bool(basis.strip()),
                  p+'authorization basis required')
        codecs = row.get('codecs')
        if codecs is not None:
            check(isinstance(codecs, dict), p+'invalid codec metadata')
            for key in ('video', 'audio'):
                value = codecs.get(key)
                check(isinstance(value, str) and re.fullmatch(r'[a-z0-9_]{1,32}', value),
                      p+'invalid codec metadata')
    return rows

def verified_profiles(data):
    """Manual observations only; never infer playback from a host-only test."""
    if data is None:
        return []
    check(isinstance(data, dict) and type(data.get('schema')) is int
          and data['schema'] == 1, 'invalid evidence schema')
    check(data.get('model') == MODEL, 'evidence model mismatch')
    rows = data.get('profiles')
    check(isinstance(rows, dict), 'invalid evidence profiles')
    check(all(name in PROFILE_CODECS for name in rows), 'unknown evidence profile')
    accepted = []
    flags = ('lan_clip_video', 'lan_clip_audio', 'live_video', 'live_audio', 'uninterrupted')
    for name in PROFILE_CODECS:
        if name not in rows:
            continue
        row = rows[name]
        check(isinstance(row, dict), 'invalid evidence row')
        check(all(type(row.get(key)) is bool for key in flags), 'evidence flags must be booleans')
        seconds = row.get('live_seconds')
        check(type(seconds) is int and 0 <= seconds <= 900, 'invalid observed duration')
        if all(row[key] for key in flags) and seconds == 900:
            accepted.append(name)
    return accepted

def plan(catalog, evidence=None):
    rows = catalog_rows(catalog)
    accepted = verified_profiles(evidence)
    output = []
    for row in rows:
        authorized = row['authorization']['status'] == 'confirmed'
        codecs = row.get('codecs') or {}
        pair = (codecs.get('video'), codecs.get('audio'))
        match = next((name for name in accepted if PROFILE_CODECS[name] == pair), None)
        chosen = (match or (accepted[0] if accepted else None)) if authorized else None
        reasons = []
        if not authorized:
            reasons.append('authorization-not-confirmed')
        if not accepted:
            reasons.append('physical-playback-evidence-missing')
        output.append({
            'id': row['id'],
            'name': row['name'],
            'status': 'blocked' if reasons else 'review-ready',
            'reasons': reasons,
            'recommended_profile': chosen,
            'codec_pair_matches': bool(chosen and match == chosen),
            # Matching codec names never prove container, level, bitrate or playback.
            'direct_play_verified': False,
        })
    return {
        'mode': 'offline-planning-only',
        'model': MODEL,
        'evidence_origin': 'operator-reported',
        'verified_profiles': accepted,
        'channels': output,
        'ready_for_review': sum(row['status'] == 'review-ready' for row in output),
        'blocked': sum(row['status'] == 'blocked' for row in output),
        'streaming_enabled': False,
    }

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog', required=True, type=Path)
    parser.add_argument('--evidence', type=Path)
    args = parser.parse_args(argv)
    try:
        report = plan(read_json(args.catalog), read_json(args.evidence) if args.evidence else None)
    except ValueError as exc:
        # Fixed messages or row numbers only, never raw source URLs or authorization notes.
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0 if report['channels'] and not report['blocked'] else 2

if __name__ == '__main__':
    raise SystemExit(main())
