"""Read-only diagnostic client for an explicitly selected VIERA Revival LAN server.
Run on the PC or a second local device; no TV access and no network scan.
"""
import argparse
import json
import socket
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit
from dlna_lab import CD, SOAP, DIDL, MEDIA, local_ip
from live_lab import LIVE_ID, LIVE_PATH, LIVE_FEATURES

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

def request(url, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    with OPENER.open(req, timeout=5) as res:
        body = res.read(1048577)
        if len(body)>1048576: raise ValueError('response exceeds 1 MiB diagnostic limit')
        return res.status, res.headers, body

def probe(ip, port=8200):
    base=f'http://{local_ip(ip)}:{port}'
    if not 1<=port<=65535: raise ValueError('invalid port')
    result={'device':False,'catalog':False,'clips':[],'errors':[]}
    try:
        _,_,body=request(base+'/device.xml')
        root=ET.fromstring(body)
        ns={'d':'urn:schemas-upnp-org:device-1-0'}
        result['device']=root.findtext('.//d:friendlyName',namespaces=ns)=='VIERA Revival Lab'
        if not result['device']: raise ValueError('unexpected device')
        browse=f'<s:Envelope xmlns:s="{SOAP}"><s:Body><u:Browse xmlns:u="{CD}"><ObjectID>0</ObjectID><BrowseFlag>BrowseDirectChildren</BrowseFlag><Filter>*</Filter><StartingIndex>0</StartingIndex><RequestedCount>0</RequestedCount><SortCriteria></SortCriteria></u:Browse></s:Body></s:Envelope>'.encode()
        _,_,body=request(base+'/ContentDirectory/control',browse,{'Content-Type':'text/xml; charset="utf-8"','SOAPACTION':f'"{CD}#Browse"'})
        node=ET.fromstring(body).find('.//Result')
        if node is None or not node.text: raise ValueError('missing Browse result')
        didl=ET.fromstring(node.text)
        if didl.tag!=f'{{{DIDL}}}DIDL-Lite': raise ValueError('invalid DIDL')
        result['catalog']=True
        for item in didl.findall(f'{{{DIDL}}}item'):
            name=item.get('id'); resource=item.find(f'{{{DIDL}}}res')
            if name==LIVE_ID:
                if resource is None or resource.text!=base+LIVE_PATH:
                    result['errors'].append('unexpected live resource');continue
                try:
                    status,headers,body=request(resource.text,method='HEAD',headers={'getcontentFeatures.dlna.org':'1'})
                    result['live_head']=status==200 and headers.get('Content-Type')=='video/mpeg' and headers.get('contentFeatures.dlna.org')==LIVE_FEATURES and not body
                    if not result['live_head']:result['errors'].append('live HEAD failed')
                except (OSError,ValueError) as exc:result['errors'].append(type(exc).__name__)
                continue
            if name not in MEDIA or resource is None or resource.text!=base+'/media/'+name:
                result['errors'].append('unexpected catalog resource'); continue
            entry={'name':name,'head':False,'byte_range':False}
            result['clips'].append(entry)
            try:
                status,headers,body=request(resource.text,method='HEAD')
                size=int(headers.get('Content-Length','0'))
                entry['head']=status==200 and size>0 and not body
                if size<=0: raise ValueError('empty media')
                status,headers,body=request(resource.text,headers={'Range':'bytes=0-0','getcontentFeatures.dlna.org':'1'})
                entry['byte_range']=status==206 and len(body)==1 and headers.get('Content-Range')==f'bytes 0-0/{size}'
                entry['dlna_features']=headers.get('contentFeatures.dlna.org','')
            except (OSError,ValueError) as exc: result['errors'].append(type(exc).__name__)
    except (OSError,ValueError,ET.ParseError) as exc: result['errors'].append(type(exc).__name__)
    result['passed']=result['device'] and result['catalog'] and bool(result['clips']) and all(c['head'] and c['byte_range'] for c in result['clips']) and not result['errors']
    return result

def discover(ip, expected_server, port=8200, timeout=3):
    """One local SSDP search; retain only exact expected server LOCATION."""
    ip=local_ip(ip); expected=f'http://{local_ip(expected_server)}:{port}/device.xml'
    import time
    message=b'M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: "ssdp:discover"\r\nMX: 1\r\nST: upnp:rootdevice\r\n\r\n'
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM,socket.IPPROTO_UDP) as sock:
        sock.bind((ip,0));sock.setsockopt(socket.IPPROTO_IP,socket.IP_MULTICAST_IF,socket.inet_aton(ip))
        sock.setsockopt(socket.IPPROTO_IP,socket.IP_MULTICAST_TTL,1)
        sock.sendto(message,('239.255.255.250',1900))
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            sock.settimeout(max(.001,end-time.monotonic()))
            try: data,_=sock.recvfrom(8192)
            except socket.timeout:break
            lines=data.decode('ascii','ignore').splitlines()
            if not lines or not lines[0].startswith('HTTP/1.1 200'):continue
            headers={k.strip().lower():v.strip() for line in lines[1:] if ':' in line for k,v in [line.split(':',1)]}
            if headers.get('location')==expected:return True
    return False

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--server',required=True,help='Exact private IPv4 of the lab server')
    p.add_argument('--port',type=int,default=8200)
    p.add_argument('--ssdp-interface',help='Optional private IPv4 of this client; enables multicast test')
    a=p.parse_args()
    try:
        report=probe(a.server,a.port)
        if a.ssdp_interface:
            try:report['ssdp']=discover(a.ssdp_interface,a.server,a.port)
            except OSError:report['ssdp']=False
            report['passed']=report['passed'] and report['ssdp']
    except ValueError as exc:p.error(str(exc))
    print(json.dumps(report,indent=2))
    raise SystemExit(0 if report['passed'] else 1)
