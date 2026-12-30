"""Create original synthetic test clips; requires FFmpeg on PATH."""
import argparse, subprocess, json
from pathlib import Path

def generate(out):
    out.mkdir(parents=True, exist_ok=True)
    common = ['ffmpeg','-hide_banner','-loglevel','error','-y','-f','lavfi','-i','testsrc2=size=1280x720:rate=25','-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','8','-threads','2','-pix_fmt','yuv420p','-ac','2']
    variants = {
        '01_h264_aac.mp4':['-c:v','libx264','-profile:v','main','-level','3.1','-preset','veryfast','-c:a','aac','-b:a','128k','-movflags','+faststart'],
        '02_h264_aac.ts':['-c:v','libx264','-profile:v','main','-level','3.1','-preset','veryfast','-c:a','aac','-b:a','128k','-f','mpegts'],
        '03_mpeg2_mp2.ts':['-c:v','mpeg2video','-b:v','3M','-c:a','mp2','-b:a','192k','-f','mpegts'],
        '04_h264_ac3.ts':['-c:v','libx264','-profile:v','main','-level','3.1','-preset','veryfast','-c:a','ac3','-b:a','192k','-f','mpegts'],
    }
    results = {}
    for name,args in variants.items():
        target=out/name; subprocess.run(common+args+[str(target)],check=True,timeout=120)
        results[name]=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(target)],timeout=30))
    return results
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('out',type=Path);a=p.parse_args(); print(json.dumps(generate(a.out),indent=2))
