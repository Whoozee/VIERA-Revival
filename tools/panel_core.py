"""Headless controller for the local VIERA laboratory; no GUI dependency."""
import ctypes
import os
import queue
import shutil
import sys
import threading
from pathlib import Path
import dlna_lab
import live_lab
import lan_probe
import make_media
import channel_plan
import transcode_lab

def cpu_counters():
    """Return (busy,total) system counters; unavailable on unsupported hosts."""
    try:
        if sys.platform.startswith('linux'):
            with open('/proc/stat',encoding='ascii') as f:
                parts=f.readline().split()
            if parts[0]!='cpu':return None
            values=list(map(int,parts[1:9]))
            if len(values)<4:return None
            idle=values[3]+(values[4] if len(values)>4 else 0)
            return sum(values)-idle,sum(values)
        if os.name=='nt':
            from ctypes import wintypes
            idle,kernel,user=(wintypes.FILETIME() for _ in range(3))
            if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle),ctypes.byref(kernel),ctypes.byref(user)):
                return None
            def ticks(v):return (v.dwHighDateTime<<32)|v.dwLowDateTime
            total=ticks(kernel)+ticks(user)
            return total-ticks(idle),total
    except (OSError,ValueError,IndexError,AttributeError):
        return None
    return None

def cpu_percent(old,new):
    if old is None or new is None:return None
    busy=new[0]-old[0];total=new[1]-old[1]
    if total<=0 or not 0<=busy<=total:return None
    return round(100*busy/total,1)

class Controller:
    """One explicit task at a time; GUI consumes events on its main thread."""
    def __init__(self):
        self.events=queue.SimpleQueue()
        self.server=None
        self.http_thread=None
        self.ssdp_thread=None
        self.stop_event=None
        self.task=None
        self.address=None

    @property
    def busy(self):
        return self.task is not None and self.task.is_alive()

    def submit(self,name,fn):
        if self.busy:raise ValueError('Another task is running')
        def work():
            try:self.events.put(('done',name,fn()))
            except Exception as exc:
                # Do not expose paths, URLs or subprocess stderr in routine errors.
                self.events.put(('error',name,type(exc).__name__))
        self.task=threading.Thread(target=work,name='viera-task')
        self.task.start()

    def generate(self,directory):
        if self.server is not None:raise ValueError('Stop server before generating media')
        path=Path(directory)
        path.mkdir(parents=True,exist_ok=True)
        if any(path.iterdir()):raise ValueError('Choose an empty dedicated directory')
        if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
            raise ValueError('FFmpeg and ffprobe required')
        result=make_media.generate(path)
        return {'generated':len(result),'files':list(result)}

    def start_server(self,ip,port,directory,seconds=0,profile='h264-aac',ssdp=True):
        if self.server is not None:raise ValueError('Server already started')
        ip=dlna_lab.local_ip(ip)
        if type(port) is not int or not 0<=port<=65535:raise ValueError('Invalid port')
        live=live_lab.LiveSource(seconds,profile) if seconds else None
        server=dlna_lab.make_server(ip,port,Path(directory),live=live)
        stop=threading.Event()
        self.server,self.stop_event=server,stop
        self.address=(ip,server.server_port)
        self.http_thread=threading.Thread(target=server.serve_forever,name='viera-http')
        self.http_thread.start()
        if ssdp and not ip.startswith('127.'):
            def discovery():
                try:dlna_lab.discover(server,ip,stop)
                except OSError:
                    self.events.put(('notice','SSDP','Discovery unavailable; HTTP remains active'))
            self.ssdp_thread=threading.Thread(target=discovery,name='viera-ssdp')
            self.ssdp_thread.start()
        return {'http_started':True,'port':server.server_port,
                'ssdp_requested':bool(self.ssdp_thread),'synthetic_live_enabled':bool(live),
                'physical_tv_verified':False}

    def stop_server(self):
        if self.server is None:return {'http_started':False}
        self.stop_event.set()
        self.server.shutdown()
        self.server.server_close()
        self.http_thread.join()
        if self.ssdp_thread:self.ssdp_thread.join()
        self.server=self.http_thread=self.ssdp_thread=self.stop_event=self.address=None
        return {'http_started':False}

    def probe(self):
        if self.address is None:raise ValueError('Start server first')
        return lan_probe.probe(*self.address)

    def plan(self,catalog,evidence=None):
        return channel_plan.plan(channel_plan.read_json(catalog),
                                 channel_plan.read_json(evidence) if evidence else None)

    def transcode(self,source,output,profile,seconds,threads,preset):
        return transcode_lab.transcode(source,output,profile,seconds,threads,preset)
