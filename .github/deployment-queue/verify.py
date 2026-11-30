"""Credential-free full public-artifact verification for the shared release queue."""
import argparse
import base64
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import time
import urllib.parse
import urllib.request
from edge_beacon import variants as edge_variants

def digest(data):return hashlib.sha256(data).hexdigest()

def html_content_proof(raw):
 """Versioned, conservative content identity; all bytes except Tais SVG UUIDs.

 TaisBand.astro uses crypto.randomUUID() for collision-free SVG pattern/mask
 IDs. Canonicalize only declared, paired 32-hex instance IDs, preserving order
 and every reference. Do not strip scripts, URLs, assets, text or edge injection.
 Unknown build volatility fails closed and needs separate diagnosis.
 """
 if not isinstance(raw,bytes) or len(raw)>8_000_000:raise ValueError('Invalid/oversized HTML proof')
 patterns=re.findall(rb'<pattern\b[^>]*\bid="tais-pattern-([a-f0-9]{32})"',raw)
 masks=re.findall(rb'<mask\b[^>]*\bid="tais-mask-([a-f0-9]{32})"',raw)
 if len(set(patterns))!=len(patterns) or len(set(masks))!=len(masks) or not set(masks)<=set(patterns):raise ValueError('Unpaired/duplicate Tais SVG instance ID')
 ids={nonce:str(i).encode() for i,nonce in enumerate(patterns)}
 def normalize(match):
  nonce=match.group(2)
  if nonce not in ids:raise ValueError('Undeclared Tais SVG instance reference')
  return match.group(1)+b'instance-'+ids[nonce]
 stable=re.sub(rb'(tais-(?:pattern|mask)-)([a-f0-9]{32})(?![a-f0-9])',normalize,raw)
 return {'algorithm':'html-bytes-tais-svg-uuid-v1','raw_sha256':digest(raw),'stable_sha256':digest(stable),'normalized_svg_instances':len(ids)}

def _restore_cloudflare_email_html(raw, newline_mode=0):
    """Reverse known Cloudflare email shapes; the original full proof must match.

    newline_mode selects only whitespace directly introduced around rewritten
    email nodes/the empty decoder. Callers try the eight bounded combinations;
    they never normalize unrelated HTML whitespace, links, scripts or attributes.
    """
    from collections import Counter
    if not isinstance(raw, bytes) or len(raw) > 8_000_000 or newline_mode not in range(8):
        raise ValueError('Invalid HTML or email-restoration mode')
    original = raw
    hrefs, spans, plain = [], [], []

    def decode(payload, mailto=False):
        if len(payload) < 6 or len(payload) > 512 or len(payload) % 2:
            raise ValueError('Invalid Cloudflare email payload')
        data = bytes.fromhex(payload.decode('ascii'))
        value = bytes(c ^ data[0] for c in data[1:])
        mailbox, separator, query = value.partition(b'?')
        if not re.fullmatch(rb'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}', mailbox):
            raise ValueError('Unsupported Cloudflare email')
        if separator and (not mailto or not re.fullmatch(rb'subject=[A-Za-z0-9._~%+\-]*', query)
                          or re.search(rb'%(?![A-Fa-f0-9]{2})', query)):
            raise ValueError('Unsupported protected mailto query')
        return value

    def href(match):
        value = decode(match.group(1), mailto=True); hrefs.append(value.partition(b'?')[0])
        return b'href="mailto:' + value + b'"'

    def span(match):
        value = decode(match['payload']); spans.append(value)
        return ((match['pre'] or b'') if not newline_mode & 2 else b'') + value + (
            (match['post'] or b'') if not newline_mode & 2 else b'')

    def plaintext(match):
        value = decode(match['payload']); plain.append(value)
        return value + ((match['post'] or b'') if not newline_mode & 1 else b'')

    script = (rb'<script data-cfasync="false" '
              rb'src="/cdn-cgi/scripts/5c5dd728/cloudflare-static/email-decode\.min\.js">'
              rb'[ \t\r\n]*</script>(?P<post>\r?\n[ \t]*)?')
    try:
        restored = re.sub(rb'href="/cdn-cgi/l/email-protection#([a-f0-9]+)"', href, raw)
        restored = re.sub(
            rb'(?P<pre>\r?\n[ \t]*)?<span class="__cf_email__" data-cfemail="(?P<payload>[a-f0-9]+)">'
            rb'\[email&#160;protected\]</span>(?P<post>\r?\n[ \t]*)?', span, restored)
        restored = re.sub(
            rb'<a href="/cdn-cgi/l/email-protection" class="__cf_email__" data-cfemail="(?P<payload>[a-f0-9]+)">'
            rb'\[email&#160;protected\]</a>(?P<post>\r?\n[ \t]*)?', plaintext, restored)
    except (ValueError, UnicodeError):
        return original, {}
    # A protected mailto button may have a normal text label rather than an email
    # span. Restoring that href still has to reproduce the complete approved page.
    if (not hrefs and not plain) or len(hrefs) + len(plain) > 64 or Counter(spans) - Counter(hrefs):
        return original, {}
    if len(list(re.finditer(script, restored))) != 1:
        return original, {}
    restored = re.sub(script, lambda m: (m['post'] or b'') if not newline_mode & 4 else b'', restored, count=1)
    if any(fragment in restored for fragment in (
            b'/cdn-cgi/l/email-protection', b'__cf_email__', b'cloudflare-static/email-decode.min.js')):
        return original, {}
    return restored, {'kind': 'cloudflare-email-protection-5c5dd728', 'links': len(hrefs),
        'spans': len(spans), 'plaintext': len(plain), 'decoder_scripts': 1, 'newline_mode': newline_mode}

def make_proof(site,output,commit,release):
    if site not in {'mplaw','davetax','consulate'} or not re.fullmatch('[a-f0-9]{40}',commit):raise ValueError('Invalid exact source identity')
    if release.get('site')!=site or not re.fullmatch('[a-f0-9]{64}',str(release.get('tree_sha256'))):raise ValueError('Other-site or invalid release marker')
    version=release.get('version')
    if not isinstance(version,str) or not 1<=len(version)<=120 or any(not 32<=ord(c)<127 for c in version):raise ValueError('Invalid source version label')
    output=Path(output);marker={k:release[k] for k in ['site','version','tree_sha256']};marker['commit']=commit
    destination=output/'.well-known/website-release.json';destination.parent.mkdir(parents=True,exist_ok=True);destination.write_text(json.dumps(marker)+'\n')
    resources={}
    for file in sorted(output.rglob('*')):
        if file.is_symlink():raise ValueError('Public output symlink rejected')
        if not file.is_file():continue
        name=file.relative_to(output).as_posix()
        if name in {'404.html','404/index.html','.well-known/website-release.json','_headers','_redirects','_routes.json','_worker.js','.assetsignore'} or name.startswith('_worker.js/'):continue
        if any(x.startswith('.env') or x in {'credentials.json','auth.json'} for x in file.relative_to(output).parts):raise ValueError('Sensitive output filename')
        data=file.read_bytes();route='/'+name
        if file.suffix=='.html' and route.endswith('/index.html'):route=route[:-10]
        resources[route]={'html':html_content_proof(data)} if file.suffix=='.html' else {'sha256':digest(data),'bytes':len(data)}
    if '/' not in resources or len(resources)>4096:raise ValueError('Invalid public inventory')
    return {'schema':1,'site':site,'marker':marker,'resources':resources}

def fetch(url,origin):
    class FixedRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,request,fp,code,msg,headers,newurl):
            if urllib.parse.urlsplit(newurl).scheme!='https' or urllib.parse.urlsplit(newurl).netloc!=origin:raise ValueError('Redirect left the fixed public origin')
            return super().redirect_request(request,fp,code,msg,headers,newurl)
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),FixedRedirect())
    request=urllib.request.Request(url,headers={'Cache-Control':'no-cache','Accept-Encoding':'identity','User-Agent':'Mozilla/5.0 (compatible; HermesReleaseQueue/1.0)'})
    with opener.open(request,timeout=25) as r:
        if r.status!=200:raise ValueError('Unexpected public status')
        data=r.read(128_000_001)
    if len(data)>128_000_000:raise ValueError('Oversized public resource')
    return data

def verify_once(proof,site,url,policy=None,getter=fetch):
    if proof.get('schema')!=1 or proof.get('site')!=site or site not in {'mplaw','davetax','consulate'}:raise ValueError('Wrong-site proof')
    origin=urllib.parse.urlsplit(url).netloc
    if urllib.parse.urlsplit(url).scheme!='https' or not origin:raise ValueError('Fixed HTTPS origin required')
    stamp=str(time.time_ns());base=url.rstrip('/')
    marker_url=base+'/.well-known/website-release.json?queue_check='+stamp
    if json.loads(getter(marker_url,origin))!=proof['marker']:raise ValueError('Exact release is not live yet')
    def check(item):
        route,expected=item
        if not route.startswith('/') or '..' in route.split('/') or any(x in route for x in ['\\','?','#']):raise ValueError('Unsafe public route')
        raw=getter(base+urllib.parse.quote(route,safe='/.-_~')+'?queue_check='+stamp,origin)
        if 'html' in expected:
            for source in edge_variants(raw,site):
                for mode in range(8):
                    clean,_=_restore_cloudflare_email_html(source,newline_mode=mode);actual=html_content_proof(clean)
                    if all(actual[k]==expected['html'][k] for k in ['algorithm','stable_sha256','normalized_svg_instances']):return
            raise ValueError('Public HTML proof mismatch: '+route)
        if route=='/robots.txt' and policy:
            robot_policy=policy.get('managed_robots',policy)
            length=robot_policy.get('prefix_bytes',0)
            if (isinstance(length,int) and 0<length<len(raw) and digest(raw[:length])==robot_policy.get('prefix_sha256')
                    and b'# BEGIN Cloudflare Managed content' in raw[:length] and b'# END Cloudflare Managed Content' in raw[:length]):raw=raw[length:]
        if len(raw)!=expected['bytes'] or digest(raw)!=expected['sha256']:raise ValueError('Public byte proof mismatch: '+route)
    with concurrent.futures.ThreadPoolExecutor(6) as pool:list(pool.map(check,proof['resources'].items()))
    if json.loads(getter(marker_url,origin))!=proof['marker']:raise ValueError('Release changed during verification')
    return len(proof['resources'])

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['make','verify']);p.add_argument('--site',required=True);p.add_argument('--output');p.add_argument('--url');p.add_argument('--proof',default='/tmp/website-queue-proof.json');p.add_argument('--policy');a=p.parse_args()
    if a.action=='make':
        proof=make_proof(a.site,a.output,os.environ['GITHUB_SHA'],json.loads(Path('.website-release.json').read_text()))
        Path(a.proof).write_text(json.dumps(proof))
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('proof_b64='+base64.b64encode(json.dumps(proof).encode()).decode()+'\n')
        print('BUILD_PROOF_RECORDED',a.site,len(proof['resources']))
    else:
        proof=json.loads(base64.b64decode(os.environ['EXPECTED_PROOF_B64'])) if os.environ.get('EXPECTED_PROOF_B64') else json.loads(Path(a.proof).read_text())
        policy=json.loads(Path(a.policy).read_text()).get('managed_robots') if a.policy else None
        for attempt,delay in enumerate([0,5,10,20,30,30]):
            if delay:time.sleep(delay)
            try:count=verify_once(proof,a.site,a.url,policy);print('CONFIRMED_LIVE',a.site,proof['marker']['commit'],count);return
            except Exception as e:
                print('WAITING_FOR_EXACT_PUBLIC_PROOF',a.site,attempt+1,type(e).__name__,str(e)[:180],flush=True)
                if attempt==5:raise

if __name__=='__main__':main()
