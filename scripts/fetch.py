"""Download pinned Unicode tables for regeneration."""
import hashlib, os, subprocess
from pathlib import Path
W=Path(os.environ['W'])
def sha(p):
    with p.open('rb') as fp: return hashlib.file_digest(fp,'sha256').hexdigest()
def get(key,url,want=None):
    dst=W/'downloads'/key
    if not dst.exists():
        tmp=dst.with_name(dst.name+'.part')
        subprocess.run(['curl','--proto','=https','--proto-redir','=https','--max-time','420','--retry','5','-fLSs',url,'-o',str(tmp)],check=True)
        assert tmp.stat().st_size<450<<20
        tmp.rename(dst)
    if want: assert sha(dst)==want,(key,sha(dst))
    return dst
