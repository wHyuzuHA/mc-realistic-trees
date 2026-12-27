"""Real Java compiler integration. Run with a trusted local jar pair and example pack."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import re
import tempfile
from test_compiler import ROOT,SPARSE_COUNT,sparse,stripes,export,cells
from axiom_txt import check_source

AXIOM_SHA512='eb8a4a46ca780d3b6e8abec41000c2fedade637e1fbcc4d0355d53c5b60136e4a71ef5826516ce6f72dc1cd03c0d5d6d20c2938c12d44754955336ecbde32b0b'
LANG_SHA256='d919d904486c037f8d193412da0c92e22a9fa24230b9d67a57855c5c31c7e94e'

def compare_old(folder,old):
    """Read the original direct calls without loading the faulty script."""
    for file in old.iterdir():
        if file.suffix in ('.json','.schem','.png'):
            assert file.read_bytes()==(folder/file.name).read_bytes(),file.name
    model=json.loads((old/'model.json').read_text(encoding='utf-8'))
    (file,)=old.glob('*Axiom.txt')
    trace=[]
    for line in file.read_text(encoding='utf-8').splitlines():
        if not line.startswith(('put(','run(')):continue
        values=list(map(int,re.findall(r'-?\d+',line)))
        if len(values)==4:values.insert(0,values[0])
        x0,x1,y,z,idx=values
        trace.extend(((x,y,z),model['palette'][idx]) for x in range(x0,x1+1))
    return trace

def run(args):
    if not __debug__:raise RuntimeError('verification requires Python without -O')
    if hashlib.sha512(args.axiom.read_bytes()).hexdigest()!=AXIOM_SHA512:
        raise ValueError('Expected Axiom 6.2.1 / MC 1.21.11, Modrinth version PpbNPPKF')
    if hashlib.sha256(args.lang.read_bytes()).hexdigest()!=LANG_SHA256:
        raise ValueError('Expected commons-lang3-3.12.0.jar')
    cp=os.pathsep.join(str(p.resolve()) for p in (args.axiom,args.lang))
    directories=sorted(p.parent for p in args.examples.glob('*/model.json'))
    assert {p.name for p in directories}=={'weeping','weeping_stable','spread','pendant','tiered','palm','bonsai','joints'}
    with tempfile.TemporaryDirectory() as temp:
        for name,m in [('discrete',sparse(SPARSE_COUNT)),('long-run',stripes())]:
            q=Path(temp)/name
            export(m,q)
            directories.append(q)
        scripts=[]
        for q in directories:
            (file,)=q.glob('*Axiom.txt')
            m=json.loads((q/'model.json').read_text(encoding='utf-8'))
            check_source(file.read_text(encoding='utf-8'),m,cells(m))
            scripts.append(file)
        # Only execute the verified template. No network or world access.
        helper=ROOT/'tests/AxiomBudget.java'
        if args.runtime:
            # A standalone target JRE may lack the Java source launcher.
            subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-source','21','-target','21',
                            '-d',temp,'-cp',cp,helper],check=True)
            cmd=[args.runtime,'-cp',temp+os.pathsep+cp,'AxiomBudget']
        else:
            cmd=['java','-cp',cp,helper]
        result=subprocess.run([*cmd,'--trace',*scripts],check=True,stdout=subprocess.PIPE,encoding='utf-8')
        lines=iter(result.stdout.splitlines())
        for folder in directories:
            m=json.loads((folder/'model.json').read_text(encoding='utf-8'))
            expected=cells(m)
            wood={tuple(r) for r in m['wood']}
            order=sorted(expected,key=lambda p:(p not in wood,expected[p],p[1],p[2],p[0]))
            if args.baseline and folder.name in {p.name for p in directories[:8]}:
                assert compare_old(folder,args.baseline/folder.name)==[(p,expected[p]) for p in order]
            report=next(lines)
            assert report.startswith('MEASURE '+folder.name+' '),report
            for p in order:
                row=next(lines)
                assert row==','.join(map(str,p))+' '+expected[p], (folder.name,p,expected[p],row)
            loaded=next(lines)
            assert loaded=='LOADED writes='+str(len(expected)),loaded
            print(report,loaded,'trace OK')
        assert next(lines,None) is None

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for label in ('axiom','lang','examples'):ap.add_argument(label,type=Path)
    ap.add_argument('--runtime',type=Path,help='optional target Java 21 executable (build helper on PATH JDK)')
    ap.add_argument('--baseline',type=Path,help='optional original willow-final examples for byte and order checks')
    run(ap.parse_args())
