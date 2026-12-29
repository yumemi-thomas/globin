"""Construct independent trees first, then print programs and their expected events.

A fixed seed per case keeps reduction and rechecks local. Syntax originates here,
never from a parser trace. Numeric reference is Python's correctly rounded float
and integer conversion. All positions are counted in UTF-8 bytes during printing.
"""
from dataclasses import dataclass
from pathlib import Path
import collections as co, json, random, sys, struct, gzip, itertools as it, hashlib
schema=json.loads(Path('docs/schema.json').read_text())
OPS={v:int(k) for k,v in schema['tokens'].items()}
KINDS=schema['kinds']
COMPUTED,OPT,ASYNC,GEN,PREFIX,SHORT,STATIC,TYPE,DECLARE,DEFINITE,ESC,INVALID,TRAIL,SELF,READONLY,ABSTRACT=(1<<q for q in range(16,32))
def bits(x):return struct.unpack('<Q',struct.pack('<d',float(x)))[0]
@dataclass
class AST:
    kind:str
    parts:tuple
    flags:int
    num:int
    value:str
@dataclass
class Comment:
    spelling:str
def n(kind,*parts,f=0,op=None,num=0,value=None):
    code=OPS[op] if isinstance(op,str) else op or 0
    if kind in ('Binary','Logical','Assignment','Unary','Update','Variable','Method'):value=op or ''
    if value is None and kind in ('Identifier','Binding','Name','Label','TypeName','TypePredicateName','JsxName','JsxText','TemplatePart'):
        value=parts[0]
    assert 0<=code<256 and f&65535==0
    return AST(kind,parts,KINDS[kind]|(code<<8)|f,num,value or '')
def ident(s='x',k='Identifier'):
    raw,val=s if isinstance(s,tuple) else (s,s)
    return n(k,raw,f=ESC if '\\' in raw else 0,value=val)
def par(x):return n('Parentheses','(',x,')')
def tp(x):return n('ParenthesizedType','(',x,')')
def name(s):return ident(s,'Name')
def bind(s):return ident(s,'Binding')
def ty(s='T'):return n('TypeReference',ident(s,'TypeName'))
def ann(x):return n('TypeAnnotation',': ',x)
def param(x='q',t=None):
    return n('Parameter',bind(x),ann(t) if t else '')
def number(raw,val):return n('Number',raw,num=bits(val))
def private(s):return n('PrivateName','#'+s,value=s)
def params(*seq):
    parts=[]
    for pair in seq:parts+=([] if not parts else [', '])+[pair]
    return n('Parameters','(',*parts,')')
def variable(s,x):return n('Variable','const ',n('VariableItem',bind(s),' = ',x,f=PREFIX),';',op='const')
def ret(x):return n('Return','return ',x,';')
def body(*items):return n('Block','{ ',*items,' }')
def args(*items):return n('TypeArguments','<',*items,'>')
def render(tree):
    buf=bytearray()
    nodes=[];comments=[];children={}
    def visit(z):
        if isinstance(z,str):buf.extend(z.encode());return
        if isinstance(z,Comment):
            start=len(buf);buf.extend(z.spelling.encode());end=len(buf)
            k=3 if z.spelling.startswith('#!') else 2 if z.spelling.startswith('/*') else 1
            comments.append([start,end,k,z.spelling.encode()])
            return
        start=len(buf);first=len(nodes);ids=[]
        for x in z.parts:
            j=visit(x)
            if j is not None:ids.append(j)
        here=len(nodes)
        nodes.append((z.kind,start,len(buf),first,z.flags,z.num,z.value.encode('utf8','surrogatepass')))
        children[here]=ids
        return here
    root=visit(tree)
    raw=bytes(buf)
    records=[]
    for a,b,k,data in comments:
        # Descend from the root independently for each comment. The enclosing
        # node's neighboring children determine attachment in source order.
        owner=root
        if k!=3:
            while True:
                child=next((j for j in children[owner] if nodes[j][1]<=a<=b<=nodes[j][2]),None)
                if child is None:break
                owner=child
            left=next((j for j in reversed(children[owner]) if nodes[j][2]<=a),None)
            right=next((j for j in children[owner] if nodes[j][1]>=b),None)
            if left is not None and not raw[nodes[left][2]:a].decode().strip(' \t\f\v\u00a0\u3000'):owner=left
            elif right is not None:owner=right
        records.append(('@comment',a,b,owner,k,0,data))
    return raw,nodes,records
class Maker:
    def __init__(self,lang,i,positive=False):
        self.positive=positive
        self.lang=lang;self.ts=lang in ('ts','tsx','dts');self.jsx=lang in ('jsx','tsx')
        self.r=random.Random('globin-spec-trees|2|'+lang+'|'+str(i))
        self.pick=self.r.choice
    def atom(self):
        r=self.r.randrange(13)
        if r<3:return ident(self.pick(['x','Y','_','café','紙',(r'\u0061pple','apple'),('e\u0301','e\u0301'),'αβ','𐐀x','$_0','glob\u200Cal']))
        if r==3:return number(*self.pick([('1.0000000000000001',1),('0x20000000000001',2**53+1),('1e-308',1e-308),('5e-324',5e-324),('1e+309',float('inf')),('1_2_3.4_5',123.45),('0b1010',10),('0o754',492),('.25',.25),('1.',1)]))
        if r==4:return n('BigInt','123_456_789_098_765_432_101n',value='123456789098765432101')
        if r==5:return n('Null','null')
        if r==6:return n('This','this')
        if r==7:
            k=self.pick(['true','false']);return n('Boolean',k,op=k,num=int(k=='true'))
        if r in (8,9):
            raw,val=self.pick([(r'\n\u{1F636}','\n😶'),(r'\uD83D\uDE42','🙂'),(r'\ud800','\ud800'),('β👗','β👗'),(r'\\\"','\\"'),('\\\r\nΩ','Ω'),(r'\x00','\x00')])
            return n('String','"',raw,'"',f=ESC if '\\' in raw else 0,value=val)
        if r==10:
            raw,flags,mask=self.pick([(r'[\]/]+','giu',67),(r'(?<n>a|b)\k<n>','d',32),(r'\p{Letter}+','u',64),(r'[a-z&&[^aeiou]]','v',128),(r'a\/[b]','im',6)])
            if self.positive and flags=='v':raw='[[a-z]&&[^aeiou]]'
            return n('RegExp','/',raw,'/',flags,op=mask,num=mask,value=raw)
        if r==11:return n('String',"'plain'",value='plain')
        return n('Template','\x60',n('TemplatePart','end'),'\x60')
    def type(self,d):
        if d<=0:
            k=self.pick(['number','string','any','unknown','object','T','U','V','W'])
            return ty(k) if len(k)==1 else n('KeywordType',k,op=k)
        r=self.r.randrange(12)
        a=self.type(d-1)
        if r==0:return n('Union',tp(a),' | ',tp(self.type(d-1)))
        if r==1:return n('Intersection',tp(a),' & ',tp(self.type(d-1)))
        if r==2:return n('ArrayType',tp(a),'[]')
        if r==3:return n('IndexedType',tp(a),'[',self.type(d-1),']')
        if r==4:return n('TypeReference',ident('Foo','TypeName'),args(a,', ',self.type(d-1)))
        if r==5:return n('ConditionalType',tp(a),' extends ',ty('Base'),' ? ',self.type(d-1),' : ',self.type(d-1))
        if r==6:return n('Tuple','[',n('TupleItem',a),', ',n('TupleItem','...',n('ArrayType',ty(),'[]'),f=GEN),']')
        if r==7:return n('FunctionType',params(param('q',a)),' => ',self.type(d-1))
        if r==8:return n('OperatorType','keyof ',tp(a),op='keyof')
        if r==9:return n('ObjectType','{ ',n('PropertySignature',name('value'),'?',ann(a),';',f=OPT),' }')
        if r==10:return n('TemplateType','\x60',n('TemplatePart','x'),'\x24{',a,'}',n('TemplatePart','y'),'\x60')
        return n('QueryType','typeof ',ident('obj','TypeName'),'.',ident('default','TypeName'))
    def markup(self,d):
        x=self.expr(d-1)
        child=n('JsxExpression','{',par(x) if self.positive and x.kind=='Sequence' else x,'}')
        def elname():
            if tag=='A.B':return n('JsxMemberExpression',n('JsxName','A'),'.',n('JsxName','B'))
            if tag=='m:bar':return n('JsxNamespacedName',n('JsxName','m'),':',n('JsxName','bar'))
            return n('JsxName',tag)
        tag=self.pick(['C','item-view','A.B','m:bar'])
        attr=n('JsxAttribute',n('JsxName','title'),'=',n('JsxString','"β&amp;&#x61;"',f=ESC,value='β&a'))
        if self.r.randrange(4)==0:
            return n('JsxFragment',n('JsxOpen','<>'),child,n('JsxClose','</>'))
        if self.r.randrange(3)==0:
            return n('JsxElement',n('JsxOpen','<',elname(),' ',attr,' ',n('JsxSpread','{...',ident('props'),'}'),'/>',f=SELF),f=SELF)
        return n('JsxElement',n('JsxOpen','<',elname(),' ',attr,'>'),
                 n('JsxText','&#x1f630;\r\n&copy;',f=ESC,value='😰\n©'),child,n('JsxClose','</',elname(),'>'))
    def expr(self,d):
        if d<=0:return self.atom()
        kind=self.r.randrange(22+5*self.ts+5*self.jsx)
        if kind>=22+5*self.ts:return self.markup(d)
        a=self.expr(d-1)
        if kind<4:
            op=self.pick(['+','-','/','%','==','===','**','&','|','^','>>>','in','instanceof','??','||','&&','<='])
            return n('Logical' if op in ('??','&&','||') else 'Binary',par(a),' ',Comment('/*中*/') if kind==1 else '',op,' ',par(self.expr(d-1)),op=op)
        if kind==4:return n('Conditional',par(a),' ? ',par(self.expr(d-1)),' : ',par(self.expr(d-1)))
        if kind==5:
            op=self.pick(['typeof','void','-','+','!','~'])
            return n('Unary',op,' ',par(a),op=op,f=PREFIX)
        if kind==6:return n('Sequence',par(a),', ',par(self.expr(d-1)))
        if kind==7:return n('Member',par(a),'.',name(('def\\u0061ult','default')))
        if kind==8:return n('Index',par(a),'[',self.expr(d-1),']',f=COMPUTED)
        if kind==9:return n('Chain',n('Call',n('Member',par(a),'?.',name('fn'),f=OPT),'?.(',par(self.expr(d-1)),')',f=OPT))
        if kind==10:return n('Call',par(a),'(',n('Spread','...',par(self.expr(d-1))),',)',f=TRAIL)
        if kind==11:return n('New','new ',par(a),'(',par(self.expr(d-1)),')')
        if kind==12:return n('Assignment',ident('x'),' ??= ',par(a),op='??=')
        if kind==13:return n('Array','[',n('Hole',','),par(a),',',n('Spread','...',ident('rest')),',]',f=TRAIL)
        if kind==14:return n('Object','{',n('Property',name('value'),': ',par(a)),',',n('Property',ident('item'),f=SHORT),',}',f=TRAIL)
        if kind==15:return n('Object','{',n('Property',n('ComputedKey','[',ident('k'),']'),':',par(a),f=COMPUTED),'}')
        if kind==16:return n('Arrow',params(param('q')),' => ',par(a))
        if kind==17:return n('Function','function ',params(param('v')),' ',body(ret(par(a))))
        if kind==18:return n('Template','\x60',n('TemplatePart','a\r\n',f=ESC,value='a\n'),'\x24{',a,'}',n('TemplatePart',r'\n',f=ESC,value='\n'),'\x60')
        if kind==19:return n('TaggedTemplate',ident('tag'),n('Template','\x60',n('TemplatePart',''),'\x24{',a,'}',n('TemplatePart',''),'\x60'))
        if kind==20:return n('Call',par(a),'(',Comment('/* empty */'),')')
        if kind==21:return n('Chain',n('Index',par(a),'?.[',ident('k'),']',f=COMPUTED|OPT))
        if kind==22:return n('As',par(a),' as ',tp(self.type(2)))
        if kind==23:return n('Satisfies',par(a),' satisfies ',tp(self.type(2)))
        if kind==24:return n('NonNull',par(a),'!')
        if kind==25:return n('Call',par(a),args(self.type(2)),'(',ident('arg'),')')
        arg=self.type(1);result=self.type(1)
        if self.positive and result.kind in ('Union','Intersection'):result=tp(result)
        return n('Arrow',params(param('q',arg)),ann(result),' => ',par(a))
    def program(self,i):
        gap=self.pick([' ','\t','\n','\u00a0','\u2028','\u3000','\r\n'])
        items=[Comment('#!/usr/bin/env node' if i%27==0 else '// αβ'),'\n']
        if self.ts:
            items+=[n('TypeAlias','type ',bind('Alias'),' = ',self.type(2+i%3),';'),gap]
        if self.lang=='dts':
            items+=[n('Interface','interface ',bind('Scope'),' ',n('ObjectType','{ ',n('PropertySignature',name('z'),ann(self.type(2)),';'),' }'))]
        else:
            val=par(self.expr(2+i%4))
            if i%6==1:
                head=private('k')
                decl=n('Field',head,' = ',val,';',f=PREFIX)
                method=n('Method',name('read'),params(),body(ret(n('Member',n('This','this'),'.',private('k')))))
                items+=[n('ClassDeclaration','class ',bind('Box'),' ',n('ClassBody','{ ',decl,gap,method,' }'))]
            elif i%6==2:
                line=n('If','if (',ident('ready'),') ',ret(val),' else ',n('Throw','throw ',ident('err'),';'))
                items+=[n('FunctionDeclaration','async function ',bind('run'),params(param('q')),' ',body(line),f=ASYNC)]
            elif i%6==3:items+=[n('ExpressionStatement',val,';')]
            elif i%6==4:
                items+=[n('Export','export ',variable('itemX',val))]
            else:items+=[variable('result',val)]
        items+=[gap,Comment('/*co🔎*/'),'\n']
        return n('Program',*items)
def spec(suite):
    if suite=='kind':
        from spec_kinds import all_cases
        yield from all_cases()
        return
    for lang in ['js','ts','jsx','tsx','dts']:
        for i in range(2048):
            p=Maker(lang,i,suite=="positive").program(i)
            raw,nodes,cs=render(p)
            row=(lang+'/'+str(i),raw,lang,'module',lang)
            yield row,nodes,cs
