import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import transcode_lab as t

class TranscodeUnit(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.source=self.root/'input.mkv'
        self.source.write_bytes(b'local sample')
    def test_command_profiles(self):
        for profile in t.PROFILES:
            with self.subTest(profile=profile):
                cmd=t.command('ffmpeg',self.source,self.root/'out.ts',profile,30)
                self.assertEqual(cmd[cmd.index('-protocol_whitelist')+1],'file')
                self.assertEqual(cmd[cmd.index('-format_whitelist')+1],'matroska')
                self.assertEqual(cmd[cmd.index('-c:v')+1],t.PROFILES[profile][0])
                self.assertEqual(cmd[cmd.index('-c:a')+1],t.PROFILES[profile][1])
                self.assertIn('-n',cmd)
    def test_duration_and_threads_bounds(self):
        for seconds,threads in [(0,2),(121,2),(True,2),(1,0),(1,5),(1,True)]:
            with self.subTest(seconds=seconds,threads=threads),self.assertRaises(ValueError):
                t.command('ffmpeg',self.source,self.root/'out.ts','h264-aac',seconds,threads)
    def test_reject_playlist_and_url(self):
        source=self.root/'playlist.m3u8'
        source.write_text('#EXTM3U')
        with self.assertRaises(ValueError):t.local_input(source)
        with self.assertRaises(ValueError):t.local_input('https://example.invalid/video.mp4')
    def test_output_must_not_exist(self):
        target=self.root/'out.ts';target.write_bytes(b'original')
        with patch('transcode_lab.subprocess.run') as run:
            with self.assertRaises(ValueError):t.transcode(self.source,target,'h264-aac',1)
        run.assert_not_called()
        self.assertEqual(target.read_bytes(),b'original')
    def test_missing_tools(self):
        with patch('transcode_lab.shutil.which',return_value=None):
            with self.assertRaisesRegex(ValueError,'required'):
                t.transcode(self.source,self.root/'out.ts','h264-aac',1)
    def test_metrics_headroom(self):
        r=t.metrics('out_time_us=20000000\nprogress=end\n','bench: utime=8.000s stime=2.000s rtime=10.000s',10)
        self.assertEqual(r['speed_x'],2.0)
        self.assertEqual(r['mean_cpu_core_equivalents'],1.0)
        self.assertEqual(r['host_speed_screen'],'headroom')
    def test_metrics_slow_and_marginal(self):
        for elapsed,expected in [(20,'slower-than-realtime'),(9,'marginal')]:
            r=t.metrics('out_time_us=10000000\nprogress=end\n','',elapsed)
            self.assertEqual(r['host_speed_screen'],expected)
            self.assertIsNone(r['encoder_cpu_seconds'])
    def test_metrics_incomplete(self):
        with self.assertRaisesRegex(ValueError,'completion'):
            t.metrics('out_time_us=1000000\nprogress=continue\n','',1)
    def test_failed_encoder_leaves_no_output(self):
        target=self.root/'out.ts'
        with patch('transcode_lab.shutil.which',return_value='ffmpeg'),patch('transcode_lab.subprocess.run',side_effect=subprocess.CalledProcessError(1,['ffmpeg'])):
            with self.assertRaises(subprocess.CalledProcessError):
                t.transcode(self.source,target,'h264-aac',1)
        self.assertFalse(target.exists())
        self.assertEqual(list(self.root.iterdir()),[self.source])

class LocalEncoderIntegration(unittest.TestCase):
    def test_hevc_input_to_all_profiles(self):
        ffmpeg,ffprobe=shutil.which('ffmpeg'),shutil.which('ffprobe')
        if not ffmpeg or not ffprobe:
            if os.environ.get('VIERA_REQUIRE_FFMPEG')=='1':self.fail('FFmpeg required')
            self.skipTest('FFmpeg not installed')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/'synthetic.mkv'
            subprocess.run([ffmpeg,'-hide_banner','-loglevel','error','-nostdin',
                '-f','lavfi','-i','testsrc2=size=320x240:rate=25',
                '-f','lavfi','-i','sine=frequency=440:sample_rate=48000',
                '-t','2','-c:v','libx265','-preset','ultrafast','-threads','2',
                '-x265-params','pools=1:frame-threads=1','-pix_fmt','yuv420p',
                '-c:a','aac',str(source)],capture_output=True,check=True,timeout=60)
            for profile in t.PROFILES:
                with self.subTest(profile=profile):
                    output=root/(profile+'.ts')
                    r=t.transcode(source,output,profile,2)
                    self.assertEqual((r['video'],r['audio']),t.PROFILE_CODECS[profile])
                    self.assertEqual((r['width'],r['height'],r['fps']),(1280,720,25))
                    self.assertGreater(r['speed_x'],0)
                    self.assertGreaterEqual(r['duration_seconds'],1.8)
                    self.assertFalse(r['physical_tv_verified'])
                    self.assertTrue(output.is_file())
if __name__=='__main__':unittest.main()
