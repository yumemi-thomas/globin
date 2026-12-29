"""Exact def/use over the restricted Blood continuation CFG.
Suspend points are the only places where a live value escapes the current frame."""
import re,collections as co
WIDTH={'u64':8,'u32':4,'u8':1,'bool':1,'Mark':64,'Node':16}
REF=re.compile(r'\bz\.([xywbmn]\d+)\b')
DEF=re.compile(r'^\s*z\.([xywbmn]\d+)\s*=\s*(?![=])')
def locals_of(f):
    return {f.fields[k]:f.types[k]for k in f.fields}
def liveness(f,successors):
    defs=[];uses=[]
    universe=locals_of(f)
    assert list(f.blocks)==list(range(len(f.blocks)))
    for op,*fields in f.blocks.values():
        expr=' '.join(v for _,v in fields[1]) if op=='call'else fields[0]
        d=DEF.match(expr)if op=='line' else None
        defs.append({d[1]}if d else set())
        uses.append(set(REF.findall(expr[d.end():] if d else expr)))
        # Register assignments in table form are the only definitions.
        # A future field family must be added to REF before it can spill.
        assert len(REF.findall(expr))==len(re.findall(r'\bz\.',expr)),expr
        assert set(REF.findall(expr))<=universe.keys(),expr
    live=[set() for _ in f.blocks]
    changed=True
    while changed:
        changed=False
        for i,b in f.blocks.items():
            after=set().union(*(live[j]for j in successors(b)))
            row=(after-defs[i])|uses[i]
            if row!=live[i]:
                assert live[i]<=row
                changed=True
                live[i]=row
    assert live[f.start]<={f.fields[k]for k in f.args},(f.name,live[f.start],f.args)
    return live
def profile():
    from steps import parse,successors
    fs,_=parse()
    max_width=co.Counter();lines=[];layouts=co.Counter()
    for f in fs.values():
        ty=locals_of(f)
        live=liveness(f,successors)
        for i,b in f.blocks.items():
            if b[0]!='call':continue
            regs=tuple(sorted(live[b[-1]]))
            widths=co.Counter(ty[k] for k in regs)
            max_width|=widths
            layouts[regs]+=1
            width=sum(WIDTH[k]*v for k,v in widths.items())
            lines.append((width,width-64*widths['Mark']-16*widths['Node'],f.name,i,b[1],regs))
    print('all',len(lines),'layouts',len(layouts),'max',max_width)
    print('widths',sorted(co.Counter((b+7)//8*8 for a,b,*_ in lines).items()))
    print('max core')
    for l in sorted(lines,key=lambda r:r[1],reverse=True)[:12]:print(*l)
    print('max total')
    for l in sorted(lines,reverse=True)[:6]:print(*l)
    print('extra',sum(1 for a,b,*_ in lines if a!=b))
if __name__=='__main__':profile()
