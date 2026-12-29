"""Construct a witness for each attainable kind absent from the random generator."""
from specimen import *
def stmt(x):return n('ExpressionStatement',x,';')
def string(x):return n('String',"'"+x+"'",value=x)
def alias(x):return n('TypeAlias','type ',bind('F'),' = ',x,';')
def empty():return n('EmptyStatement',';')
def noop():return n('Block','{}')
def examples():
    yield 'js','script',n('With','with (',ident('scope'),') ',noop())
    yield 'js','module',n('Directive',string('use strict'),';')
    yield 'js','module',n('Labelled',ident('top','Label'),': ',n('While','while (',ident('ok'),') ',
        body(n('If','if (',ident('yes'),') ',n('Continue','continue ',ident('top','Label'),';')),
             n('Break','break;'))))
    yield 'js','module',n('DoWhile','do ',body(n('Debugger','debugger;')),' while (',ident('ok'),');')
    yield 'js','module',n('Switch','switch (',ident('x'),') {',
        n('Case','case ',number('1',1),': ',n('Break','break;'),op='case'),' ',
        n('Case','default: ',empty(),op='default'),'}')
    yield 'js','module',n('Try','try ',noop(),' ',n('Catch','catch (',bind('err'),') ',noop()),' ',n('Finally','finally ',noop()))
    yield 'js','module',n('For','for (',n('Omitted'),';',n('Omitted'),';',n('Omitted'),') ',empty())
    yield 'js','module',n('ForIn','for (',ident('x'),' in ',ident('items'),') ',noop())
    yield 'js','module',n('ForOf','for (',ident('x'),' of ',ident('items'),') ',noop())
    yield 'js','module',stmt(n('Update',ident('i'),'++',op='++'))
    yield 'js','module',stmt(n('Update','--',ident('i'),op='--',f=PREFIX))
    pattern=n('ObjectPattern','{',n('BindingProperty',name('p'),': ',
        n('ArrayPattern','[',n('DefaultPattern',bind('x'),' = ',number('4',4)),', ',n('Rest','...',bind('r')),']')),'}')
    yield 'js','module',n('Variable','const ',n('VariableItem',pattern,' = ',ident('src'),f=PREFIX),';',op='const')
    yield 'js','module',n('FunctionDeclaration','function* ',bind('g'),params(),' ',
        body(stmt(n('Yield','yield* ',ident('xs'),f=GEN))),f=GEN)
    yield 'js','module',variable('asset',n('Await','await ',n('ImportCall','import(',string('m'),')'),op='await',f=PREFIX))
    yield 'js','module',variable('info',n('MetaProperty','import.',name('meta'),op='import'))
    yield 'js','module',n('Import','import ',n('ImportDefault',bind('main')),', ',n('ImportNamespace','* as ',bind('all')),' from ',string('mod'),';')
    yield 'js','module',n('Import','import {',n('ImportSpecifier',name('x'),' as ',bind('y')),'} from ',string('m'),';')
    attr=n('Attribute',name('type'),': ',string('json'))
    yield 'js','module',n('Import','import ',n('ImportDefault',bind('doc')),' from ',string('data'),' ',
        n('Attributes','with { ',attr,' }',op='with'),';')
    yield 'js','module',n('ExportDefault','export default ',number('1',1),';')
    yield 'js','module',n('ExportList','export { ',n('ExportSpecifier',name('x'),' as ',name('y')),' } from ',string('m'),';')
    yield 'js','module',n('ExportAll','export * from ',string('m'),';')
    mb=n('Method',name('m'),params(),' ',body(ret(n('Member',n('Super','super'),'.',name('x')))))
    yield 'js','module',variable('C',n('Class','class ',n('Heritage','extends ',ident('Base')),' ',
        n('ClassBody','{ ',n('StaticBlock','static ',noop()),' ',mb,' }')))
    yield 'ts','module',n('ClassDeclaration',n('Decorator','@',ident('wrap')),' class ',bind('C'),' ',
        n('Implements','implements ',n('ImplementsItem',ident('I','TypeName'))),' ',
        n('ClassBody','{ ',n('Accessor',n('Qualifier','accessor',op='accessor'),' ',name('val'),ann(ty()),';',f=SELF),' }'))
    yield 'ts','module',n('ClassDeclaration','class ',bind('C'),' ',n('ClassBody','{ ',n('Field',
        n('Qualifier','static',op='static'),' ',name('z'),' = ',number('2',2),';',f=STATIC|PREFIX),' }'))
    yield 'ts','module',n('TypeAlias','type ',bind('Id'),n('TypeParameters','<',n('TypeParameter',bind('T')),'>'),' = ',ty(),';')
    yield 'ts','module',alias(n('LiteralType',string('X')))
    yield 'ts','module',alias(n('ConstructorType','new ',params(param('t',ty())),' => ',ty('Box')))
    yield 'ts','module',alias(n('ImportType','import(',string('m'),').',ident('T','TypeName')))
    yield 'ts','module',alias(n('ConditionalType',ty('X'),' extends ',n('InferType','infer ',bind('A')),' ? ',ty('A'),' : ',ty('B')))
    yield 'ts','module',alias(n('MappedType','{ readonly [',bind('K'),' in ',n('OperatorType','keyof ',ty(),op='keyof'),']?',ann(n('IndexedType',ty(),'[',ty('K'),']')),'; }',f=READONLY|OPT))
    yield 'ts','module',alias(n('FunctionType',params(n('ThisParameter',n('This','this'),ann(ty())),param('x',ty('U'))),
        ' => ',n('PredicateType',ident('x','TypePredicateName'),' is ',ty('A'))))
    yield 'ts','module',alias(n('ObjectType','{ ',
        n('CallSignature',params(),ann(ty()),';'),' ',
        n('ConstructSignature','new ',params(),ann(ty()),';'),' ',
        n('MethodSignature',name('g'),params(),ann(ty()),';'),' ',
        n('IndexSignature','[',bind('k'),ann(n('KeywordType','string',op='string')),']',ann(ty()),';'),' }'))
    yield 'ts','module',n('Enum','enum ',bind('Color'),' { ',n('EnumMember',name('Red'),' = ',number('42',42)),' }')
    yield 'ts','module',n('Namespace','namespace ',bind('N'),' ',n('ModuleBlock','{ ',variable('c',number('0',0)),' }'),op='namespace')
    yield 'ts','module',n('ImportEquals','import ',bind('X'),' = ',n('ExternalModule','require(',string('m'),')'),';')
    yield 'ts','module',n('ExportEquals','export = ',ident('v'),';')
    yield 'dts','module',n('NamespaceExport','export as namespace ',name('Lib'),';')
    yield 'ts','module',variable('t',n('Assertion','<',ty(),'>',ident('x')))
    yield 'ts','module',variable('f',n('Instantiation',ident('id'),args(ty())))
def all_cases():
    for i,(lang,goal,item) in enumerate(examples()):
        tree=n('Program',item)
        raw,nodes,cs=render(tree)
        yield ('kind/'+str(i),raw,lang,goal,'kind'),nodes,cs
