"""Generate Blood heap continuations from the very same recursive Blood grammar.

This tool operates on a small, deliberately restricted subset of Blood syntax.
It has no JS token or grammar table. Fail closed on unknown live fields/calls.
The generated artifact is checked in. Neither build nor execution needs Python.
"""
from pathlib import Path
import re,collections,sys,dataclasses
SOURCES='expression functions classes statements types jsx modules'.split()
@dataclasses.dataclass
class Fn:
    name:str
    args:dict
    out:str
    src:str
    file:str
    ir:object=None
    fields:dict=None
    types:dict=None
    blocks:dict=None
    start:int=0
def scan(inputs=None):
    fs={}
    for file in SOURCES:
        p=Path('src',file+'.blood')
        s=p.read_text() if inputs is None else inputs[file]
        for m in re.finditer(r'priv fn (\w+)\(mut p: Parser([^\n]*)\)(?: -> (\w+))? \{\n([\s\S]*?)\n\}',s):
            name,args,out,body=m.groups()
            params={}
            for part in filter(bool,args.split(',')):
                k,v=part.strip().split(': ')
                assert k.isidentifier() and v in ('bool','u32','u64','Mark','Node'),(name,k,v)
                params[k]=v
            fs[name]=Fn(name,params,out or '',body,file)
        assert len(re.findall(r'priv fn \w+\(mut p: Parser[^\n]*\{\n',s))==sum(f.file==file for f in fs.values()),file
    calls={k:set(re.findall(r'\b(\w+)\(mut p\b',f.src))&set(fs) for k,f in fs.items()}
    def walk(k,seen):
        if k in seen:return
        seen.add(k)
        for child in calls[k]:walk(child,seen)
    # A function suspends if it is recursive or can call a recursive function.
    recursive=set()
    for k in sorted(calls):
        reaches=set()
        for child in calls[k]:walk(child,reaches)
        if k in reaches:recursive.add(k)
    active=set(recursive)
    while True:
        new={k for k,v in calls.items() if v&active}-active
        if not new:break
        active|=new
    assert 'body' in active and 'target' in active
    return {k:f for k,f in fs.items() if k in active}

# The scalar layouts are intentionally explicit. The generated Blood is type-checked
# by the same compiler as the direct path. Slots are shared by unrelated procedures.
TYPES={
    'u64':'anchor split debt_at a first start end span before at pos arg_end j i from va back key_id key_index base group rest_at name_end end_name end_attr name_start_at begin rhs value m',
    'u32':'pending ctx f flags qualifier continuation op k t old trailing tag count kind item next initial args prec ck n',
    'bool':'forced decorated external retry outer derived derived rest this_param simple is_static ctor private_name single fragment spread pattern init let_head async_head vars of fallback caught directives distinguishing opt has minus done dot phase optional chain update logic success ok_tsx has_ctor',
    'Mark':'saved',
    'Node':'name label child extra',
    'u8':'b c q'
}
TABLE={w:t for t,words in TYPES.items() for w in words.split()}
OVERRIDE={
   ('try_type_args','m'):'Mark',('paren_type','m'):'Mark',('target','n'):'Node',('check_target','n'):'Node',
   ('arrow_head','c'):'u32',('ts_enum','b'):'u64',('ts_namespace','b'):'u64',
   ('import_stmt','b'):'u64',('import_stmt','more'):'bool'
}
TOK=re.compile(r"""//[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[\w]+|=>|\.\.|[(){};,\n]|&&|\|\||<<=|>>=|<<|>>|>=|<=|==|!=|\|=|&=|\+=|-=|\*=|\?\?|[^\s]""")
def render(tokens):
    # Leave member access, methods and suffixes attached.
    s=' '.join(tokens)
    s=re.sub(r'\b(\w+) \(',r'\1(',s)
    s=s.replace(' . ','.').replace(' [ ','[').replace(' ]',']').replace(' ,',',').replace(' )',')').replace('( ','(').replace(' : ',': ')
    s=s.replace('if(','if (').replace('while(','while (').replace('return(','return (')
    return s

class Parser:
    def __init__(self,f):
        self.f=f
        self.t=[]
        for tok in TOK.findall(f.src):
            if tok.startswith('//'):continue
            if tok=='\n' and (not self.t or self.t[-1] in ('\n','&&','||','|','&',',')):continue
            self.t.append(tok)
        self.i=0
    def now(self):return self.t[self.i] if self.i<len(self.t) else ''
    def get(self,w=None):
        t=self.now()
        assert t and (w is None or t==w),(self.f.name,w,self.t[self.i-4:self.i+15])
        self.i+=1
        return t
    def skip(self):
        while self.now() in (';','\n'):self.i+=1
    def until(self,stops):
        tokens=[];depth=0
        while (tok:=self.now()):
            if not depth and tok in stops:break
            if tok in ('{','(','['):depth+=1
            if tok in ('}',')',']'):depth-=1
            assert depth>=0,(self.f.name,tokens)
            t=self.get()
            if t!='\n' or 'match' in tokens:tokens.append(t)
        assert tokens and depth==0,(self.f.name,tokens)
        return tokens
    def block(self,top=False):
        if not top:self.get('{')
        seq=[]
        self.skip()
        while self.now() not in ('','}'):
            seq.append(self.statement())
            self.skip()
        if not top:self.get('}')
        else:assert not self.now(),self.f.name
        return seq
    def statement(self):
        self.skip()
        k=self.now()
        if k in ('if','while'):
            self.get()
            cond=self.until({'{'})
            yes=self.block()
            self.skip()
            no=[]
            if k=='if' and self.now()=='else':
                self.get()
                no=[self.statement()] if self.now()=='if' else self.block()
            return (k,cond,yes,no)
        if k=='match':
            self.get()
            expr=self.until({'{'})
            self.get('{')
            self.skip()
            branches=[]
            while self.now()!='}':
                label=self.until({'=>'})
                self.get('=>')
                code=self.block() if self.now()=='{' else [self.statement()]
                branches.append((label,code))
                self.skip()
            self.get('}')
            return ('match',expr,branches)
        assert k not in ('for','else','=>','{'),(self.f.name,k)
        cmd=self.until({';','\n','}'})
        return ('line',cmd)

def declare(f):
    types=dict(f.args)
    for name,ty in re.findall(r'\blet +(\w+)(?:: (\w+))? *=',f.src):
        ty=ty or OVERRIDE.get((f.name,name)) or TABLE.get(name)
        assert ty and types.get(name,ty)==ty,(f.name,name,ty)
        types[name]=ty
    f.types=types
    fields={}
    used=collections.Counter()
    for name,t in types.items():
        fields[name]={'Node':'n','Mark':'m','u64':'x','u32':'w','u8':'y','bool':'b'}[t]+str(used[t])
        used[t]+=1
    f.fields=fields
    return used

def split_call(tokens,fs):
    spots=[i for i,t in enumerate(tokens[:-3]) if t in fs and tokens[i+1:i+4]==['(','mut','p']]
    if not spots:return None
    assert len(spots)==1,tokens
    i=spots[0]
    call=fs[tokens[i]]
    d=0;args=[];part=[]
    for j in range(i+2,len(tokens)):
        t=tokens[j]
        if t==')' and d==0:
            args.append(part)
            break
        if t in ('(','[','{'):d+=1
        if t in (')',']','}'):d-=1
        if t==',' and d==0:args.append(part);part=[]
        else:part.append(t)
    assert args[0]==['mut','p'] and len(args)==len(call.args)+1,(call.name,args)
    return tokens[:i],call,args[1:],tokens[j+1:]

RET={'bool':'reply.yes','u32':'reply.word','u64':'reply.wide'}
def substitute(f,ts):
    return render(['z.'+f.fields[t] if t in f.fields and (not i or ts[i-1]!='.') else t for i,t in enumerate(ts)])

class Lower:
    def __init__(self,f,fs):
        self.f=f;self.fs=fs;self.nodes={}
    def add(self,*node):
        i=len(self.nodes)
        self.nodes[i]=node
        return i
    def set_branch(self,index,ts,a,b):
        spec=split_call(ts,self.fs)
        if not spec:
            self.nodes[index]=('test',substitute(self.f,ts),a,b)
        else:
            prefix,child,args,tail=spec
            assert not tail and prefix[-1]=='&&' and child.out=='bool',(self.f.name,ts)
            branch=self.add('test','reply.yes',a,b)
            call=self.call(child,args,branch)
            self.nodes[index]=('test',substitute(self.f,prefix[:-1]),call,b)
    def call(self,child,args,nxt):
        vals=[(child.fields[k],substitute(self.f,v)) for k,v in zip(child.args,args,strict=True)]
        return self.add('call',child.name,vals,nxt)
    def linear(self,ts,nxt):
        if ts[0]=='return':
            assert bool(self.f.out)==bool(ts[1:]),(self.f.name,ts)
            return self.add('ret',substitute(self.f,ts[1:]))
        return self.add('line',substitute(self.f,ts),nxt)
    def lower(self,seq,nxt,brk=None,cont=None):
        f=self.f
        for cmd in reversed(seq):
            k,v,*etc=cmd
            if k=='line':
                if v[0]=='let':
                    assert v[1] in f.fields,(f.name,v)
                    v=[v[1]]+v[v.index('='):]
                if v==['break']:assert brk is not None;nxt=brk;continue
                if v==['continue']:assert cont is not None;nxt=cont;continue
                call=split_call(v,self.fs)
                if call:
                    prefix,child,args,tail=call
                    if prefix or tail:
                        assert child.out,(child.name,v)
                        nxt=self.linear(prefix+[RET[child.out]]+tail,nxt)
                    nxt=self.call(child,args,nxt)
                else:nxt=self.linear(v,nxt)
            elif k=='match':
                choices=[(render(pat),self.lower(body,nxt,brk,cont)) for pat,body in etc[0]]
                nxt=self.add('match',substitute(f,v),choices)
            else:
                branch=self.add('unresolved')
                if k=='if':
                    yes=self.lower(etc[0],nxt,brk,cont)
                    no=self.lower(etc[1],nxt,brk,cont)
                else:
                    assert k=='while'
                    yes=self.lower(etc[0],branch,nxt,branch);no=nxt
                self.set_branch(branch,v,yes,no)
                nxt=branch
        return nxt
    def run(self):
        f=self.f
        seq=f.ir
        if f.out:
            assert seq[-1][0]=='line' and seq[-1][1][0]!='return',(f.name,seq[-1])
            seq[-1][1].insert(0,'return')
        end=self.add('ret','')
        entry=self.lower(seq,end)
        f.blocks=self.nodes;f.start=entry

def parse(inputs=None):
    fs=scan(inputs)
    sizes=collections.Counter()
    for f in fs.values():
        f.ir=Parser(f).block(True)
        sizes|=declare(f)
    for f in fs.values():
        Lower(f,fs).run()
    return fs,sizes
def successors(node):
    k,*v=node
    if k in ('line','call'):return [v[-1]]
    if k=='test':return v[-2:]
    if k=='match':return [i for _,i in v[1]]
    if k=='ret':return []
    assert False,node

def emit(f,fs,op,packed=None):
    graph=f.blocks
    # Only a return from a child, a branch join or a loop back edge needs a saved PC.
    seen=set();inbound=collections.Counter()
    frontier=[f.start]
    leaders={f.start}
    while frontier:
        i=frontier.pop()
        if i in seen:continue
        seen.add(i)
        succ=successors(graph[i])
        if graph[i][0]=='call':leaders.update(succ)
        inbound.update(succ)
        frontier.extend(succ)
    leaders|={i for i,n in inbound.items() if n>1}
    pcs={i:j for j,i in enumerate([f.start,*sorted(leaders-{f.start},reverse=True)])}
    out=[]
    def write(d,s):
        s=re.sub(r'\benter\(', 'heap_enter(',s)
        s=re.sub(r'\btarget_depth\(', 'heap_target_depth(',s)
        out.append('    '*d+s)
    done=set()
    def descend(idx,d,force=False):
        if idx in leaders and not force:
            write(d,f'z.pc = {pcs[idx]}')
            return
        assert idx not in done,(f.name,idx)
        done.add(idx)
        k,*v=graph[idx]
        if k=='line':
            write(d,v[0])
            descend(v[1],d)
        elif k=='match':
            write(d,'match '+v[0]+' {')
            for pattern,branch in v[1]:
                write(d+1,pattern+' => {')
                descend(branch,d+2)
                write(d+1,'}')
            write(d,'}')
        elif k=='test':
            write(d,'if '+v[0]+' {')
            descend(v[1],d+1)
            write(d,'} else {')
            descend(v[2],d+1)
            write(d,'}')
        elif k=='ret':
            if f.out:
                assert v[0],f.name
                write(d,RET[f.out]+' = '+v[0])
            write(d,'return false')
        else:
            assert k=='call'
            callee,fields,next_idx=v
            write(d,'// Suspend for '+callee)
            if packed is not None:
                for line in packed.suspend(f,callee,fields,next_idx,pcs[next_idx]):write(d,line)
                return
            write(d,f'z.pc = {pcs[next_idx]}')
            write(d,f'reply.next.op = {op[callee]}')
            write(d,'reply.next.pc = 0')
            for fld,val in fields:write(d,'reply.next.'+fld+' = '+val)
            write(d,'return true')
    write(0,'// '+f.file+'.blood, '+f.name+'  '+', '.join(name+'='+v for name,v in f.fields.items()))
    write(0,'@inline(never) @overflow(wrap)')
    write(0,'priv fn resume_'+f.name+'(mut p: Parser, mut z: Activation, mut reply: Resume) -> bool {')
    write(1,'while true {')
    write(2,'match z.pc {')
    for leader,pc in pcs.items():
        write(3,str(pc)+' => {')
        descend(leader,4,True)
        write(3,'}')
    write(3,'_ => { error_at(mut p,D_LIMIT); return false }')
    write(2,'}')
    write(1,'}')
    write(1,'false')
    write(0,'}')
    assert done==seen,(f.name,len(done),len(seen))
    return '\n'.join(out)

def generate(mode="packed",stats=None,inputs=None):
    fs,sizes=parse(inputs)
    op={name:i for i,name in enumerate(fs)}
    defaults={'Mark':'Mark { k:0, flags:0, lf:false, at:0, end:0, prev:0, nodes:0, comments:0, errors:0, ctx:0 }',
              'Node':'Node { start:0,end:0,first:0,tag:0 }','bool':'false'}
    layouts={value:f.types[k] for f in fs.values() for k,value in f.fields.items()}
    fields=['    op: u32 = 0','    pc: u32 = 0']
    for slot in sorted(layouts,key=lambda k:(-int({'u64':8,'u32':4,'u8':1,'bool':1,'Node':4,'Mark':8}[layouts[k]]),k)):
        ty=layouts[slot]
        fields.append('    '+slot+': '+ty+' = '+defaults.get(ty,'0'))
    text=['''// Generated by scripts/steps.py from the direct Blood grammar. Do not edit by hand.
namespace globin

@derive(Copy)
priv struct Activation {
'''+'\n'.join(fields)+'''
}
priv struct Resume {
    next: Activation = Activation {}
    yes: bool = false
    word: u32 = 0
    wide: u64 = 0
}''']
    packed=None
    if mode!="wide":
        from framegen import Packed,validate_records
        validate_records(inputs)
        packed=Packed(fs,op,successors,mode)
    for f in fs.values():text.append(emit(f,fs,op,packed))
    body=fs['body']
    params=', '.join(body.fields[k]+':true' for k in body.args)
    handlers='\n'.join('            '+str(op[k])+' => resume_'+k+'(mut p,mut z,mut reply)' for k in fs)
    text.append('''@overflow(wrap)
priv fn heap_body(mut p: Parser) -> u32 {
    let stack: Vec<Activation> = []
    let z = Activation { op: '''+str(op['body'])+', '+params+''' }
    let reply = Resume {}
    let remaining = p.src.len()*128 + 32768
    while true {
        if remaining == 0 { error_at(mut p,D_LIMIT); return 0 }
        remaining -= 1
        let suspend = match z.op {
'''+handlers+'''
            _ => { error_at(mut p,D_LIMIT); return 0 }
        }
        if suspend {
            if stack.len() >= MAX_ACTIVATIONS { error_at(mut p,D_LIMIT); return 0 }
            stack.push(z)
            z = reply.next
        } else {
            if stack.is_empty() { return reply.word }
            z = stack.pop() ?? Activation {}
        }
    }
    0
}''')
    result='\n\n'.join(text)+'\n'
    if packed is not None:
        result=packed.finish(result)
        if stats is not None:stats.update(packed.report())
    return result
if __name__=='__main__':
    out='\n'.join(line.rstrip() for line in generate().splitlines())+'\n'
    p=Path('src/steps.blood')
    if '--check' in sys.argv:
        assert p.read_text()==out,'Regenerate src/steps.blood first'
    else:p.write_text(out)
    print(p,len(out),out.count('fn resume_'),'resume functions')
