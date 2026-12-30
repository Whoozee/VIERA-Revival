import tempfile
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from panel_core import Controller,cpu_percent

class PanelCore(unittest.TestCase):
    def setUp(self):
        self.core=Controller()
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.addCleanup(self.core.stop_server)
    def test_cpu_delta(self):
        self.assertEqual(cpu_percent((10,20),(35,70)),50.0)
        self.assertIsNone(cpu_percent(None,(1,2)))
        self.assertIsNone(cpu_percent((10,20),(10,20)))
        self.assertIsNone(cpu_percent((10,20),(30,25)))
    def test_generate_nonempty_refused(self):
        (self.root/'keep.txt').write_text('keep')
        with patch('panel_core.make_media.generate') as generate:
            with self.assertRaises(ValueError):self.core.generate(self.root)
        generate.assert_not_called()
    def test_server_lifecycle_and_probe(self):
        (self.root/'01_h264_aac.mp4').write_bytes(b'123456789')
        report=self.core.start_server('127.0.0.1',0,self.root,ssdp=True)
        self.assertTrue(report['http_started'])
        self.assertFalse(report['ssdp_requested'])
        self.assertTrue(self.core.probe()['passed'])
        with self.assertRaises(ValueError):self.core.start_server('127.0.0.1',0,self.root)
        self.assertFalse(self.core.stop_server()['http_started'])
        self.assertIsNone(self.core.address)
    def test_reject_public_binding(self):
        with self.assertRaises(ValueError):self.core.start_server('8.8.8.8',8200,self.root)
        self.assertIsNone(self.core.server)
    def test_submit_results(self):
        self.core.submit('job',lambda:{'ok':True})
        self.core.task.join(timeout=3)
        self.assertFalse(self.core.busy)
        self.assertEqual(self.core.events.get_nowait(),('done','job',{'ok':True}))
    def test_submit_redacts_exception(self):
        def fail():raise ValueError('secret https://example.invalid')
        self.core.submit('job',fail)
        self.core.task.join(timeout=3)
        self.assertEqual(self.core.events.get_nowait(),('error','job','ValueError'))
    def test_catalog_examples(self):
        root=Path(__file__).resolve().parents[1]
        r=self.core.plan(root/'examples/channels.example.json',root/'examples/tv-evidence.example.json')
        self.assertEqual(r['blocked'],1)
        self.assertFalse(r['streaming_enabled'])
    def test_transcode_delegates(self):
        with patch('panel_core.transcode_lab.transcode',return_value={'speed_x':1.5}) as fn:
            r=self.core.transcode('in','out','h264-aac',30,2,'veryfast')
        fn.assert_called_once_with('in','out','h264-aac',30,2,'veryfast')
        self.assertEqual(r['speed_x'],1.5)

if __name__=='__main__':unittest.main()
