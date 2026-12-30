import sys, tempfile, threading, unittest, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import dlna_lab as d
import lan_probe as probe

class Lab(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        (self.root/'01_h264_aac.mp4').write_bytes(b'0123456789')
        (self.root/'private.txt').write_text('not published')
        self.s=d.make_server('127.0.0.1',0,self.root);self.base=f'http://127.0.0.1:{self.s.server_port}'
        self.t=threading.Thread(target=self.s.serve_forever,daemon=True);self.t.start()
    def tearDown(self):self.s.shutdown();self.s.server_close();self.t.join();self.tmp.cleanup()
    def get(self,p,**kw):return urllib.request.urlopen(urllib.request.Request(self.base+p,**kw),timeout=3)
    def test_device(self):
        with self.get('/device.xml') as r:self.assertIn(b'VIERA Revival Lab',r.read())
    def test_browse(self):
        b=f'<s:Envelope xmlns:s="{d.SOAP}"><s:Body><u:Browse xmlns:u="{d.CD}"><ObjectID>0</ObjectID><BrowseFlag>BrowseDirectChildren</BrowseFlag></u:Browse></s:Body></s:Envelope>'.encode()
        with self.get('/ContentDirectory/control',data=b) as r:
            tree=ET.fromstring(r.read());result=tree.find('.//Result');self.assertIn('01_h264_aac.mp4',result.text);self.assertNotIn('private.txt',result.text);self.assertIsNotNone(ET.fromstring(result.text))
    def test_range(self):
        with self.get('/media/01_h264_aac.mp4',headers={'Range':'bytes=2-5'}) as r:self.assertEqual((r.status,r.read()),(206,b'2345'))
    def test_head(self):
        with self.get('/media/01_h264_aac.mp4',method='HEAD') as r:self.assertEqual((r.headers['Content-Length'],r.read()),('10',b''))
    def test_private(self):
        with self.assertRaises(urllib.error.HTTPError) as e:self.get('/media/private.txt')
        self.assertEqual(e.exception.code,404)
    def test_ssdp(self):
        replies=d.ssdp_reply('M-SEARCH * HTTP/1.1\r\nMAN: "ssdp:discover"\r\nST: ssdp:all\r\n\r\n',self.base+'/device.xml',self.s.udn);self.assertEqual(len(replies),5)
    def test_scpd(self):
        with self.get('/ContentDirectory.xml') as r:self.assertIn(b'Browse',r.read())
    def test_probe(self):
        result=probe.probe('127.0.0.1',self.s.server_port)
        self.assertTrue(result['passed'],result)
        self.assertEqual(len(result['clips']),1)
    def test_dlna_headers(self):
        with self.get('/media/01_h264_aac.mp4',headers={'Range':'bytes=0-0','getcontentFeatures.dlna.org':'1','transferMode.dlna.org':'Streaming'}) as r:
            self.assertEqual(r.headers['contentFeatures.dlna.org'],d.FEATURES)
            self.assertEqual(r.headers['transferMode.dlna.org'],'Streaming')
            self.assertEqual(r.read(),b'0')
    def test_time_seek_rejected(self):
        with self.assertRaises(urllib.error.HTTPError) as e:
            self.get('/media/01_h264_aac.mp4',headers={'TimeSeekRange.dlna.org':'npt=1-'})
        self.assertEqual(e.exception.code,406)
    def test_invalid_ranges(self):
        for value in ('bytes=100-','bytes=2-1','bytes=-0','bytes=0-1,4-5'):
            with self.subTest(value=value), self.assertRaises(urllib.error.HTTPError) as e:
                self.get('/media/01_h264_aac.mp4',headers={'Range':value})
            self.assertEqual(e.exception.code,416)
    def test_suffix_range(self):
        with self.get('/media/01_h264_aac.mp4',headers={'Range':'bytes=-3'}) as r:
            self.assertEqual((r.status,r.read()),(206,b'789'))
    def test_public_ip_rejected(self):
        with self.assertRaises(ValueError):d.make_server('8.8.8.8',0,self.root)
        with self.assertRaises(ValueError):probe.probe('8.8.8.8')
    def test_ssdp_target_filter(self):
        msg='M-SEARCH * HTTP/1.1\r\nMAN: "ssdp:discover"\r\nST: upnp:rootdevice\r\n\r\n'
        self.assertEqual(len(d.ssdp_reply(msg,self.base+'/device.xml',self.s.udn)),1)
        self.assertEqual(d.ssdp_reply(msg.replace('upnp:rootdevice','other'),self.base,self.s.udn),[])
if __name__=='__main__':unittest.main()
