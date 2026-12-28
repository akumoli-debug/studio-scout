"""Fetch one operator-specified, approved podcast transcript. No link following."""
from pathlib import Path
from urllib.parse import urlsplit
import http.client, ssl, socket, ipaddress, re, tempfile
from .connectors import read_transcript

def _download(host,path):
    # Resolve once and pin the socket to a public address. TLS verifies the named host.
    addresses=socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
    if not addresses:raise ValueError('Missing public host')
    for item in addresses:
        addr=ipaddress.ip_address(item[4][0])
        if not addr.is_global or addr.is_multicast or addr.is_reserved:raise ValueError('Use a public transcript host')
    address=addresses[0][4][0]
    ctx=ssl.create_default_context()
    conn=http.client.HTTPSConnection(host,port=443,timeout=12,context=ctx)
    try:
        with socket.create_connection((address,443),timeout=12) as raw:
            conn.sock=ctx.wrap_socket(raw,server_hostname=host)
            conn.request('GET',path,headers={'User-Agent':'StudioScout/2 (approved transcript reader)','Accept-Encoding':'identity'})
            res=conn.getresponse()
            if res.status!=200 or res.getheader('Content-Encoding','identity')!='identity':
                raise ValueError('Transcript unavailable. Redirects and compressed bodies are unsupported.')
            if res.headers.get_content_type() not in {'text/plain','application/json','text/vtt','application/x-subrip','application/srt'}:
                raise ValueError('Use a text transcript file or a local copy.')
            body=res.read(2*1024*1024+1)
            if len(body)>2*1024*1024:raise ValueError('Transcript exceeds 2 MB')
            return body
    finally:conn.close()

def extract(url,speaker,approved_host):
    u=urlsplit(url)
    if (not u.hostname or not re.fullmatch(r'[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',approved_host)
        or u.netloc!=approved_host or u.scheme!='https' or u.query or u.fragment
        or 'github' in u.hostname or u.hostname.endswith(('.example','.invalid','.test'))
        or not re.fullmatch(r'/[A-Za-z0-9._~%/-]+\.(vtt|srt|txt|json)',u.path)
        or any(c.isspace() for c in url)):
        raise ValueError('Specify the approved public transcript host and a clean HTTPS transcript URL')
    try:raw=_download(approved_host,u.path)
    except (OSError,http.client.HTTPException):raise ValueError('Transcript fetch failed. Try a permitted local transcript.') from None
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/('episode'+Path(u.path).suffix)
        p.write_bytes(raw)
        return read_transcript(p,speaker,url)
