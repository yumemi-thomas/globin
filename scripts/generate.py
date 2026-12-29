"""Tables for the Blood scanner and public tree tags. Regeneration does not require either reference parser."""
from pathlib import Path
import json,random,html.entities,re
def array(ty,name,data,columns=16):
    return f'priv const {name}: [{ty}; {len(data)}] = [\n'+''.join('    '+', '.join(map(str,data[i:i+columns]))+',\n' for i in range(0,len(data),columns))+']\n'
def kw_table(schema,slots=512):
    words={int.from_bytes(w.encode(),'little'):t for w,t in schema['keywords'].items() if len(w)<=8}
    rng=random.Random(521)
    shift=64-(slots.bit_length()-1)
    for i in range(100000):
        m=rng.getrandbits(64)|1
        indices=[(w*m & ((1<<64)-1))>>shift for w in words]
        if len(set(indices))==len(indices):break
    else:raise ValueError('hash collision')
    payload=[0]*slots
    ids=[1]*slots
    for (w,t),i in zip(words.items(),indices):
        payload[i]=w;ids[i]=t
    return (array('u64','PACKED_WORDS',payload,8)+'\n'+array('u8','PACKED_CODES',ids,32)+f'''
// For names up to eight bytes the whole spelling fits in a register.
// Exact spelling check, including length. Identifiers cannot contain NULs.
@inline(always) @overflow(wrap)
priv fn keyword(s: [u8], start: u64, end: u64) -> u32 {{
    let n = end-start
    if n < 2 || n > 11 {{ return T_ID }}
    if n <= 8 && start+8 <= s.len() {{
        let v = std.bytes.load_u64_le(s,start)
        let shift = (8-n)*8
        let exact = (v << shift) >> shift
        let i = (exact * {m}) >> {shift}
        return if PACKED_WORDS[i] == exact {{ PACKED_CODES[i].to_u32() }} else {{ T_ID }}
    }}
    keyword_tail(s,start,end)
}}
''')

def prefix_table(codes):
    # The first 17 bits separate e.g. "static" and "string" at equal
    # lengths. A two-letter word has to occupy both possible bit slots.
    mult=1827551747
    entries=[1]*1024
    def slot(prefix,n):return ((((prefix*mult)&0xffffffff)>>22)+n)&1023
    for w,code in codes.items():
        assert w.isascii() and len(w)>=2 and 2<=code<=255
        key=int.from_bytes(w.encode(),'little')
        extra=[0,65536] if len(w)==2 else [key&65536]
        for z in extra:
            i=slot((key&65535)|z,len(w))
            if entries[i]!=1 or len(w)>8:
                entries[i]=0
                continue
            # The low byte is needed for the tag. Prove the discarded
            # source byte is unique given the slot and remaining bytes.
            for h in extra:
                for j in range(256):
                    if j!=ord(w[0]):
                        assert slot((key&65280)|h|j,len(w))!=i,(w,h,j)
            entries[i]=(key&~255)|code
    return array('u64','CANDIDATES',entries,8)+f"""
// Issue the prefix multiply independently of finding the end of a name.
// Slot plus bytes 1..7 uniquely identify the spelling, including length
// because there are no zero bytes in an identifier. Tag zero routes long
// keywords and slot collisions to a full comparison. See generate.py.
@inline(always) @overflow(wrap)
priv fn keyword(s: [u8], start: u64, end: u64) -> u32 {{
    let n = end-start
    if start+8 > s.len() || n == 0 {{ return keyword_tail(s,start,end) }}
    let code = candidate(std.bytes.load_u64_le(s,start),n)
    if code == 0 {{ return keyword_tail(s,start,end) }}
    code
}}
@inline(always) @overflow(wrap)
priv fn candidate(word: u64, n: u64) -> u32 {{
    let prefix = (word & 131071).to_u32()
    let i = ((((prefix * {mult}) >> 22) + n.to_u32()) & 1023).to_u64()
    let entry = CANDIDATES[i]
    let shift = (8-n)*8 & 63
    let key = word & (0xffffffffffffffff >> shift)
    let tag = entry ^ (key & 0xffffffffffffff00)
    if entry == 0 {{ return 0 }}
    if tag < 256 && n <= 8 {{ tag.to_u32() }} else {{ T_ID }}
}}
"""

def action_table(kinds):
    # Derive event kinds from the top-level arms. N_NAMESPACE starts an
    # ambient context, including when it has no node-specific TS errors.
    def active(file,name,spaces):
        body=Path('src/'+file+'.blood').read_text().split('priv fn '+name+'(')[1].split('\n}')[0]
        labels=' '.join(x.split('=>')[0] for x in body.splitlines() if x.startswith(' '*spaces+'N_'))
        return set(re.findall('N_[A-Z]+',labels))
    scope=active('check','check_scopes',16)
    ts=active('ts_checks','ts_node',8)|{'N_NAMESPACE','N_OBJECTTYPE'}
    order=['N_'+k.upper() for k in kinds]
    assert len(scope)>22 and len(ts)>16 and not (scope|ts)-set(order)
    return array('u64','CHECK_ACTION',[int(k in scope)+(int(k in ts)<<21)+(int(k=='N_REGEXP')<<42) for k in order],10)
def one_byte_tables(specials,ops,keywords,end_decimal):
    """A transition on the first byte is legal only if the second byte
    cannot extend that token. Include all compound operators, comments,
    escape starts, non-ASCII identifier continuations and leading-dot numbers.
    A false negative only sends work to the ordinary scanner."""
    assert min(map(len,keywords))>1
    # Each left byte carries one acceptance bit plus an 8-bit token.
    # A right byte accepts any subset. Zero on the left always defers.
    avoid={c:set() for c in '(){}[]:;,~@\x60.=?!%^/<>+-*&|'}
    for spelling in [*ops.values(),'//','/*','<!--','-->']:
        avoid[spelling[0]].add(ord(spelling[1]))
    avoid['.'].update(range(48,58))
    identifier={b for b in range(128) if chr(b).isalpha() or chr(b) in '_$'}
    digit=set(range(48,58))
    bad_id=identifier|digit|{92}|set(range(128,256))
    bad_num={b for b in range(256) if not end_decimal[b]}
    groups=[]
    left=[]
    for b in range(256):
        if chr(b) in avoid:token,exceptions=b,avoid[chr(b)]
        elif b in identifier:token,exceptions=specials['ID'],bad_id
        elif b in digit:token,exceptions=specials['NUM'],bad_num
        else:left.append(0);continue
        if exceptions not in groups:groups.append(exceptions)
        left.append(token|(1<<(8+groups.index(exceptions))))
    assert len(groups)<=24
    right=[sum(1<<(8+i) for i,exceptions in enumerate(groups) if b not in exceptions) for b in range(256)]
    return array('u32','ONE_HEAD',left)+'\n'+array('u32','ONE_AFTER',right)


def generate():
    # A node describes a production. Expressions, types and binding goals have distinct tags.
    kinds="""Error Program Identifier Binding Name PrivateName Label This Super Null Boolean Number BigInt String RegExp Template TemplatePart TaggedTemplate MetaProperty Array Hole Object Property Method Spread Rest
    Unary Update Binary Logical Assignment Conditional Sequence Parentheses Member Index Call New ImportCall Arrow Function FunctionDeclaration Parameter Parameters Class ClassDeclaration ClassBody Field StaticBlock Decorator ComputedKey
    ArrayPattern ObjectPattern BindingProperty DefaultPattern
    Directive EmptyStatement ExpressionStatement Block Return Throw Break Continue Debugger Labelled With If Switch Case While DoWhile For ForIn ForOf Try Catch Finally Variable VariableItem
    Import ImportDefault ImportNamespace ImportSpecifier Attributes Attribute Export ExportDefault ExportList ExportSpecifier ExportAll
    JsxElement JsxFragment JsxOpen JsxClose JsxName JsxAttribute JsxSpread JsxExpression JsxText JsxString
    TypeAnnotation TypeParameter TypeParameters TypeArguments TypeReference TypeName KeywordType LiteralType Union Intersection Tuple TupleItem ArrayType IndexedType ParenthesizedType OptionalType RestType ObjectType MappedType ConditionalType FunctionType ConstructorType OperatorType InferType QueryType ImportType TemplateType PredicateType CallSignature ConstructSignature MethodSignature PropertySignature IndexSignature Interface TypeAlias Heritage Enum EnumMember Namespace ModuleBlock ImportEquals ExportEquals NamespaceExport As Satisfies Assertion NonNull Instantiation ThisParameter
    Yield Await Chain Accessor Qualifier Omitted Implements ImplementsItem TypePredicateName ExternalModule JsxMemberExpression JsxNamespacedName""".split()
    vals={k:i for i,k in enumerate(kinds)}
    assert len(vals)==len(kinds)<256
    out=['// Generated by scripts/generate.py.','namespace globin','']
    for k,v in vals.items():out.append(f'pub const N_{k.upper()}: u32 = {v}')
    out+=['','pub fn kind_name(k: u32) -> str {','    match k {']+[f'        {v} => "{k}"' for k,v in vals.items()]+['        _ => "Unknown"','    }','}']
    specials={'EOF':0,'ID':1,'STR':2,'NUM':3,'BIG':4,'HASHNAME':5,'INVALID':6}
    ops={'ARROW':'=>','EQ':'==','NE':'!=','SEQ':'===','SNE':'!==','INC':'++','DEC':'--','POW':'**','AND':'&&','OR':'||','COAL':'??','OPT':'?.','ELLIPSIS':'...','LS':'<<','RS':'>>','URS':'>>>','LE':'<=','GE':'>=','ADDASSIGN':'+=','SUBASSIGN':'-=','MULASSIGN':'*=','DIVASSIGN':'/=','MODASSIGN':'%=','POWASSIGN':'**=','ANDASSIGN':'&&=','ORASSIGN':'||=','COALASSIGN':'??=','LSASSIGN':'<<=','RSASSIGN':'>>=','URSASSIGN':'>>>=','BITANDASSIGN':'&=','BITORASSIGN':'|=','XORASSIGN':'^='}
    reserved='break case catch class const continue debugger default delete do else enum export extends false finally for function if import in instanceof new null return super switch this throw true try typeof var void while with'.split()
    soft='as async await yield of from get set let static using assert with_ type satisfies interface implements declare abstract private protected public readonly override accessor keyof unique infer is asserts namespace module global require constructor out intrinsic any unknown never object string number boolean symbol bigint undefined meta target arguments eval package source defer'.split()
    soft.remove('with_')
    keywords=reserved+soft
    multi={name:128+i for i,name in enumerate(ops)}
    codes={w:len(ops)+128+i for i,w in enumerate(keywords)}
    assert max(codes.values())<256
    for k,v in {**specials,**multi,**{k.upper():v for k,v in codes.items()}}.items():
        out.append(f'priv const T_{k}: u32 = {v}')
    out+=[f'priv const T_KEYWORD: u32 = {min(codes.values())}',f'priv const T_SOFT: u32 = {codes["as"]}']
    tokenmap={v:k for k,v in specials.items()}|{multi[name]:op for name,op in ops.items()}|{v:k for k,v in codes.items()}|{ord(c):c for c in '!#%&()*+,-./:;<=>?@[\\]^\x60{|}~'}
    out+=['','pub fn operator_name(t: u32) -> str {','    match t {']+[f'        {k} => {json.dumps(v)}' for k,v in sorted(tokenmap.items()) if k]+['        _ => ""','    }','}']
    prec=[0]*256
    for i,ops2 in enumerate(['',',','=','?','|| ??','&&','|','^','&','== != === !==','< <= > >= in instanceof as satisfies','<< >> >>>','+ -','* / %','**']):
        for t in ops2.split():prec[next(n for n,s in tokenmap.items() if s==t)]=i
    for t in list(multi.values())[list(multi).index('ADDASSIGN'):]:prec[t]=2
    out+=['',array('u8','PRECEDENCE',prec)]
    classes=[0]*256
    for i in range(256):
        if i>=128:classes[i]=8
        elif chr(i).isalpha() or chr(i) in '_$':classes[i]=1
        elif chr(i).isdigit():classes[i]=2
        elif chr(i) in ' \t\r\n\v\f':classes[i]=3
        elif chr(i) in '"\'':classes[i]=4
        elif chr(i) in '/=<>!&|^*+-%?.':classes[i]=5
        elif chr(i) in '(){}[]:;,~@\x60':classes[i]=6
        else:classes[i]=7
    # Derive nibble masks for 16-lane and 64-lane identifier classification.
    hi=[0,0,1,2,4,8,16,32]+[0]*8
    lo=[sum(hi[h] for h in range(16) if classes[h*16+l] in (1,2)) for l in range(16)]
    assert all(bool(hi[i>>4]&lo[i&15])==(classes[i] in (1,2)) for i in range(256))
    for n,mask in [('HI_MASK',hi),('LO_MASK',lo)]:
        out.extend([array('u8',n,mask),array('u8',n+'_W',mask*4)])
    classes=[[0,128,8,4,16,32,64,1,2][x] for x in classes]
    out+=[array('u8','BYTE_KIND',classes)]
    # The length, first pair and final byte uniquely identify a keyword
    # candidate. Always check the full spelling before returning a token.
    bits=10
    key='(n.to_u32() << 24) | (s[end - 1].to_u32() << 16) | std.bytes.load_u16_le(s, start).to_u32()'
    mult=2679761031
    def h(w):return ((((len(w)<<24)|(ord(w[-1])<<16)|(ord(w[1])<<8)|ord(w[0]))*mult)&0xffffffff)>>(32-bits)
    assert len({h(w) for w in keywords})==len(codes)
    lut=[0]*(1<<bits);names=[0]*256;alphabet=[]
    for w,num in codes.items():
        lut[h(w)]=num;names[num]=len(alphabet)
        alphabet+=list(w.encode())+[0]*(12-len(w))
    assert max(map(len,codes))<=12
    out.extend([array('u8','KEY_LUT',lut,32),array('u16','KEY_OFFSET',names),array('u8','KEY_BYTES',alphabet,12),f'''
@inline(never) @overflow(wrap)
priv fn keyword_tail(s: [u8], start: u64, end: u64) -> u32 {{
    let n = end - start
    if n < 2 || n > 11 {{ return T_ID }}
    let key = {key}
    let t = KEY_LUT[((key * {mult}) >> {32-bits}).to_u64()].to_u32()
    if t == 0 {{ return T_ID }}
    let off = KEY_OFFSET[t.to_u64()].to_u64()
    if KEY_BYTES[off + n] == 0 && s[start..end].eq(KEY_BYTES[off..off+n]) {{ t }} else {{ T_ID }}
}}
'''])
    starts=[0 if i<=32 or i>=128 or chr(i) in '#/' else n for i,n in enumerate(classes)]
    ends=[1 if chr(i) in ')]};:' else 2 if i==44 else 0 for i in range(256)]
    atoms=[0]*256
    for t,k in {'ID':'Identifier','STR':'String','NUM':'Number','BIG':'BigInt'}.items():atoms[specials[t]]=vals[k]
    for t in ('true','false'):atoms[codes[t]]=vals['Boolean']|(codes[t]<<8)
    atoms[codes['this']]=vals['This'];atoms[codes['null']]=vals['Null']
    # Levels 1..14 are Pratt infix binding powers, 15 is postfix
    # update, 19+ need suffix processing (including TS lookahead).
    branches={'.':19,'(':20,'[':21,'\x60':22,'?.':23,'!':24,'<':25,'<<':25,'++':15,'--':15}
    continuation=prec.copy()
    for i,text in tokenmap.items():
        if text in branches:continuation[i]=branches[text]
    tight=[str(32<i<128 and chr(i) not in '/<#-').lower() for i in range(256)]
    out+=[f"priv const OPTIONAL_BRANCH: u32 = {branches['?.']}",array('u8','CONTINUE_AT',continuation),array('bool','JSX_TIGHT',tight)]
    out+=[prefix_table(codes),array('u8','START',starts),array('u8','END_TABLE',ends),array('u16','ATOM_KIND',atoms)]
    ends_decimal=[int(i < 128 and not (chr(i).isalnum() or i in (36,46,92,95))) for i in range(256)]
    out.append(array('u8','DEC_END',ends_decimal))
    # Keyword length must match even when the source contains a NUL. IDs never contain one.
    # All generated keywords are ASCII. NUL also cannot be a valid escape in an identifier.
    out.append(action_table(vals))
    same=set('Identifier Binding Name Label TemplatePart JsxName JsxText TypeName TypePredicateName'.split())
    other=set('String JsxString Number RegExp PrivateName BigInt'.split())
    assert not same&other and same|other <= set(kinds)
    route=[int(k in same)+(int(k in other)<<32) for k in kinds]
    out.append(array('u64','VALUE_ROUTE',route+[0]*(256-len(kinds))))
    out.append(one_byte_tables(specials,ops,keywords,ends_decimal).rstrip())
    Path('src/tables.blood').write_text('\n'.join(out)+'\n')
    Path('docs/schema.json').write_text(json.dumps({'kinds':vals,'tokens':tokenmap,'keywords':codes,'precedence':prec},indent=2)+'\n')
if __name__=='__main__':generate()
