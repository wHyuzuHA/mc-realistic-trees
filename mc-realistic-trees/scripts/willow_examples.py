"""Rebuild public synthetic assets only. The optional baseline is an exported study set."""
from pathlib import Path
import argparse
import json
from section_examples import main as studies,call
from diagonal_examples import main as junctions
from generate import run

def main(out,baseline=None):
    if out.exists() and any(out.iterdir()):raise ValueError("choose an empty output directory")
    studies(out,baseline)
    joint=out/'joints'
    junctions(joint)
    if baseline:
        old=baseline/'joints'/'model.json'
        call('preview_tree',old,joint/'baseline.png')
        call('preview_tree',old,joint/'before.png','--close')
        for name,model in [('before',old),('after',joint/'model.json')]:
            call('preview_tree',model,joint/('seat_'+name+'.png'),'--focus','-2.6','7.4','0','4.5')
    config=json.loads((Path(__file__).resolve().parents[1]/'examples/weeping.json').read_text(encoding='utf-8'))
    for key,freeze in [('weeping',True),('weeping_stable',False)]:
        folder=out/key
        run(dict(config,frozen_states=freeze),folder)
        call('verify_tree',folder,'--require-lua')
        call('preview_tree',folder/'model.json',folder/'frame.png','--close')
        call('preview_tree',folder/'model.json',folder/'fork.png','--focus','0','10','0','11')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    parser.add_argument('--baseline',type=Path)
    args=parser.parse_args()
    main(args.output,args.baseline)
