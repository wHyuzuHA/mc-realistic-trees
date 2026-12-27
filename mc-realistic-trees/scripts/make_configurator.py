"""Build one offline HTML configurator, optionally prefilled with a valid Agent draft."""
import argparse,base64,json,pathlib,sys,re
from validate_config import check
ROOT=pathlib.Path(__file__).parents[1]; C=ROOT/'configurator'
def safejson(v):return json.dumps(v,ensure_ascii=False).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--draft',type=pathlib.Path);p.add_argument('--output',type=pathlib.Path,default=C/'index.html')
 a=p.parse_args();d=None
 if a.draft:
  d=json.loads(a.draft.read_text(encoding='utf-8'))
  if (e:=check(d)):sys.exit('\n'.join(e))
  d['status']='draft'
 previews={}
 for key in ('camphor','plane','ginkgo','weeping'):
  f=C/'previews'/(key+'.png')
  previews[key]='data:image/png;base64,'+base64.b64encode(f.read_bytes()).decode('ascii')
 for key in ('tiered','bonsai','palm'):
  f=(ROOT/'assets'/'history'/'mr-006-redwood-v1'/'preview.png' if key=='tiered' else ROOT/'assets'/'studies'/key/'run'/'preview.png')
  previews[key]='data:image/png;base64,'+base64.b64encode(f.read_bytes()).decode('ascii')
 data={'__SCHEMA__':safejson(json.loads((C/'config.schema.json').read_text())),
 '__INITIAL__':safejson(d),'__PREVIEWS__':safejson(previews),
 '__CORE__':(C/'core.js').read_text(),'__UI__':(C/'ui.js').read_text()}
 html=(C/'template.html').read_text()
 html=re.sub(r"__(?:SCHEMA|INITIAL|PREVIEWS|CORE|UI)__",lambda m:data[m.group(0)],html)
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(html,encoding='utf-8')
 print(a.output)
if __name__=='__main__': main()
