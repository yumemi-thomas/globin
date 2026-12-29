"""A live request/response client and deterministic incremental CLI replays."""
from pathlib import Path
import collections as co,subprocess as sp,tempfile,sys,select,json,os
W=Path(os.environ['W'])
assert __debug__
CLI=W/'bin'/'globin'
def line(a,b,s,ascii=False,eol=b'\n'):
    return json.dumps(dict(start=a,end=b,text=s),ensure_ascii=ascii,separators=(',',':')).encode()+eol
def packet(p):
    assert select.select([p.stdout],[],[],10)[0], 'no immediate reply'
    v=p.stdout.readline()
    assert v and v.endswith(b'\n'),(p.poll(),v[:100])
    return json.loads(v)
def live():
    proc=sp.Popen([CLI,'--lang','ts','--edits','--attach','--check'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,bufsize=0)
    try:
        init=packet(proc);assert init['revision']==0 and init['update']['kind']=='Initial' and init['bytes']==0
        text='let x: string = "🕊";'
        change=line(0,0,text,eol=b'\r\n')
        pad=change.index('🕊'.encode())+2
        proc.stdin.write(change[:pad])
        assert not select.select([proc.stdout],[],[],.025)[0]
        proc.stdin.write(change[pad:])
        got=packet(proc);assert got['revision']==1 and got['bytes']==len(text.encode())and not got['diagnostics']
        pos=text.index('"')
        proc.stdin.write(line(pos,len(text.encode())-1,''))
        got=packet(proc);assert got['revision']==2 and got['diagnostics']
        proc.stdin.write(line(pos,pos,'"z"',True,b''))
        proc.stdin.close()
        got=packet(proc);assert got['revision']==3 and not got['diagnostics']
        assert proc.wait(timeout=5)==0 and not proc.stderr.read()
    finally:
        if proc.poll()is None:proc.kill()
        proc.wait()
def drive(folder,name,initial,edits,*opts):
    src=folder/name
    ver=[initial.encode()]
    changes=[]
    for i,(left,right,repl) in enumerate(edits):
        a=ver[-1]
        start=a.index(left.encode())if isinstance(left,str)else left
        end=start+len(right.encode()) if isinstance(right,str) else right
        assert start<=end<=len(a)
        cur=a[:start]+repl.encode()+a[end:];cur.decode()
        changes.append(line(start,end,repl,i%2==0,eol=b'\r\n' if i%3==0 else b'\n'));ver.append(cur)
    src.write_bytes(ver[0])
    names=[]
    for i,b in enumerate(ver):
        dest=folder/(str(i)+'-'+name)
        dest.write_bytes(b);names.append(dest)
    def execute(args,stdin):
        p=sp.run([CLI,'--json',*opts,*args],input=stdin,capture_output=True,timeout=45)
        assert p.returncode in (0,1)and not p.stderr,(p.returncode,p.stderr[:150])
        return p.returncode,[json.loads(x) for x in p.stdout.split(b'\n')if x]
    rc,records=execute(['--edits',src],b''.join(changes))
    _,expect=execute(names,b'')
    assert rc==int(bool(expect[-1]['diagnostics'])or expect[-1]['stopped'])
    counts=co.Counter()
    previous=0
    for i,(a,b)in enumerate(zip(records,expect,strict=True)):
        assert a.pop('path')==str(src)and b.pop('path')==str(names[i])
        assert a.pop('revision')==i
        update=a.pop('update');k=update['kind']
        counts[k]+=1
        assert a==b,(name,i,update,[x for x in a if a[x]!=b.get(x)])
        if k=='Splice':
            assert 0<=update['start']<=update['end']<=a['bytes']
            assert previous-update['removed']+update['inserted']==a['nodeCount']
            assert 0<=update['repaired']<=a['nodeCount']
        previous=a['nodeCount']
    print(name,*opts,len(records),dict(counts),flush=True)
    return counts
def reject(folder):
    src=folder/'utf.js';src.write_text('"🐟";')
    def check(payload,*file,n=1):
        p=sp.run([CLI,'--edits',*file],input=payload,capture_output=True,timeout=5)
        assert p.returncode==2 and p.stderr and len(p.stdout.splitlines())==n,(file,payload[:128],p.returncode,p.stderr[:100])
    for msg in [b'',b'null',b'[]',b'{}',b'{',b'{"start":0,"start":0,"end":1,"text":""}',b'{"start":0,"end":0,"text":"","old":true}',
                b'{"st\\u0061rt":0,"start":0,"end":1,"text":""}',b'{"start":0,"end":0,"text":"\\ud800"}' ,b'{"start":0,"end":0}',b'\xff',
                b'{"start":0,"end":0,"text":"\xff"}',line(2,3,''),line(-1,0,''),line(0,99,''),
                line(5,1,''),line(1,2,''),line(0,4294967296,''),line(1,5,'\udfff',True),
                b'{"start":0,"end":0,"text":[]}',line(1,1,'a',False,b'')+b'!']:
        check(msg.rstrip(b'\n')+b'\n',src)
    escaped=json.dumps({'text':'🐟','end':5,'start':1}).replace('text','t'+chr(92)+'u0065xt').encode()+b'\n'
    ok=sp.run([CLI,'--edits',src],input=escaped,capture_output=True,timeout=5)
    assert ok.returncode==0 and not ok.stderr
    check(line(0,0,'foo')+b'!!!',src,n=2)
    check(b'',src,src,n=0)
    src.write_bytes(b'\xff');check(b'',src,n=0)
if __name__=='__main__':
    live()
    with tempfile.TemporaryDirectory(dir=W/'tmp') as tmp:
        folder=Path(tmp)
        reject(folder)
        src="function App(){\n"+''.join(f'  const x{i} = <b id="v{i}">text {i} 🌍</b>; // n{i}\n' for i in range(61))+'  return x1;\n}\n'
        edits=[('v23','v23','&amp;long'),('text 33','text 33','{1+2}'),('x12','x12','x13'),('x13','x13','x12'),
            ('{1+2}','{1+2}','{'),('{\u0020🌍','{','{42}'),('return','','/* hi */ '),('return','return','return'),
            ('text 44','text 44','\r\n文\n\tΔ'),('x19','x19','x19extra'),('x19extra','x19extra','x19'),
            ('x26','x26',''),(' = <b id="v26"','','x26'),('x26','x26',''),(' = <b id="v26"','','x26')]
        for opts in [(),('--check','--attach')]:
            c=drive(folder,'app.tsx',src,edits,*opts)
            assert c['Splice']>=4 and c['PriorErrors']>=1
        drive(folder,'script.cjs','return 1;',[(7,8,'9'),(7,8,'')],'--check')
        drive(folder,'nested.js','('*8192+'a'+')'*8192,[(8192,8193,'b')],'--check')
        drive(folder,'large.ts','let doc:string = "";',[(18,18,'界'*50000),(18,150018,chr(92)+'uD800')],'--check')
        drive(folder,'unfinished.jsx','<a/>',[(2,3,'')],'--check')
    print('live framing, recovery and full tree equality passed')
