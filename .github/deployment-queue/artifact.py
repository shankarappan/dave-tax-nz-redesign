"""Store only public build output in an immutable Git artifact ref.

Runs after the unprivileged build, using the job's ephemeral GitHub token. No
Cloudflare credential, personal login or website source is put in the artifact.
"""
import base64
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

REPOS={'mplaw':'shankarappan/hermes-mplaw-live','consulate':'shankarappan/hermes-consulate-live','davetax':'shankarappan/dave-tax-nz-redesign'}

def equivalent(a,b):
    def clean(proof):
        copy=json.loads(json.dumps(proof))
        for item in copy['resources'].values():
            if 'html' in item:item['html'].pop('raw_sha256',None)
        return copy
    return clean(a)==clean(b)

def main():
    site=os.environ['SITE'];sha=os.environ['GITHUB_SHA'];repo=os.environ['GITHUB_REPOSITORY']
    if REPOS.get(site)!=repo or not re.fullmatch('[a-f0-9]{40}',sha):raise ValueError('Unexpected artifact source')
    source=Path(os.environ['OUTPUT']);proof=json.loads(Path('/tmp/website-queue-proof.json').read_text())
    if proof['site']!=site or proof['marker']['commit']!=sha:raise ValueError('Artifact proof binding mismatch')
    branch='queue-artifacts/'+sha
    with tempfile.TemporaryDirectory(prefix='queue-public-artifact-') as temp:
        root=Path(temp);ask=root/'askpass.sh'
        ask.write_text('#!/bin/sh\ncase "$1" in *Username*) printf "%s" "x-access-token";; *) printf "%s" "$GH_TOKEN";; esac\n');ask.chmod(0o700)
        env={**os.environ,'GIT_ASKPASS':str(ask),'GIT_TERMINAL_PROMPT':'0','GIT_CONFIG_GLOBAL':'/dev/null','GIT_CONFIG_NOSYSTEM':'1'}
        def git(*args,check=True):
            result=subprocess.run(['git','-c','credential.helper=','-C',str(root),*args],env=env,capture_output=True,text=True)
            if check and result.returncode:raise RuntimeError('Public artifact Git operation failed: '+args[0])
            return result.stdout.strip()
        git('init','--initial-branch=public-artifact');git('remote','add','origin','https://github.com/'+repo+'.git')
        existing=git('ls-remote','origin','refs/heads/'+branch)
        if existing:
            commit=existing.split()[0];git('fetch','--depth=1','origin',commit)
            previous=json.loads(git('show',commit+':proof.json'))
            if not equivalent(proof,previous):raise ValueError('Same source produced different public output; do not replace the earlier artifact')
            proof=previous
        else:
            shutil.copytree(source,root/'website')
            for path in (root/'website').rglob('*'):
                if path.is_symlink():raise ValueError('Public artifact symlink')
                if path.is_file() and path.stat().st_size>25*1024*1024:raise ValueError('Public asset exceeds hosting upload limit')
            (root/'proof.json').write_text(json.dumps(proof))
            (root/'source.json').write_text(json.dumps({'site':site,'commit':sha,'schema':1}))
            git('config','user.name','Website production queue');git('config','user.email','41898282+github-actions[bot]@users.noreply.github.com')
            git('add','--','website','proof.json','source.json');git('commit','-m','Public build artifact for '+site+' '+sha)
            commit=git('rev-parse','HEAD');git('push','origin',commit+':refs/heads/'+branch)
        with open(os.environ['GITHUB_OUTPUT'],'a') as out:
            out.write('artifact_commit='+commit+'\n')
            out.write('proof_b64='+base64.b64encode(json.dumps(proof).encode()).decode()+'\n')
        print('IMMUTABLE_PUBLIC_ARTIFACT_READY',site,sha,commit)

if __name__=='__main__':main()
