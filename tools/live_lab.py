"""Opt-in finite synthetic MPEG-TS source. No remote inputs or TV changes."""
import logging
import shutil
import subprocess
import threading

LIVE_ID = 'synthetic-live'
LIVE_PATH = '/live/test.ts'
LIVE_FEATURES = 'DLNA.ORG_OP=00;DLNA.ORG_CI=0'
PROFILES = {
    'h264-aac': ('libx264', 'aac'),
    'h264-ac3': ('libx264', 'ac3'),
    'mpeg2-mp2': ('mpeg2video', 'mp2'),
}
LOG = logging.getLogger('viera.live')

def command(executable, seconds, profile, realtime=True):
    if type(seconds) is not int or not 1 <= seconds <= 900:
        raise ValueError('Live duration must be 1-900 seconds')
    if profile not in PROFILES:
        raise ValueError('Unknown live profile')
    video, audio = PROFILES[profile]
    pace = ['-re'] if realtime else []
    args = [executable, '-hide_banner', '-loglevel', 'error', '-nostdin',
            *pace, '-f', 'lavfi', '-i', 'testsrc2=size=1280x720:rate=25',
            *pace, '-f', 'lavfi', '-i', 'sine=frequency=440:sample_rate=48000',
            '-map', '0:v:0', '-map', '1:a:0', '-t', str(seconds),
            '-c:v', video, '-pix_fmt', 'yuv420p', '-threads:v', '2',
            '-g', '25', '-bf', '0', '-b:v', '1800k', '-maxrate', '2500k', '-bufsize', '5000k']
    if video == 'libx264':
        args += ['-profile:v', 'main', '-level:v', '3.1', '-preset', 'veryfast', '-tune', 'zerolatency']
    args += ['-c:a', audio, '-b:a', '192k', '-ac', '2', '-ar', '48000',
             '-f', 'mpegts', '-mpegts_flags', '+resend_headers', '-flush_packets', '1', 'pipe:1']
    return args

class LiveSource:
    """One encoder at a time; stop on disconnect, close or bounded watchdog."""
    def __init__(self, seconds, profile='h264-aac'):
        self.seconds, self.profile = seconds, profile
        command('ffmpeg', seconds, profile)
        self.executable = shutil.which('ffmpeg')
        if not self.executable:
            raise ValueError('FFmpeg is required for --live-seconds')
        self.lock = threading.Lock()
        self.process = None
        self.closed = False

    def start(self):
        with self.lock:
            if self.closed or self.process is not None:
                return None
            self.process = subprocess.Popen(
                command(self.executable, self.seconds, self.profile),
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, shell=False)
            return self.process

    @staticmethod
    def kill(process):
        if process.poll() is None:
            try: process.kill()
            except ProcessLookupError: pass

    def finish(self, process):
        try:
            self.kill(process)
            process.wait(timeout=5)
        finally:
            if process.stdout is not None:
                process.stdout.close()
            with self.lock:
                if self.process is process:
                    self.process = None

    def close(self):
        with self.lock:
            self.closed = True
            if self.process is not None:
                self.kill(self.process)

def serve_live(handler, source):
    # A finite, close-delimited body: no invented size or seek support.
    if handler.headers.get('Range') is not None:
        handler.send_error(416, 'Live byte seeking unsupported')
        return
    if handler.headers.get('TimeSeekRange.dlna.org') is not None:
        handler.send_error(406, 'Live time seeking unsupported')
        return

    def headers():
        handler.close_connection = True
        handler.send_response(200)
        handler.send_header('Content-Type', 'video/mpeg')
        handler.send_header('Cache-Control', 'no-store')
        handler.send_header('Connection', 'close')
        handler.send_header('Accept-Ranges', 'none')
        if handler.headers.get('getcontentFeatures.dlna.org') == '1':
            handler.send_header('contentFeatures.dlna.org', LIVE_FEATURES)
        if handler.headers.get('transferMode.dlna.org') == 'Streaming':
            handler.send_header('transferMode.dlna.org', 'Streaming')
        handler.end_headers()

    if handler.command == 'HEAD':
        headers()
        return
    try:
        process = source.start()
    except OSError:
        handler.send_error(503, 'Encoder unavailable')
        return
    if process is None:
        handler.send_error(503, 'Live test already in use or stopped')
        return
    timer = threading.Timer(source.seconds + 30, source.kill, args=(process,))
    timer.daemon = True
    timer.start()
    written = 0
    try:
        # Wait for first bytes before sending 200, so immediate encoder failure is visible.
        first = process.stdout.read1(188 * 128)
        if not first:
            handler.send_error(503, 'Encoder produced no data')
            return
        headers()
        chunk = first
        while chunk:
            handler.wfile.write(chunk)
            written += len(chunk)
            chunk = process.stdout.read1(188 * 128)
        code = process.wait(timeout=5)
        LOG.info('Synthetic stream ended: bytes=%s encoder_exit=%s', written, code)
    except (OSError, subprocess.TimeoutExpired):
        LOG.info('Synthetic stream interrupted: bytes=%s', written)
    finally:
        timer.cancel()
        source.finish(process)
