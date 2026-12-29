"""Typed stack frames for Blood's heap grammar. Only live variables survive.
No byte views, pointer conversions or machine-endian assumptions. The low
three bytes of a descriptor contain routine, program counter and shape.
The remaining 40 bits store up to 8 booleans and one narrow field. Pairs
of other 32-bit values share a word. Wider fields are never narrowed.
"""
import collections as co
from liveness import liveness,locals_of

# These must agree with the two fixed value records allowed by steps.py.
# Convert each primitive component losslessly to/from a Blood u64.
RECORDS={
    'Mark':dict(k='u32',flags='u32',lf='bool',at='u64',end='u64',prev='u64',
                nodes='u64',comments='u64',errors='u64',ctx='u32'),
    'Node':dict(start='u32',end='u32',first='u32',tag='u32')
}
def validate_records(inputs):
    import re
    from pathlib import Path
    for record,file in (("Node","tree"),("Mark","core")):
        body=Path("src",file+".blood").read_text() if inputs is None else inputs[file]
        rows=body.split("struct "+record+" {\n",1)[1].split("\n}",1)[0].splitlines()
        fields=[re.fullmatch(r"\s*(?:pub )?(\w+): (\w+)",s).groups() for s in rows]
        assert fields==list(RECORDS[record].items()),("update the spill schema",record,fields)

def shape(fields):
    narrow=[];wide=[];flags=[]
    for name,ty in fields:
        atoms=[(name,ty)] if ty not in RECORDS else [(name+'.'+k,v) for k,v in RECORDS[ty].items()]
        for slot,t in atoms:
            assert t in ('bool','u8','u32','u64')
            (wide if t=='u64' else flags if t=='bool' else narrow).append((slot,t))
    assert len(flags)<=8
    # Physical order places the descriptor last for constant-time pop.
    slots={name:(i,0,'u64')for i,(name,_)in enumerate(wide)}
    width=len(wide)+len(narrow)//2+1
    for i,(name,t) in enumerate(narrow):
        slots[name]=(width-1 if not i else len(wide)+(i-1)//2,
                     32 if not i else 32*((i-1)&1),t)
    for i,(name,_)in enumerate(flags):slots[name]=(width-1,24+i,'bool')
    bits=[0]*width
    bits[-1]=(1<<24)-1
    for index,off,t in slots.values():
        mask=((1<<dict(bool=1,u8=8,u32=32,u64=64)[t])-1)<<off
        assert not mask&bits[index] and mask<2**64
        bits[index]|=mask
    return width,slots

class Packed:
    def __init__(self,fs,op,successors,mode):
        self.fs=fs;self.op=op;self.mode=mode
        self.live={k:liveness(f,successors)for k,f in fs.items()}
        self.patterns={}
        self.sites=[]
    def suspend(self,f,callee,fields,next_idx,pc):
        types=locals_of(f)
        live=self.live[f.name][next_idx]
        layout=tuple((k,types[k])for k in sorted(live))
        index=self.patterns.setdefault(layout,len(self.patterns))
        width,slots=shape(layout)
        self.sites.append((f.name,callee,next_idx,index,width))
        assert max(index,self.op[f.name],pc)<256
        header=self.op[f.name]|(pc<<8)|(index<<16)
        words=[[]for _ in range(width)]
        words[-1].append(hex(header)+'u64')
        for name,(i,bit,t)in slots.items():
            x='z.'+name
            if t=='bool':x='(if '+x+' { '+hex(1<<bit)+'u64 } else { 0u64 })'
            elif t!='u64':
                x+='.to_u64()'
                if bit:x='('+x+' << '+str(bit)+')'
            words[i].append(x)
        # End each push with the control word, which the dispatcher pops first.
        words=[' | '.join(w)for w in words]
        code=[]
        if 'reserve' in self.mode and width>=3:code.append('reply.stack.reserve('+str(width)+')')
        if 'bulk' in self.mode and width>=3:
            code+=['let packed: [u64; '+str(width)+'] = ['+', '.join(words)+']',
                   'reply.stack.extend(packed[0..'+str(width)+'])']
        else:code+=['reply.stack.push('+word+')'for word in words]
        # A child may reuse any caller register. Evaluate all source expressions
        # before assigning even its first argument. No extra Activation copy.
        child=locals_of(self.fs[callee])
        for key,text in fields:code.append('let arg_'+key+': '+child[key]+' = '+text)
        if 'clear'in self.mode:code.append('z = Activation {}')
        code+=['z.op = '+str(self.op[callee]),'z.pc = 0']
        for key,_ in fields:code.append('z.'+key+' = arg_'+key)
        code.append('return true')
        return code
    def pop(self):
        out=['''// The descriptor is always the last word. The source grammar's live
// ranges fix the width and component type of each preceding word.
@inline(never) @overflow(wrap)
priv fn restore_activation(mut z: Activation, mut stack: Vec<u64>) -> bool {
    let end = stack.len()
    if end == 0 { return false }
    let header = stack[end-1]''']
        if 'clear'in self.mode:out.append('    z = Activation {}')
        out+=['    z.op = (header & 255).to_u32()','    z.pc = ((header >> 8) & 255).to_u32()',
              '    match (header >> 16) & 255 {']
        for layout,index in self.patterns.items():
            width,slots=shape(layout)
            def decode(field):
                i,bit,t=slots[field]
                x='header' if i==width-1 else 'stack[end-'+str(width-i)+']'
                if t=='bool':return '('+x+' & '+hex(1<<bit)+') != 0'
                if bit:x='('+x+' >> '+str(bit)+')'
                if t!='u64':x+='.to_'+t+'()'
                return x
            out+=['        '+str(index)+' => {']
            if width>1:out+=['            if end < '+str(width)+' { return false }']
            for key,ty in layout:
                if ty in RECORDS:
                    v=ty+' { '+', '.join(f+': '+decode(key+'.'+f)for f in RECORDS[ty])+' }'
                else:v=decode(key)
                out.append('            z.'+key+' = '+v)
            out+=['            stack.truncate(end-'+str(width)+')','        }']
        out+=['        _ => { return false }','    }','    true','}']
        return '\n'.join(out)
    def finish(self,text):
        assert '    next: Activation = Activation {}'in text
        text=text.replace('@derive(Copy)\npriv struct Activation','priv struct Activation')
        text=text.replace('    next: Activation = Activation {}','    stack: Vec<u64> = []')
        text=text.replace('    let stack: Vec<Activation> = []','    let active: u64 = 0')
        start=text.index('        if suspend {')
        end=text.index('\n    }\n    0\n}',start)
        text=text[:start]+'''        if suspend {
            if active >= MAX_ACTIVATIONS { error_at(mut p,D_LIMIT); return 0 }
            active += 1
        } else {
            if active == 0 { return reply.word }
            active -= 1
            if !restore_activation(mut z,mut reply.stack) { error_at(mut p,D_LIMIT); return 0 }
        }'''+text[end:]
        return text+'\n'+self.pop()+'\n'
    def report(self):
        return dict(n=len(self.sites),layouts=len(self.patterns),largest=max(v[-1]for v in self.sites),
            words=co.Counter(v[-1]for v in self.sites),sites=self.sites)
