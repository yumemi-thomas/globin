from fetch import get,sha
from pathlib import Path
import html.entities
file=Path('pins/ucd.sha256')
p=get('DerivedCoreProperties-17.0.0.txt','https://www.unicode.org/Public/17.0.0/ucd/DerivedCoreProperties.txt',file.read_text().strip() if file.exists() else None)
if not file.exists():file.write_text(sha(p)+'\n')
table=[]
for line in p.read_text().splitlines():
    l=line.split('#')[0].strip()
    if not l:continue
    span,kind,*_=map(str.strip,l.split(';'))
    if kind not in ('ID_Start','ID_Continue'):continue
    parts=span.split('..')
    lo,hi=int(parts[0],16),int(parts[-1],16)
    if kind=='ID_Start':v=3
    else:v=1
    if not table:table=bytearray(0x110000)
    for c in range(lo,hi+1):table[c]|=v
for cp in (0x200c,0x200d):table[cp]|=1
from generate import array
out=['// Unicode 17.0.0 DerivedCoreProperties.txt. See LICENSE-UNICODE for terms.','namespace globin']
points=[(n<<2)|table[n] for n in range(128,len(table)) if table[n]!=table[n-1]]
out.append(array('u32','ID_CLASS',points,10))
out.append('''@overflow(wrap)
priv fn unicode_class(cp: u32) -> u32 {
    let lo: u64 = 0
    let hi: u64 = ID_CLASS.len()
    while lo < hi {
        let m = (lo + hi) >> 1
        if (ID_CLASS[m] >> 2) <= cp { lo = m + 1 } else { hi = m }
    }
    if lo == 0 { 0 } else { ID_CLASS[lo-1] & 3 }
}
''')
Path('src/unicode.blood').write_text('\n'.join(out))
data=sorted(dict(html.entities.name2codepoint,apos=39).items())
ent=['// HTML 4 single-codepoint names and apos.','namespace globin','priv fn entity_name(key: [u8]) -> u32 {','    match key.len() {']
for n in sorted(set(len(x) for x,v in data)):
    ent+=['        '+str(n)+' => {']
    for name,cp in data:
        if len(name)==n:ent+=['            if key.eq("'+name+'") { return '+str(cp)+' }']
    ent+=['            0','        }']
ent+=['        _ => 0','    }','}']
Path('src/entities.blood').write_text('\n'.join(ent)+'\n')
