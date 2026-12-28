"""Optional external benchmark. Run from the checkout with the matched corpus."""
import csv, json, os, random, re, statistics, subprocess, sys, tempfile, time
from pathlib import Path
import tiktoken

root=Path(sys.argv[1]).resolve()
enc=tiktoken.get_encoding('o200k_base')
rows=list(csv.reader(open('registry/std.tsv'),delimiter='\t'))
assert {r[2] for r in rows}=={str(p.relative_to(root)) for p in (root/'std').rglob('*.blood')}
def elapsed(start):return (time.perf_counter_ns()-start)/1000
def call(cmd,cwd=None):
    p=subprocess.run(cmd,cwd=cwd,stdout=subprocess.PIPE,check=False,text=True)
    assert p.returncode==0 or (cmd[0]=='rg' and p.returncode==1)
    return p.stdout.strip()
def rg(key,folder,compact=True,where=root,fast=False):
    pat=r'^(?:(?:pub|priv) )?fn (?:[\w#.]+\.)?'+re.escape(key)+r'\b'
    return call(['rg','--no-config','-n','-H','--no-heading']+(['-j1'] if fast else ['--sort','path'])+
                (['-o','--replace',''] if compact else [])+[pat,folder],where)
t=time.perf_counter_ns()
proc=subprocess.Popen(['./draw','serve'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
def warm(k):
    proc.stdin.write(k+'\n');proc.stdin.flush()
    s=proc.stdout.readline()
    assert s
    return s.strip()
assert warm('swap_remove')=='std/vec.blood:665'
startup=elapsed(t)
index={}
for r in rows:
    path=r[4]
    loc=r[2]+':'+r[3]
    assert warm(path)==loc,(path,loc)
    index.setdefault(path.split('.')[-1],[]).append(loc)
def batch(k):return ' '.join(index.get(k,[])) or '-'
cases=[('unique','swap_remove','std'),('known','swap_remove','std/vec.blood'),('multiple','get_view','std'),('missing','absent_draw_xyz','std'),('common','new','std')]
rng=random.Random(193)
result={}
for scenario,k,folder in cases:
    pattern = re.compile(rb'^(?:(?:pub|priv) )?fn (?:[\w#.]+\.)?'+k.encode()+rb'\b',re.MULTILINE)
    file=(root/'std/vec.blood')
    def known_file():
        data=file.read_bytes()
        m=pattern.search(data)
        return 'std/vec.blood:'+str(1+data.count(b'\n',0,m.start()))
    methods={'fast':lambda:rg(k,folder,fast=True),'rg':lambda:rg(k,folder),'fresh':lambda:call(['./draw','find',k]),'pipe':lambda:warm(k),'dict':lambda:batch(k)}
    if scenario=='known':
        assert known_file()==batch(k)
        methods['direct']=known_file
    output={m:f() for m,f in methods.items()}
    oracle=[l.rstrip(':') for l in output['rg'].splitlines()]
    assert sorted(output['fast'].splitlines())==sorted(output['rg'].splitlines())
    assert oracle==index.get(k,[]),(scenario,oracle,index.get(k))
    assert output['fresh']==output['pipe']
    actual=output['pipe'].replace(' +','').split() if output['pipe']!='-' else []
    assert actual==oracle[:len(actual)] and (actual==oracle or output['pipe'].endswith(' +'))
    runs={m:[] for m in methods}
    for _ in range(31):
        seq=list(methods);rng.shuffle(seq)
        for m in seq:
            t=time.perf_counter_ns();x=methods[m]();runs[m].append(elapsed(t))
            assert x==output[m]
    output['lines']=rg(k,folder,False)
    result[scenario]=dict(matches=len(oracle),returned=len(actual),tokens={m:len(enc.encode(s)) for m,s in output.items()},
        us={m:[round(statistics.median(v),2),round(sorted(v)[29],2)] for m,v in runs.items()})
    print(scenario,result[scenario],flush=True)
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'edit.blood'
    p.write_text('pub fn after_index() {}\n')
    assert rg('after_index','edit.blood',where=d)=='edit.blood:1:' and warm('after_index')=='-'
proc.stdin.close()
assert proc.wait()==0
print('startup',startup)
json.dump(dict(first_us=startup,scenarios=result),open('measurements.json','w'),indent=2)
