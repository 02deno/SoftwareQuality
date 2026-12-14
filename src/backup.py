"""Snapshot the study in private, timestamped files. No writes to source databases."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from hashlib import sha256
from contextlib import closing
from urllib.request import build_opener, HTTPRedirectHandler, Request

from online import URL, key

ROOT = Path(__file__).resolve().parents[1]/'results/raw'


class StrictOrigin(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("Unexpected redirect. No credentials forwarded.")


def local(folder):
    for mode in ('pilot', 'main'):
        path = ROOT/mode/'study.sqlite'
        if not path.is_file():
            continue
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as src, \
             closing(sqlite3.connect(folder/(mode+'.sqlite'))) as dst:
            src.backup(dst)
            if dst.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise RuntimeError("Backup integrity check failed")
            print(mode, dst.execute("SELECT COUNT(finished) FROM tasks").fetchone()[0])


def online(folder):
    request = Request(URL+'/api', json.dumps({'action':'backup','token':key()}).encode(),
                      headers={'Content-Type':'application/json'})
    if sys.platform == 'win32':
        curl = Path(os.environ['SystemRoot'])/'System32/curl.exe'
        result = subprocess.run([str(curl),'-q','--silent','--show-error','--fail',
                                 '--max-time','45','--header','Content-Type: application/json',
                                 '--data-binary','@-',request.full_url],
                                input=request.data,stdout=subprocess.PIPE,check=True,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        snapshot = json.loads(result.stdout)
    else:
        with build_opener(StrictOrigin).open(request,timeout=45) as response:
            snapshot = json.load(response)
    if snapshot.get('format')!='blg625-v1' or not isinstance(snapshot.get('rows'),list):
        raise ValueError("Invalid backup format")
    target = folder/'online.json'
    with target.open('x', encoding='utf8') as out:
        json.dump(snapshot,out,ensure_ascii=False,indent=2)
    if json.loads(target.read_text(encoding='utf8')) != snapshot:
        raise RuntimeError("Backup verification failed")
    count=sum(len(r["payload"].get("records",[])) for r in snapshot['rows'])
    print("D1",len(snapshot['rows']),"rows",count,"responses")
    return count


def run():
    folder = ROOT/'backups'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    print(folder.relative_to(ROOT.parent.parent))
    errors=[]
    summary={'created_utc':datetime.now(timezone.utc).isoformat()}
    for operation in (online,local):
        try:
            result=operation(folder)
            if operation is online:
                summary['responses']=result
        except Exception as exc:
            errors.append(f'{operation.__name__}: {type(exc).__name__}')
    summary['sha256']={p.name:sha256(p.read_bytes()).hexdigest() for p in folder.iterdir() if p.is_file()}
    summary['errors']=errors
    (folder/'status.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
    if errors:
        raise RuntimeError(', '.join(errors))


if __name__ == "__main__":
    run()
