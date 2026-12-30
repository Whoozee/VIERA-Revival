"""Actual FFmpeg/ffprobe smoke tests. Required on Linux CI."""
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import live_lab as live

class EncoderIntegration(unittest.TestCase):
    def test_actual_mpegts_profiles(self):
        ffmpeg,ffprobe=shutil.which('ffmpeg'),shutil.which('ffprobe')
        if not ffmpeg or not ffprobe:
            if os.environ.get('VIERA_REQUIRE_FFMPEG')=='1':
                self.fail('FFmpeg and ffprobe are required for Linux CI')
            self.skipTest('FFmpeg or ffprobe not installed')
        expected={'h264-aac':('h264','aac'),'h264-ac3':('h264','ac3'),'mpeg2-mp2':('mpeg2video','mp2')}
        for profile,(v,a) in expected.items():
            with self.subTest(profile=profile):
                encoded=subprocess.run(live.command(ffmpeg,2,profile,realtime=False),capture_output=True,check=True,timeout=30).stdout
                self.assertGreater(len(encoded),188*10)
                self.assertEqual(len(encoded)%188,0)
                self.assertTrue(all(encoded[i]==0x47 for i in range(0,len(encoded),188)))
                data=subprocess.run([ffprobe,'-v','error','-show_streams','-of','json','-i','pipe:0'],input=encoded,capture_output=True,check=True,timeout=15)
                streams=json.loads(data.stdout)['streams']
                video=next(x for x in streams if x['codec_type']=='video')
                audio=next(x for x in streams if x['codec_type']=='audio')
                self.assertEqual((video['codec_name'],audio['codec_name']),(v,a))
                self.assertEqual((video['width'],video['height']),(1280,720))
                self.assertEqual(audio['sample_rate'],'48000')

if __name__=='__main__':unittest.main()
