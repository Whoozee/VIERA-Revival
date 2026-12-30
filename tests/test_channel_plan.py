import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import channel_plan as c

def catalog(status='confirmed'):
    return {'schema':1,'channels':[{
        'id':'demo','name':'Demo','source':'https://example.invalid/live.m3u8?secret=private',
        'authorization':{'status':status,'basis':'private evidence'},
        'codecs':{'video':'h264','audio':'ac3'},
    }]}

def evidence(*names):
    return {'schema':1,'model':c.MODEL,'profiles':{
        n:{'lan_clip_video':True,'lan_clip_audio':True,'live_video':True,
           'live_audio':True,'uninterrupted':True,'live_seconds':900}
        for n in names}}

class Planner(unittest.TestCase):
    def test_no_evidence_blocks(self):
        r=c.plan(catalog())
        self.assertEqual(r['blocked'],1)
        self.assertIsNone(r['channels'][0]['recommended_profile'])
    def test_pending_blocks(self):
        r=c.plan(catalog('pending'),evidence('h264-aac'))
        self.assertEqual(r['channels'][0]['reasons'],['authorization-not-confirmed'])
        self.assertIsNone(r['channels'][0]['recommended_profile'])
    def test_match_preferred(self):
        r=c.plan(catalog(),evidence('h264-aac','h264-ac3'))
        self.assertEqual(r['channels'][0]['recommended_profile'],'h264-ac3')
        self.assertTrue(r['channels'][0]['codec_pair_matches'])
        self.assertFalse(r['channels'][0]['direct_play_verified'])
        self.assertEqual(r['ready_for_review'],1)
        self.assertFalse(r['streaming_enabled'])
    def test_fallback_verified_only(self):
        r=c.plan(catalog(),evidence('mpeg2-mp2'))
        self.assertEqual(r['channels'][0]['recommended_profile'],'mpeg2-mp2')
        self.assertFalse(r['channels'][0]['codec_pair_matches'])
    def test_short_live_not_enough(self):
        e=evidence('h264-ac3')
        e['profiles']['h264-ac3']['live_seconds']=899
        self.assertEqual(c.plan(catalog(),e)['blocked'],1)
    def test_failed_audio_or_interrupt_blocks(self):
        for flag in ('lan_clip_video','lan_clip_audio','live_video','live_audio','uninterrupted'):
            with self.subTest(flag=flag):
                e=evidence('h264-ac3')
                e['profiles']['h264-ac3'][flag]=False
                self.assertEqual(c.plan(catalog(),e)['blocked'],1)
    def test_wrong_model_rejected(self):
        e=evidence('h264-ac3')
        e['model']='TX-P50ST30B'
        with self.assertRaisesRegex(ValueError,'model mismatch'):c.plan(catalog(),e)
    def test_boolean_and_duration_types(self):
        for key,value in (('live_audio',1),('live_seconds',True),('live_seconds',901)):
            e=evidence('h264-ac3')
            e['profiles']['h264-ac3'][key]=value
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                c.plan(catalog(),e)
    def test_invalid_urls(self):
        for source in ('file:///etc/passwd','rtsp://example.invalid','https://user:pass@example.invalid',
                       'https://example.invalid/#token','https://example.invalid:99999',
                       'https://example.invalid/\nfoo','https://','https://example.invalid\\foo'):
            data=catalog();data['channels'][0]['source']=source
            with self.subTest(source=source),self.assertRaisesRegex(ValueError,'invalid HTTP'):
                c.plan(data)
    def test_duplicate_and_invalid_ids(self):
        data=catalog();data['channels'].append(copy.deepcopy(data['channels'][0]))
        with self.assertRaisesRegex(ValueError,'duplicate'):c.plan(data)
        data=catalog();data['channels'][0]['id']='../../x'
        with self.assertRaisesRegex(ValueError,'invalid ID'):c.plan(data)
    def test_confirmed_requires_basis(self):
        data=catalog();data['channels'][0]['authorization']['basis']=' '
        with self.assertRaisesRegex(ValueError,'basis required'):c.plan(data)
    def test_report_redacts_and_never_opens_network(self):
        with patch('socket.create_connection',side_effect=AssertionError('network forbidden')):
            r=json.dumps(c.plan(catalog(),evidence('h264-ac3')))
        self.assertNotIn('private',r)
        self.assertNotIn('example.invalid',r)
        self.assertNotIn('https://',r)
    def test_empty_and_unknown_schema(self):
        self.assertEqual(c.plan({'schema':1,'channels':[]})['ready_for_review'],0)
        with self.assertRaises(ValueError):c.plan({'schema':True,'channels':[]})
    def test_cli_examples_blocked(self):
        root=Path(__file__).resolve().parents[1]
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code=c.main(['--catalog',str(root/'examples/channels.example.json'),
                         '--evidence',str(root/'examples/tv-evidence.example.json')])
        self.assertEqual(code,2)
        self.assertEqual(json.loads(out.getvalue())['blocked'],1)
    def test_json_size_bound(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'large.json';p.write_bytes(b' '* (c.MAX_JSON+1))
            with self.assertRaisesRegex(ValueError,'exceeds'):c.read_json(p)

if __name__=='__main__':unittest.main()
