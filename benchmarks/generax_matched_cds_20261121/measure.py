"""Time whole commands and sample the descendant process tree on macOS."""
import ctypes
import os
import re
import signal
import subprocess
import threading
import time
from fair_compare import ENV

lib=ctypes.CDLL('/usr/lib/libproc.dylib')
lib.proc_listchildpids.argtypes=[ctypes.c_int,ctypes.c_void_p,ctypes.c_int]
lib.proc_pidinfo.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_int]

def tree_rss(root):
    more=[root];seen=set();rss=0
    while more:
        pid=more.pop()
        if pid in seen:continue
        seen.add(pid)
        kids=(ctypes.c_int*64)()
        if lib.proc_listchildpids(pid,kids,ctypes.sizeof(kids))>0:
            more.extend(p for p in kids if p>0)
        if pid==root:continue  # time wrapper
        buf=(ctypes.c_uint64*32)()
        if lib.proc_pidinfo(pid,4,0,buf,ctypes.sizeof(buf))>=16:
            rss+=buf[1]  # proc_taskinfo.pti_resident_size, after virtual size
    return rss

def command(args,folder,budget):
    args=list(map(str,args))
    start=time.monotonic()
    if budget<=0:return dict(status='timeout',wall=0.,cpu=None,rss=None), '', ''
    proc=subprocess.Popen(['/usr/bin/time','-l',*args],cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          env=ENV,start_new_session=True,text=True)
    stop=threading.Event()
    peak=[0]
    def sample():
        while not stop.is_set():
            peak[0]=max(peak[0],tree_rss(proc.pid))
            stop.wait(.04)
    thread=threading.Thread(target=sample);thread.start()
    expired=False
    try:
        out,err=proc.communicate(timeout=max(.001,budget-(time.monotonic()-start)))
    except subprocess.TimeoutExpired:
        expired=True
        try:os.killpg(proc.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        out,err=proc.communicate()
    finally:
        elapsed=time.monotonic()-start
        stop.set();thread.join()
    cpu=re.search(r'([.\d]+)\s+real\s+([.\d]+)\s+user\s+([.\d]+)\s+sys',err)
    rss=re.search(r'(\d+)\s+maximum resident set size',err)
    status='timeout' if expired or elapsed>budget else 'success' if proc.returncode==0 else 'partial' if proc.returncode==6 else 'failed'
    return dict(status=status,wall=elapsed,cpu=float(cpu[2])+float(cpu[3]) if cpu else None,
                rss=max(peak[0],int(rss[1]) if rss else 0) or None,returncode=proc.returncode),out,err
