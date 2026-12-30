import io
import sys
import tempfile
import threading
import unittest
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import dlna_lab as d
import live_lab as live
import lan_probe

class FakeEncoder:
    def __init__(self):
        self.stdout=io.BytesIO((b'\x47'+b'\x00'*187)*3)
        self.returncode=None
    def poll(self):return self.returncode
    def wait(self,timeout=None):
        self.returncode=0 if self.returncode is None else self.returncode
        return self.returncode
    def kill(self):self.returncode=-9

class LiveLab(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        (self.root/'02_h264_aac.ts').write_bytes(b'0123456789')
        self.which=patch('live_lab.shutil.which',return_value='ffmpeg')
        self.which.start()
        self.addCleanup(self.which.stop)
        self.source=live.LiveSource(1)
        self.server=d.make_server('127.0.0.1',0,self.root,live=self.source)
        self.url=f'http://127.0.0.1:{self.server.server_port}'
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.tmp.cleanup()
    def get(self,path=live.LIVE_PATH,**kwargs):
        return urllib.request.urlopen(urllib.request.Request(self.url+path,**kwargs),timeout=5)
    def test_command_profiles(self):
        for profile,(v,a) in live.PROFILES.items():
            cmd=live.command('ffmpeg',30,profile)
            self.assertEqual(cmd[cmd.index('-c:v')+1],v)
            self.assertEqual(cmd[cmd.index('-c:a')+1],a)
            self.assertEqual(cmd[-1],'pipe:1')
            self.assertEqual(cmd.count('-re'),2)
    def test_invalid_config(self):
        for seconds in (0,-1,901,True,1.5):
            with self.subTest(seconds=seconds),self.assertRaises(ValueError):
                live.command('ffmpeg',seconds,'h264-aac')
        with self.assertRaises(ValueError):live.command('ffmpeg',1,'remote')
    def test_catalog_opt_in(self):
        catalog=d.catalog({},self.url,live=self.source)
        root=ET.fromstring('<response>'+catalog+'</response>')
        items=ET.fromstring(root.findtext('Result')).findall(f'{{{d.DIDL}}}item')
        self.assertEqual(len(items),1)
        res=items[0].find(f'{{{d.DIDL}}}res')
        self.assertNotIn('size',res.attrib)
        self.assertEqual(res.text,self.url+live.LIVE_PATH)
        self.assertNotIn(live.LIVE_ID,d.catalog({},self.url))
    @patch('live_lab.subprocess.Popen')
    def test_head_does_not_encode(self,popen):
        with self.get(method='HEAD',headers={'getcontentFeatures.dlna.org':'1'}) as r:
            self.assertEqual(r.headers['contentFeatures.dlna.org'],live.LIVE_FEATURES)
            self.assertEqual(r.headers['Accept-Ranges'],'none')
            self.assertIsNone(r.headers.get('Content-Length'))
            self.assertEqual(r.read(),b'')
        popen.assert_not_called()
    @patch('live_lab.subprocess.Popen')
    def test_seek_rejected(self,popen):
        for hdr,code in (({'Range':'bytes=0-'},416),({'TimeSeekRange.dlna.org':'npt=1-'},406)):
            with self.assertRaises(urllib.error.HTTPError) as e:
                self.get(headers=hdr)
            self.assertEqual(e.exception.code,code)
        popen.assert_not_called()
    @patch('live_lab.subprocess.Popen',side_effect=lambda *a,**kw:FakeEncoder())
    def test_get_finite_stream(self,popen):
        with self.get() as r:
            self.assertEqual(r.status,200)
            self.assertEqual(r.headers['Content-Type'],'video/mpeg')
            self.assertEqual(r.read(),(b'\x47'+b'\x00'*187)*3)
        self.assertEqual(popen.call_count,1)
        self.assertFalse(popen.call_args.kwargs['shell'])
        # Client EOF happens after cleanup/connection close.
        self.assertIsNone(self.source.process)
    @patch('live_lab.subprocess.Popen',side_effect=lambda *a,**kw:FakeEncoder())
    def test_single_encoder(self,popen):
        process=self.source.start()
        try:
            with self.assertRaises(urllib.error.HTTPError) as e:self.get()
            self.assertEqual(e.exception.code,503)
            self.assertEqual(popen.call_count,1)
        finally:self.source.finish(process)
    @patch('live_lab.subprocess.Popen')
    def test_probe_does_not_start_stream(self,popen):
        report=lan_probe.probe('127.0.0.1',self.server.server_port)
        self.assertTrue(report['passed'],report)
        self.assertTrue(report['live_head'])
        popen.assert_not_called()
    def test_source_close(self):
        with patch('live_lab.subprocess.Popen',return_value=FakeEncoder()):
            process=self.source.start()
            self.source.close()
            self.assertEqual(process.poll(),-9)
            self.source.finish(process)
            self.assertIsNone(self.source.start())

if __name__=='__main__':unittest.main()
