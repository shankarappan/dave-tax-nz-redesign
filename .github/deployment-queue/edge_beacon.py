"""Recognize a site-bound Cloudflare Web Analytics edge addition only.

Unknown scripts/attributes/settings remain part of the original full HTML proof.
Vendor code must match SRI and come from the fixed official HTTPS asset origin.
"""
import base64
import hashlib
import json
import re
import threading
import urllib.request

BEACONS={'mplaw':'dd17cb01595840f28a2160eda020356e','davetax':'0b0c12cb53ff4634abfca48496e0a3fd','consulate':'854fc8ea0c5843c99c697198d286b1d3'}
SCRIPT=re.compile(rb'''<script type="module" src="(?P<src>https://static\.cloudflareinsights\.com/beacon\.min\.js/v[a-f0-9]{32}[0-9]{13})" integrity="sha512-(?P<sri>[A-Za-z0-9+/]{86}==)" data-cf-beacon='(?P<data>[^'<>]{1,512})' crossorigin="anonymous"></script>(?P<newline>\r?\n)?(?=</body>)''')
_verified=set();_lock=threading.Lock()

def verify_vendor(src,sri):
    key=(src,sri)
    with _lock:
        if key in _verified:return
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args):raise ValueError('Analytics script redirect rejected')
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
        request=urllib.request.Request(src.decode(),headers={'Accept-Encoding':'identity','User-Agent':'Mozilla/5.0 HermesReleaseVerification'})
        with opener.open(request,timeout=25) as response:
            if response.status!=200:raise ValueError('Analytics script unavailable')
            data=response.read(2_000_001)
        if len(data)>2_000_000 or base64.b64encode(hashlib.sha512(data).digest())!=sri:
            raise ValueError('Cloudflare analytics integrity mismatch')
        _verified.add(key)

def variants(raw,site,*,vendor_check=verify_vendor):
    if site not in BEACONS:raise ValueError('Unknown analytics site')
    matches=list(SCRIPT.finditer(raw))
    if not matches:return [raw]
    if len(matches)!=1:raise ValueError('Duplicate edge analytics script')
    m=matches[0];settings=json.loads(m['data'])
    if settings!={'version':'2024.11.0','token':BEACONS[site],'r':1,'spa':2}:
        raise ValueError('Unexpected site or analytics settings')
    vendor_check(m['src'],m['sri'])
    # Cloudflare adds exactly one optional newline with the script. Preserve the
    # original document's possible newline by trying these two bounded shapes.
    before,after=raw[:m.start()],raw[m.end():]
    return [raw,before+after,before+(m['newline'] or b'')+after]
