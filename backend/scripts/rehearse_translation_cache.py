"""Disposable translation-cache handoff rehearsal, without production data.

Usage: python rehearse.py PATH_TO_translation_progress.py
Copies the exact cache module into two synthetic fixture trees; dependencies
and policy inputs are deliberately synthetic. Uses real SQLite operations and
independent Python processes. This is not an application or hosting benchmark.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

MODULE = Path(sys.argv[1]).resolve()
WORKER = r'''
import json, sys
from collections import namedtuple
from utils import translation_progress as cache
Field = namedtuple('Field', 'kind text language source employer context detection_text domain literal_slots')
args = json.loads(sys.argv[1])
f = Field('description', args.get('text', 'Synthetic public vacancy.'), 'en', args.get('source', 'platsbanken'), '', args.get('context',''), '', '', ())
p = args['path']
t = args.get('target','vi')
if args.get('deny'): cache.CATALOG['platsbanken']['credit'] = 'No public cache permission'
op = args['op']
if op == 'save': cache.save(p,{f:args.get('value','Mô tả công việc thử nghiệm.')},t)
if op == 'batch':
    start, n = args['start'], args['count']
    fields = [f._replace(text=f'Synthetic fixture {i}') for i in range(start,start+n)]
    cache.save(p, {x:'Fixture translation' for x in fields},t)
if op == 'keys':
    print(json.dumps({'keys': len(cache.keys_for([f._replace(text=f'Fixture {i}') for i in range(513)],t))})); sys.exit(0)
print(json.dumps({'revision': cache.revision(), 'eligible':cache.eligible(f), 'hit':cache.load(p,[f],t).get(f)},ensure_ascii=False))
'''

def fixture(root):
    utils = root / 'utils'
    data = root / 'data'
    catalogs = root / 'catalogs'
    for folder in (utils,data,catalogs/'messages'):
        folder.mkdir(parents=True,exist_ok=True)
    (utils/'__init__.py').write_text('')
    shutil.copyfile(MODULE,utils/'translation_progress.py')
    (utils/'site_language.py').write_text('from pathlib import Path\nCATALOGS=Path(__file__).resolve().parents[1]/"catalogs"\n')
    (utils/'source_policy.py').write_text('CATALOG={"platsbanken":{"access":"open","credit":"Arbetsförmedlingen · CC0"},"private":{"access":"agreement","credit":"Restricted"}}\n')
    for name in ('employment_terms.py','published_fields.py','qualification_terms.py','specialist_terms.py','swedish_assignments.py','swedish_schedules.py','taiwan_pay.py'):
        (utils/name).write_text('# synthetic revision input\n')
    for name in ('description_headings.json','occupation_terms.json','translation_models.json','reviewed_example.json'):
        (data/name).write_text('{}\n')
    (catalogs/'languages.json').write_text('{"vi":"Vietnamese"}\n')
    (catalogs/'messages'/'vi.json').write_text('{}\n')


def invoke(root,path,op='load',**kw):
    params={'path':str(path),'op':op,**kw}
    return subprocess.Popen([sys.executable,'-c',WORKER,json.dumps(params)],cwd=root,
                            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,
                            env={**os.environ,'PYTHONPATH':str(root)})


def result(p):
    out,err=p.communicate(timeout=10)
    assert p.returncode==0,err
    return json.loads(out)


def run(root,path,op='load',**kw):
    return result(invoke(root,path,op,**kw))


def main():
    x=MODULE.read_bytes()
    print('SOURCE',json.dumps({'bytes':len(x),'git_blob':hashlib.sha1(b'blob '+str(len(x)).encode()+b'\0'+x).hexdigest()}),flush=True)
    with tempfile.TemporaryDirectory(prefix='ijb-cache-fixture-') as td:
        root=Path(td); a=root/'instance_a'; b=root/'instance_b'
        fixture(a); fixture(b)
        ap=a/'cache.sqlite'; bp=b/'cache.sqlite'
        observations={}
        saved=run(a,ap,'save'); assert saved['hit'] is not None and saved['revision']
        restart=run(a,ap); assert restart==saved
        independent=run(b,bp); assert independent['revision']==saved['revision'] and independent['hit'] is None
        observations['independent_filesystems']={'writer':'hit','same_file_new_process':'hit','other_instance':'miss','same_revision':True}
        with sqlite3.connect(ap) as src, sqlite3.connect(bp) as dst:
            src.backup(dst)
        assert run(b,bp)['hit']==saved['hit']
        observations['disposable_sqlite_backup']='restored accepted fragment; no source text columns'
        with sqlite3.connect(bp) as db:
            cols=[row[1] for row in db.execute('pragma table_info(translations)')]
            assert cols==['cache_key','value','saved_at','expires_at']
            row=db.execute('select cache_key,value,saved_at,expires_at from translations').fetchone()
            assert len(row[0])==64 and row[3]-row[2]==86400
        for kw in ({'target':'de'},{'context':'different context'},{'text':'Changed original.'},{'deny':True}):
            assert run(b,bp,**kw)['hit'] is None
        observations['binding_and_policy']='target, context, original and permission changes miss'
        (b/'data'/'reviewed_example.json').write_text('{"policy":"changed"}\n')
        new=run(b,bp); assert new['revision']!=saved['revision'] and new['hit'] is None
        observations['revision_change']='old accepted fragment is not reused'
        for kw in ({'source':'private'},{'source':'local'},{'text':'Email: user@example.invalid'},
                   {'text':'Call +1 555 010 0123'},{'text':'https://example.invalid/apply'},
                   {'text':'X'*12001},{'value':'Email: user@example.invalid'}, {'value':'X'*4097}):
            test_path=root/'excluded.sqlite'
            assert run(a,test_path,'save',**kw)['hit'] is None and not test_path.exists(),kw
        observations['retention_exclusions']='8 synthetic cases rejected (private, local, source/output contact, source/output size)'
        with sqlite3.connect(ap) as db:
            db.execute('update translations set expires_at=0')
        assert run(a,ap)['hit'] is None
        observations['expired_fragment']='miss'
        corrupt=root/'corrupt.sqlite'; corrupt.write_bytes(b'not a database')
        assert run(a,corrupt)['hit'] is None
        assert run(a,corrupt,'save')['hit'] is None
        observations['corrupt_cache']='load/save fail open'
        run(a,ap,'save')
        with sqlite3.connect(ap) as lock:
            lock.execute('begin exclusive')
            start=time.monotonic()
            blocked=run(a,ap)
            waited=round(time.monotonic()-start,3)
            assert blocked['hit'] is None
            assert run(a,ap,'save')['hit'] is None
            lock.rollback()
        assert run(a,ap)['hit']==saved['hit']
        observations['busy_cache']={'read':'miss without exception','save':'no exception','read_elapsed_seconds':waited,'after_unlock':'hit'}
        assert run(a,ap,'keys')['keys']==512
        for i in range(5): run(a,ap,'batch',start=i*512,count=512)
        with sqlite3.connect(ap) as db:
            n=db.execute('select count(*) from translations').fetchone()[0]
            assert n==2048
            assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
        observations['capacity']={'query_key_cap':512,'rows_after_2560_fixture_saves':n,'integrity':'ok','bytes':ap.stat().st_size}
        # Local SQLite concurrent writes are optional; a dropped write is a
        # cache miss, not an applicant-facing or durable business-data loss.
        concurrent=root/'concurrent.sqlite'
        p1=invoke(a,concurrent,'save',text='Concurrent fixture A'); p2=invoke(a,concurrent,'save',text='Concurrent fixture B')
        result(p1); result(p2)
        with sqlite3.connect(concurrent) as db:
            assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
            n=db.execute('select count(*) from translations').fetchone()[0]
        observations['two_local_writers']={'rows_retained':n,'attempted':2,'integrity':'ok'}
        print('RESULT',json.dumps(observations,ensure_ascii=False,sort_keys=True),flush=True)
        print('PASS: isolated module rehearsal; no production data, hosting or app latency tested.',flush=True)

if __name__=='__main__': main()
