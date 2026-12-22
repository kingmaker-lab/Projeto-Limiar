import os,sys,time,signal,subprocess,pathlib,json
root=pathlib.Path(__file__).resolve().parent
os.chdir(root.parent)
def temp():
 return max(int(p.read_text()) for p in pathlib.Path('/sys/class/thermal').glob('thermal_zone*/temp') if (p.parent/'type').read_text().strip() in ('TCPU','x86_pkg_temp'))/1000
with open(root/'repeat.jsonl','x') as out:
 for b,order in enumerate(['0132','1203','2310','3021'],1):
  for i in order:
   case=f'{int(i):02b}'
   for attempt in range(5):
    end=time.monotonic()+90
    while temp()>79:
     if time.monotonic()>end:sys.exit('hot')
     time.sleep(1)
    p=subprocess.Popen([sys.executable,'-B','bench.py','one',*case],stdout=subprocess.PIPE,start_new_session=True)
    peak=temp()
    while p.poll() is None:
     peak=max(peak,temp())
     if peak>=85:
      os.killpg(p.pid,signal.SIGTERM);p.wait();break
     time.sleep(.1)
    print(b,case,peak,p.returncode,flush=True)
    if p.returncode==0 and peak<85:
     print(json.dumps(dict(block=b,**json.loads(p.stdout.read()))),file=out,flush=True);break
   else:sys.exit('hot')
