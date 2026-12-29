"""Executable language contract. No external compiler or test fixture needed."""
import sys,os,runpy,json,tempfile,subprocess as sp,collections as co,hashlib
from pathlib import Path
W=Path(os.environ['W'])
def inspect(cases):
    buckets=co.defaultdict(list)
    for j,(section,lang,goal,*_) in enumerate(cases):buckets[lang,goal].append(j)
    status=[]
    for check in (False,True):
        replies={}
        with tempfile.TemporaryDirectory(dir=W/'tmp') as f:
            for (lang,goal),group in buckets.items():
                paths=[Path(f)/str(i) for i in group]
                for i,p in zip(group,paths):p.write_bytes(cases[i][5].encode())
                cmd=[W/'bin/globin','--lang',lang,'--'+goal,'--attach','--json']
                if check:cmd.append('--check')
                r=sp.run([*cmd,*paths],capture_output=True,timeout=12)
                assert r.returncode in (0,1) and not r.stderr,(cmd,r.returncode,r.stderr[:350])
                for i,p,out in zip(group,paths,r.stdout.splitlines(),strict=True):
                    rec=json.loads(out)
                    assert rec.pop('path')==str(p)
                    n=rec['bytes'];nodes=rec['nodes']
                    assert not rec['stopped'] and n==len(p.read_bytes()) and len(nodes)==rec['nodeCount']
                    assert nodes[-1]['kind']=='Program' and nodes[-1]['first']==0
                    assert all(0<=v['first']<=k and 0<=v['start']<=v['end']<=n for k,v in enumerate(nodes))
                    assert all(0<=v['start']<=v['end']<=n and v['message'] for v in rec['diagnostics'])
                    assert all(0<=v['owner']<len(nodes) for v in rec['comments'])
                    replies[i]=rec
                assert r.returncode==int(any(replies[i]['diagnostics'] for i in group))
        status.append(replies)
    return status
def main(mode):
    assert __debug__
    cases=list(runpy.run_path('tests/syntax_cases.py')['rows']())
    a,b=inspect(cases)
    errors=[];counts=co.Counter();ledger=[];summaries={}
    for i,(section,lang,goal,feature,wanted,code,productions) in enumerate(cases):
        ok=''.join('N'if e[i]['diagnostics']else'Y'for e in (a,b))
        present=[n['kind'] for n in b[i]['nodes']]
        miss=set(productions)-set(present)
        if ok!=wanted or miss:errors.append((i,feature,wanted,ok,sorted(miss),code,b[i]['diagnostics'][:1]))
        if ok[0]=='Y':
            assert a[i]['nodes']==b[i]['nodes'] and a[i]['comments']==b[i]['comments'],(feature,code)
        counts[ok]+=1
        diags=[v['code'] for v in b[i]['diagnostics']]
        summaries.setdefault((section,feature,lang,goal),co.Counter())[wanted]+=1
        ledger.append(dict(i=i,section=section,grammar=lang,goal=goal,feature=feature,source=code,expected=wanted,actual=ok,required=productions,codes=diags,tree=present))
    for e in errors:print(*e)
    print(len(cases),'cases,',len(summaries),'features,',dict(counts),len(errors),'mismatches')
    if mode=='probe':return
    assert not errors
    p=Path('docs/cases.jsonl')
    content=''.join(json.dumps(o,ensure_ascii=False,separators=(',',':'))+'\n' for o in ledger)
    rows=['# Tested grammar cases','','Run `bash build.sh test` to check every row in both CLI modes. The [case ledger](cases.jsonl) gives the precise input, mode, required productions, checked diagnostic codes and emitted node kinds. Each count represents one source file. Use the [language guide](syntax.md) for policy and limitations.','','| Family | Grammar | Goal | Behavior | Accepted in both | Rejected in both | Rejected only with `--check` |','|---|---|---|---|---:|---:|---:|']
    for (section,feature,lang,goal),c in summaries.items():
        rows.append(f'| {section} | {lang} | {goal} | {feature} | {c["YY"]} | {c["NN"]} | {c["YN"]} |')
    rows.append('| **Total** | | | | '+ ' | '.join(str(counts[k])for k in ('YY','NN','YN'))+' |')
    for target,output in [(p,content),(p.with_name('cases.md'),'\n'.join(rows)+'\n')]:
        if mode=='record':target.write_text(output)
        else:assert mode=='verify' and target.read_text()==output,target
        print(target,hashlib.sha256(output.encode()).hexdigest())
if __name__=='__main__':main(sys.argv[1])
