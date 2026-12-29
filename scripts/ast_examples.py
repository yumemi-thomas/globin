"""Choose one compact, concrete witness per attainable tag from the independent
tree printers. Validate the published JSON against a separately built CLI."""
import hashlib,os,re,json,subprocess as sp,sys,html
from collections import defaultdict
from pathlib import Path
def children(nodes,i):
    end=i;out=[]
    while end>nodes[i][3]:
        out.append(end-1)
        end=nodes[end-1][3]
    return list(reversed(out))
def generate():
    from specimen import KINDS,spec
    best={};result={}
    for suite in ('kind','positive'):
        for index,((key,text,lang,goal,_),nodes,comments)in enumerate(spec(suite)):
            # Prefer a short non-degenerate example, then shorter context.
            for i,(name,a,b,first,tag,bits,data)in enumerate(nodes):
                ch=children(nodes,i)
                score=(not ch,not (a<b),len(text)+2*(b-a),tag,suite,index,i)
                if name in best and best[name]<=score:continue
                best[name]=score
                result[name]=dict(suite=suite,index=index,key=key,lang=lang,goal=goal,
                    source=text.decode(),focus=i,kind=name,start=a,end=b,first=first,tag=tag,
                    children=[dict(id=j,kind=nodes[j][0],start=nodes[j][1],end=nodes[j][2])for j in ch])
    assert KINDS.keys()-result.keys()=={'Error','OptionalType','RestType'}
    return [result[k] for k in sorted(result,key=KINDS.__getitem__)]
def render(cases):
    def mono(text):
        text=html.escape(text).replace('|','&#124;').replace(chr(96),'&#96;').replace('\n','\\n').replace('\r','\\r')
        return '<code>'+text+'</code>'
    lines=['# Node examples','',
      'The [machine-readable examples](examples.json) include a complete source, language, goal, focused postorder ID, exact tag, interval and direct children for each row. All positions count UTF-8 bytes from zero. The table shows the focused text with line endings escaped. Empty intervals use ∅. The examples illustrate one form per kind. Optional children vary with the production.',
      '','[The printer](../scripts/ast_examples.py) selects from 10,279 independently constructed trees and checks the examples against the CLI. Error is a recovery placeholder. OptionalType and RestType are reserved. TupleItem uses flags for those roles. See [the AST guide](ast.md) for interpretation.',
      '','| ID | Kind | Example | Direct children in source order |','|---:|---|---|---|']
    for x in cases:
        txt=x['source'].encode()[x['start']:x['end']].decode()
        names=', '.join(e['kind']for e in x['children'])or '—'
        lines.append('| %d | %s | %s | %s |'%(x['tag']&255,x['kind'],mono(txt)if txt else '∅',names))
    return {Path('docs/examples.json'):json.dumps(cases,indent=1,ensure_ascii=False)+'\n',
            Path('docs/nodes.md'):'\n'.join(lines)+'\n'}
def verify():
    W=Path(os.environ['W'])
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    path=Path('docs/examples.json')
    docs=json.loads(path.read_text())
    files=W/'tmp'/'ast-examples';files.mkdir(exist_ok=True)
    groups=defaultdict(list)
    for i,d in enumerate(docs):
        file=files/(str(i)+'.'+d['lang'])
        file.write_text(d['source'])
        groups[d['lang'],d['goal']].append((file,d))
    for (lang,goal),cases in groups.items():
        args=[W/'bin/globin','--lang',lang,'--'+goal,'--json','--attach']+[p for p,_ in cases]
        out=sp.check_output(args,timeout=30)
        for line,(p,d)in zip(out.splitlines(),cases,strict=True):
            t=json.loads(line)
            assert t['path']==str(p) and not t['diagnostics'] and not t['stopped']
            nodes=t['nodes']
            j=d['focus'];n=nodes[j]
            assert all(n[k]==d[k] for k in ('start','end','tag','first','kind')),(j,d,n)
            cs=children([(0,0,0,e['first'])for e in nodes],j)
            assert [dict(id=q,**{k:nodes[q][k]for k in ('kind','start','end')})for q in cs]==d['children']
    print('verified',len(docs),'example trees',sha(path),sha(W/'bin/globin'))
if __name__=='__main__':
    assert __debug__
    if sys.argv[1]=='verify':verify()
    else:
        for path,txt in render(generate()).items():
            if sys.argv[1]=='build':path.write_text(txt)
            assert path.read_text()==txt,path
            print(path,len(txt))
