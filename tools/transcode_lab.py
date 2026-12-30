"""Bounded local-file MPEG-TS transcode and host performance measurement.

Only trusted, unencrypted, operator-authorized local media. No network sources.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from live_lab import PROFILES
from channel_plan import PROFILE_CODECS

FORMATS = {'.mp4':'mov', '.m4v':'mov', '.mov':'mov', '.mkv':'matroska', '.webm':'matroska', '.ts':'mpegts', '.m2ts':'mpegts', '.mpg':'mpeg', '.mpeg':'mpeg'}
MAX_SECONDS = 120
MAX_INPUT = 8 * 1024**3
MAX_OUTPUT = 128 * 1024**2
WIDTH, HEIGHT, FPS = 1280, 720, 25

def check(ok, message):
    if not ok:
        raise ValueError(message)

def local_input(path):
    path = Path(path)
    check(not path.is_symlink() and path.is_file(), 'input must be a regular local media file')
    check(path.suffix.lower() in FORMATS, 'unsupported input extension')
    check(0 < path.stat().st_size <= MAX_INPUT, 'input size outside allowed range')
    return path.resolve()

def options(profile, seconds, threads, preset):
    check(profile in PROFILES, 'unsupported output profile')
    check(type(seconds) is int and 1 <= seconds <= MAX_SECONDS, 'duration must be 1-120 seconds')
    check(type(threads) is int and 1 <= threads <= 4, 'threads must be 1-4')
    check(preset in ('ultrafast','veryfast'), 'unsupported preset')

def command(executable, source, target, profile, seconds, threads=2, preset='veryfast'):
    options(profile, seconds, threads, preset)
    source=local_input(source)
    video,audio=PROFILES[profile]
    args=[str(executable),'-hide_banner','-loglevel','info','-nostdin','-n',
          '-benchmark','-progress','pipe:1','-nostats',
          '-protocol_whitelist','file','-format_whitelist',FORMATS[source.suffix.lower()],
          '-threads',str(threads),'-i',str(source),
          '-map','0:v:0','-map','0:a:0','-sn','-dn','-map_metadata','-1','-map_chapters','-1',
          '-t',str(seconds),'-filter_threads','1',
          '-vf','scale=1280:720:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=25',
          '-c:v',video,'-pix_fmt','yuv420p','-threads:v',str(threads),
          '-g','25','-bf','0','-b:v','1800k','-maxrate','2500k','-bufsize','5000k']
    if video=='libx264':
        args+=['-profile:v','main','-level:v','3.1','-preset',preset,'-tune','zerolatency']
    args+=['-c:a',audio,'-b:a','192k','-ac','2','-ar','48000',
           '-f','mpegts','-mpegts_flags','+resend_headers','-fs',str(MAX_OUTPUT),str(target)]
    return args

def metrics(stdout, stderr, elapsed):
    # FFmpeg progress is machine-readable; only use completed progress.
    progress={}
    for line in stdout.splitlines():
        if '=' in line:
            key,value=line.split('=',1)
            progress[key]=value
    check(progress.get('progress')=='end','encoder did not report completion')
    try:
        duration=int(progress['out_time_us'])/1e6
    except (KeyError,ValueError):
        raise ValueError('missing encoder duration') from None
    check(math.isfinite(duration) and duration>0 and elapsed>0,'invalid encoder timing')
    match=re.search(r'utime=([\d.]+)s stime=([\d.]+)s rtime=([\d.]+)s',stderr)
    cpu=(float(match[1])+float(match[2])) if match else None
    speed=duration/elapsed
    return {'encoded_seconds':round(duration,3),'wall_seconds':round(elapsed,3),
            'speed_x':round(speed,3),'encoder_cpu_seconds':round(cpu,3) if cpu is not None else None,
            'mean_cpu_core_equivalents':round(cpu/elapsed,3) if cpu is not None else None,
            'host_speed_screen': 'headroom' if speed>=1.25 else ('marginal' if speed>=1 else 'slower-than-realtime')}

def inspect_output(executable, path, profile):
    result=subprocess.run([executable,'-v','error','-protocol_whitelist','file',
        '-format_whitelist','mpegts','-show_streams','-show_format','-of','json','-i',str(path)],
        capture_output=True,text=True,timeout=30,check=True)
    data=json.loads(result.stdout)
    videos=[s for s in data['streams'] if s.get('codec_type')=='video']
    audios=[s for s in data['streams'] if s.get('codec_type')=='audio']
    check(len(videos)==1 and len(audios)==1,'unexpected output stream count')
    v,a=videos[0],audios[0]
    check((v.get('codec_name'),a.get('codec_name'))==PROFILE_CODECS[profile],'output codec mismatch')
    check((v.get('width'),v.get('height'),v.get('pix_fmt'),v.get('r_frame_rate'))==(WIDTH,HEIGHT,'yuv420p','25/1'),'output video mismatch')
    check(a.get('channels')==2 and a.get('sample_rate')=='48000','output audio mismatch')
    if v['codec_name']=='h264':
        check(v.get('level')==31 and v.get('profile')=='Main','H.264 profile/level mismatch')
    size=path.stat().st_size
    check(0<size<MAX_OUTPUT and size%188==0,'invalid or truncated transport stream')
    duration=float(data['format']['duration'])
    check(math.isfinite(duration) and duration>0,'invalid output duration')
    return {'video':v['codec_name'],'audio':a['codec_name'],'width':WIDTH,'height':HEIGHT,
            'fps':FPS,'bytes':size,'duration_seconds':round(duration,3),
            'average_total_bitrate_kbps':round(size*8/duration/1000,1)}

def transcode(source, output, profile, seconds, threads=2, preset='veryfast'):
    options(profile,seconds,threads,preset)
    source=local_input(source)
    output=Path(output)
    check(output.suffix.lower()=='.ts','output must have .ts extension')
    check(not output.exists() and not output.is_symlink(),'output already exists')
    check(output.parent.is_dir(),'output directory must exist')
    ffmpeg,ffprobe=shutil.which('ffmpeg'),shutil.which('ffprobe')
    check(ffmpeg and ffprobe,'FFmpeg and ffprobe required')
    # Temporary directory on the destination filesystem, with no overwrite.
    with tempfile.TemporaryDirectory(prefix='.viera-',dir=output.parent) as tmp:
        target=Path(tmp)/'output.ts'
        args=command(ffmpeg,source,target,profile,seconds,threads,preset)
        start=time.monotonic()
        result=subprocess.run(args,capture_output=True,text=True,errors='replace',
                              timeout=seconds*6+30,check=True)
        elapsed=time.monotonic()-start
        report=metrics(result.stdout,result.stderr,elapsed)
        report.update(inspect_output(ffprobe,target,profile))
        check(report['duration_seconds']>=min(seconds,1)*0.8,'output too short')
        check(report['duration_seconds']<=seconds+0.5,'output exceeds requested duration')
        report.update({'requested_seconds':seconds,'profile':profile,'threads':threads,'preset':preset,
                       'physical_tv_verified':False,'streaming_enabled':False})
        # Exclusive create, rather than replacing an existing file.
        created=False
        try:
            with output.open('xb') as dest:
                created=True
                with target.open('rb') as src:shutil.copyfileobj(src,dest)
        except BaseException:
            if created:output.unlink(missing_ok=True)
            raise
        return report

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    p.add_argument('--profile',choices=tuple(PROFILES),default='h264-aac')
    p.add_argument('--seconds',type=int,default=30)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--preset',choices=('ultrafast','veryfast'),default='veryfast')
    a=p.parse_args(argv)
    try:
        report=transcode(a.input,a.output,a.profile,a.seconds,a.threads,a.preset)
    except ValueError as exc:p.error(str(exc))
    except (OSError,subprocess.SubprocessError,KeyError):
        p.error('local transcode or output inspection failed; check trusted input, codecs, tools and disk space')
    print(json.dumps(report,indent=2))
    return 0

if __name__=='__main__':raise SystemExit(main())
