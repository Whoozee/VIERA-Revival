"""Experimental LAN-only UPnP media server for four synthetic test clips.
No TV firmware modifications, external URLs, or internet-facing deployment.
"""
import argparse, ipaddress, logging, re, socket, threading, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from xml.sax.saxutils import escape
import xml.etree.ElementTree as ET
from live_lab import LiveSource, LIVE_ID, LIVE_PATH, LIVE_FEATURES, PROFILES, serve_live

CD='urn:schemas-upnp-org:service:ContentDirectory:1'
CM='urn:schemas-upnp-org:service:ConnectionManager:1'
DEV='urn:schemas-upnp-org:device:MediaServer:1'
SOAP='http://schemas.xmlsoap.org/soap/envelope/'
DIDL='urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/'
MEDIA={'01_h264_aac.mp4':'video/mp4','02_h264_aac.ts':'video/mpeg','03_mpeg2_mp2.ts':'video/mpeg','04_h264_ac3.ts':'video/mpeg'}
LOG=logging.getLogger('viera.lab')
FEATURES='DLNA.ORG_OP=01;DLNA.ORG_CI=0' # Byte ranges, no transcoding; no guessed profile.

def local_ip(value):
    addr=ipaddress.IPv4Address(value)
    if not (addr.is_loopback or any(addr in ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))):
        raise ValueError('Use a private LAN address')
    return str(addr)

def xml(s): return ('<?xml version="1.0" encoding="UTF-8"?>'+s).encode()
def response(service,action,body):
    return xml(f'<s:Envelope xmlns:s="{SOAP}" s:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body><u:{action}Response xmlns:u="{service}">{body}</u:{action}Response></s:Body></s:Envelope>')

def catalog(files,base,object_id='0',flag='BrowseDirectChildren',start=0,count=0,live=None):
    def item(name):
        if name==LIVE_ID:
            return f'<item id="{LIVE_ID}" parentID="0" restricted="1"><dc:title>VIERA Live Test ({live.profile})</dc:title><upnp:class>object.item.videoItem</upnp:class><res protocolInfo="http-get:*:video/mpeg:{LIVE_FEATURES}">{base}{LIVE_PATH}</res></item>'
        mime=MEDIA[name]; size=files[name].stat().st_size
        return f'<item id="{name}" parentID="0" restricted="1"><dc:title>{name}</dc:title><upnp:class>object.item.videoItem</upnp:class><res protocolInfo="http-get:*:{mime}:{FEATURES}" size="{size}">{base}/media/{name}</res></item>'
    names=list(files)+([LIVE_ID] if live is not None else [])
    if flag=='BrowseMetadata' and object_id=='0': entries=[f'<container id="0" parentID="-1" restricted="1" childCount="{len(names)}"><dc:title>VIERA test media</dc:title><upnp:class>object.container.storageFolder</upnp:class></container>']
    elif flag=='BrowseMetadata' and object_id in names: entries=[item(object_id)]
    elif flag=='BrowseDirectChildren' and object_id=='0': entries=[item(n) for n in names]
    else: raise ValueError('unknown object or browse flag')
    total=len(entries); entries=entries[start:start+count] if count else entries[start:]
    didl=f'<DIDL-Lite xmlns="{DIDL}" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/">'+''.join(entries)+'</DIDL-Lite>'
    return f'<Result>{escape(didl)}</Result><NumberReturned>{len(entries)}</NumberReturned><TotalMatches>{total}</TotalMatches><UpdateID>1</UpdateID>'

# Minimal service description: Browse and capabilities. Not a complete DLNA implementation.
def scpd(service):
    defs = {'Browse':[('ObjectID','in','string'),('BrowseFlag','in','string'),('Filter','in','string'),('StartingIndex','in','ui4'),('RequestedCount','in','ui4'),('SortCriteria','in','string'),('Result','out','string'),('NumberReturned','out','ui4'),('TotalMatches','out','ui4'),('UpdateID','out','ui4')], 'GetSystemUpdateID':[('Id','out','ui4')], 'GetSearchCapabilities':[('SearchCaps','out','string')], 'GetSortCapabilities':[('SortCaps','out','string')]} if service==CD else {'GetProtocolInfo':[('Source','out','string'),('Sink','out','string')], 'GetCurrentConnectionIDs':[('ConnectionIDs','out','string')]}
    actions=[]; variables={}
    for name,args in defs.items():
        argxml=[]
        for arg,direction,typ in args:
            var='A_ARG_TYPE_'+arg; variables[var]=typ
            argxml.append(f'<argument><name>{arg}</name><direction>{direction}</direction><relatedStateVariable>{var}</relatedStateVariable></argument>')
        actions.append(f'<action><name>{name}</name><argumentList>'+''.join(argxml)+'</argumentList></action>')
    states=''.join(f'<stateVariable sendEvents="no"><name>{v}</name><dataType>{t}</dataType></stateVariable>' for v,t in variables.items())
    return xml('<scpd xmlns="urn:schemas-upnp-org:service-1-0"><specVersion><major>1</major><minor>0</minor></specVersion><actionList>'+''.join(actions)+'</actionList><serviceStateTable>'+states+'</serviceStateTable></scpd>')

def make_server(ip,port,media,live=None):
    ip=local_ip(ip)
    files={name:media/name for name in MEDIA if (media/name).is_file() and not (media/name).is_symlink()}
    if not files: raise ValueError('No generated clips found')
    udn='uuid:'+str(uuid.uuid5(uuid.NAMESPACE_URL,'viera-revival-lab:'+ip))
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(15)
        def log_message(self, fmt, *args):
            # Avoid printing client IPs or arbitrary request paths/headers.
            return
        def log_request(self, code='-', size='-'):
            path=urlsplit(self.path).path if hasattr(self,'path') else ''
            kind='media' if path.startswith('/media/') else ('control' if path.endswith('/control') else ('description' if path.endswith('.xml') else 'other'))
            LOG.info('HTTP %s %s status=%s',getattr(self,'command','unknown'),kind,code)
        def send_xml(self,data):
            self.send_response(200);self.send_header('Content-Type','text/xml; charset="utf-8"');self.send_header('Content-Length',str(len(data)));self.end_headers()
            if self.command!='HEAD':self.wfile.write(data)
        def do_GET(self): self.get()
        def do_HEAD(self): self.get()
        def get(self):
            path=urlsplit(self.path).path
            if path=='/device.xml':
                services=''.join(f'<service><serviceType>{s}</serviceType><serviceId>urn:upnp-org:serviceId:{n}</serviceId><SCPDURL>/{n}.xml</SCPDURL><controlURL>/{n}/control</controlURL><eventSubURL>/{n}/event</eventSubURL></service>' for s,n in ((CD,'ContentDirectory'),(CM,'ConnectionManager')))
                self.send_xml(xml(f'<root xmlns="urn:schemas-upnp-org:device-1-0"><specVersion><major>1</major><minor>0</minor></specVersion><device><deviceType>{DEV}</deviceType><friendlyName>VIERA Revival Lab</friendlyName><manufacturer>VIERA Revival</manufacturer><modelName>Test Media Server</modelName><UDN>{udn}</UDN><serviceList>{services}</serviceList></device></root>'));return
            if path in ('/ContentDirectory.xml','/ConnectionManager.xml'):
                self.send_xml(scpd(CD if path.startswith('/Content') else CM));return
            if path==LIVE_PATH:
                if live is None: self.send_error(404);return
                serve_live(self,live);return
            name=path.removeprefix('/media/')
            if not path.startswith('/media/') or name not in files: self.send_error(404);return
            if self.headers.get('TimeSeekRange.dlna.org') is not None:
                self.send_error(406,'Time seeking is unsupported');return
            size=files[name].stat().st_size; start=0;end=size-1;status=200
            if self.headers.get('Range'):
                match=re.fullmatch(r'bytes=(\d*)-(\d*)',self.headers['Range'])
                if not match or not any(match.groups()): self.send_response(416);self.send_header('Content-Range',f'bytes */{size}');self.end_headers();return
                a,b=match.groups()
                if a: start=int(a);end=min(end,int(b)) if b else end
                else: start=max(0,size-int(b))
                if start>end or start>=size: self.send_response(416);self.send_header('Content-Range',f'bytes */{size}');self.end_headers();return
                status=206
            self.send_response(status);self.send_header('Content-Type',MEDIA[name]);self.send_header('Accept-Ranges','bytes');self.send_header('Content-Length',str(end-start+1))
            if status==206:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
            if self.headers.get('getcontentFeatures.dlna.org')=='1':self.send_header('contentFeatures.dlna.org',FEATURES)
            if self.headers.get('transferMode.dlna.org')=='Streaming':self.send_header('transferMode.dlna.org','Streaming')
            self.end_headers()
            if self.command!='HEAD':
                with files[name].open('rb') as f:
                    f.seek(start);remaining=end-start+1
                    while remaining:
                        chunk=f.read(min(65536,remaining))
                        if not chunk:break
                        self.wfile.write(chunk);remaining-=len(chunk)
        def do_POST(self):
            services={'/ContentDirectory/control':CD,'/ConnectionManager/control':CM};service=services.get(self.path)
            if not service:self.send_error(404);return
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=32768:raise ValueError('invalid length')
                raw=self.rfile.read(length)
                if b'<!' in raw:raise ValueError('DTD prohibited')
                root=ET.fromstring(raw); body=root.find(f'{{{SOAP}}}Body'); act=list(body)[0];action=act.tag.split('}')[-1]
                if act.tag!=f'{{{service}}}{action}':raise ValueError('invalid service')
                args={e.tag.split('}')[-1]:e.text or '' for e in act}
                if action=='Browse' and service==CD:
                    start=int(args.get('StartingIndex','0'));count=int(args.get('RequestedCount','0'))
                    if start<0 or count<0:raise ValueError('negative paging')
                    result=catalog(files,f'http://{ip}:{self.server.server_port}',args.get('ObjectID','0'),args.get('BrowseFlag','BrowseDirectChildren'),start,count,live=live)
                else:
                    replies={(CD,'GetSystemUpdateID'):'<Id>1</Id>',(CD,'GetSearchCapabilities'):'<SearchCaps></SearchCaps>',(CD,'GetSortCapabilities'):'<SortCaps></SortCaps>',(CM,'GetProtocolInfo'):'<Source>http-get:*:video/mp4:*,http-get:*:video/mpeg:*</Source><Sink></Sink>',(CM,'GetCurrentConnectionIDs'):'<ConnectionIDs>0</ConnectionIDs>'}
                    result=replies[(service,action)]
                self.send_xml(response(service,action,result))
            except (ValueError,TypeError,KeyError,IndexError,ET.ParseError):self.send_error(400)
    class LabServer(ThreadingHTTPServer):
        def server_close(self):
            if live is not None:live.close()
            super().server_close()
    server=LabServer((ip,port),Handler);server.udn=udn;return server

def ssdp_reply(message,location,udn):
    if not message.startswith('M-SEARCH * HTTP/1.1'):return []
    headers={k.strip().lower():v.strip() for line in message.splitlines()[1:] if ':' in line for k,v in [line.split(':',1)]}
    if headers.get('man','').lower()!='"ssdp:discover"':return []
    targets=['upnp:rootdevice',udn,DEV,CD,CM];st=headers.get('st')
    return [('\r\n'.join(['HTTP/1.1 200 OK','CACHE-CONTROL: max-age=120','EXT:',f'LOCATION: {location}','SERVER: Python/3 UPnP/1.0 VIERA-Lab/0.1',f'ST: {t}',f'USN: {udn}' + ('' if t==udn else '::'+t),'',''])).encode() for t in targets if st in ('ssdp:all',t)]

def discover(server,ip,stop):
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM,socket.IPPROTO_UDP) as sock:
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);sock.bind(('',1900));sock.setsockopt(socket.IPPROTO_IP,socket.IP_ADD_MEMBERSHIP,socket.inet_aton('239.255.255.250')+socket.inet_aton(ip));sock.settimeout(1)
        while not stop.is_set():
            try: data,peer=sock.recvfrom(8192)
            except socket.timeout:continue
            replies=ssdp_reply(data.decode('ascii','ignore'),f'http://{ip}:{server.server_port}/device.xml',server.udn)
            if replies:LOG.info('SSDP discovery request: %s response(s)',len(replies))
            for reply in replies:sock.sendto(reply,peer)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ip',required=True,help='PC LAN IPv4 address');p.add_argument('--port',type=int,default=8200);p.add_argument('--media',required=True,type=Path);p.add_argument('--no-ssdp',action='store_true');p.add_argument('--live-seconds',type=int,default=0,help='Enable finite synthetic stream (1-900 seconds; default off)');p.add_argument('--live-profile',choices=tuple(PROFILES),default='h264-aac');a=p.parse_args()
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
    try:local_ip(a.ip)
    except ValueError as exc:p.error(str(exc))
    try:
        live=LiveSource(a.live_seconds,a.live_profile) if a.live_seconds!=0 else None
        srv=make_server(a.ip,a.port,a.media,live=live)
    except (ValueError,OSError) as exc:p.error(str(exc))
    stop=threading.Event()
    def run_discovery():
        try:discover(srv,a.ip,stop)
        except OSError as exc:LOG.error('SSDP unavailable (OS error %s); HTTP remains active. Check adapter, firewall and UDP 1900.',exc.errno)
    if not a.no_ssdp:threading.Thread(target=run_discovery,daemon=True).start()
    print(f'VIERA Revival Lab: http://{a.ip}:{srv.server_port}/device.xml — Ctrl+C to stop',flush=True)
    try:srv.serve_forever()
    except KeyboardInterrupt:pass
    finally:stop.set();srv.server_close()
