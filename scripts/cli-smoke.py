"""Black-box CLI tests, independent of the downloaded corpora and other engines."""
import json,os,subprocess as sp,tempfile
from pathlib import Path
W=Path(os.environ['W'])
assert __debug__
def run(*args,src=b'',code=0,parse=True):
    if isinstance(src,str):src=src.encode()
    p=sp.run([W/'bin/globin',*args],input=src,capture_output=True,timeout=20,cwd=work)
    assert p.returncode==code,(args,p.returncode,p.stdout[:260],p.stderr[:150])
    if not parse:return p
    assert not p.stderr,p.stderr[:200]
    rows=[json.loads(s)for s in p.stdout.split(b'\n') if s]
    assert rows
    for entry in rows:
        if 'nodes'not in entry:continue
        ns=entry['nodes'];cs=entry['comments']
        assert ns[-1]['kind']=='Program' and not ns[-1]['first']
        assert len(ns)==entry['nodeCount']and len(cs)==entry['commentCount']
        for i,n in enumerate(ns):assert 0<=n['first']<=i and 0<=n['start']<=n['end']<=entry['bytes']
        for c in cs:
            if 'owner'in c:assert 0<=c['owner']<len(ns)
    return rows
with tempfile.TemporaryDirectory(dir=W/'tmp') as name:
    work=Path(name)
    assert b'--commonjs' in run('--help',parse=False).stdout
    for cmd in (['--lang','wat'],['--lang'],['no such file.js']):assert run(*cmd,code=2,parse=False).stderr
    a,=run()
    assert a['path']=='-' and a['bytes']==0 and a['nodeCount']==1 and not a['diagnostics']
    src='/* 漢 */ export const C = <T,>(x:T) => <A title="x&amp;&#x1f600;">{x}</A>;'
    b,=run('--check','--attach','--lang','tsx','--json','-',src=src)
    assert b['bytes']==len(src.encode()) and b['comments'][0]['raw']=='/* 漢 */'
    assert 'owner' in b['comments'][0] and any(n.get('value')=='x&😀'for n in b['nodes'])
    c,=run('--json',src=r'let a="\ud800"; a = 1e400; let q=/a[\/]/giu;')
    assert any(n.get('value')=='\ud800'for n in c['nodes'])
    assert any(n.get('flags')=='giu'for n in c['nodes'])
    assert any(n.get('bits')=='7ff0000000000000'and n['value']is None for n in c['nodes'])
    d,=run('--json',src=b'let \x80=0',code=1)
    assert d['stopped'] and d['diagnostics'] and 'line'not in d['diagnostics'][0]
    e,=run('--json',src='let a=1;\r\nconst 𝒳 = ;',code=1)
    assert (e['diagnostics'][0]['line'],e['diagnostics'][0]['column'])==(1,11),e['diagnostics']
    fs={'-demo.cts':'return 3 as number','file name.d.mts':'declare const x: T;','元.jsx':'<Foo/>','x.tsx':src,'x.cjs':'return 42;','bad.js':'const = ;','after.js':'x;'}
    for path,body in fs.items():(work/path).write_text(body)
    rows=run('--json','--check','--',*fs,code=1)
    assert [v['path']for v in rows]==list(fs)
    assert [v['path']for v in rows if v['diagnostics']]==['bad.js']
    run('--script',src='with(o){x}')
    run('--module',src='with(o){x}',code=1)
    run('--commonjs',src='return x')
    run('--check',src='let x;let x;',code=1)
    n=3072
    e,=run('--json','--check',src='('*n+'x'+')'*n)
    assert e['heap'] and not e['stopped'] and e['nodeCount']==n+3
    print('CLI validation passed, including stdin, multiple files, escaping, invalid UTF-8, source positions and heap parsing.')
