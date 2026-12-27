"""Validate V2 config using the shared JSON schema without third-party dependencies."""
import argparse,json,math,pathlib,re,sys
SCHEMA=json.loads((pathlib.Path(__file__).parents[1]/'configurator/config.schema.json').read_text())
def check(data):
 errors=[]
 def walk(v,s,p):
  matches={'null':v is None,'boolean':type(v) is bool,'number':type(v) in (int,float) and math.isfinite(v),'integer':type(v) is int,'string':type(v) is str,'array':type(v) is list,'object':type(v) is dict}
  if 'enum' in s and not any(type(v) is type(x) and v==x for x in s['enum']):errors.append(f'{p}: invalid option');return
  types=s.get('type',[]);types=[types] if isinstance(types,str) else types
  if types and not any(matches[t] for t in types):errors.append(f'{p}: invalid type');return
  if matches['number'] and not s.get('minimum',-math.inf)<=v<=s.get('maximum',math.inf):errors.append(f'{p}: out of range')
  if matches['string'] and not s.get('minLength',0)<=len(v)<=s.get('maxLength',math.inf):errors.append(f'{p}: invalid length')
  if matches['array']:
   if not s.get('minItems',0)<=len(v)<=s.get('maxItems',math.inf):errors.append(f'{p}: invalid item count')
   if s.get('uniqueItems') and len(set(json.dumps(x,sort_keys=True) for x in v))!=len(v):errors.append(f'{p}: duplicate items')
   for i,item in enumerate(v):walk(item,s['items'],f'{p}[{i}]')
  if matches['object']:
   for k in s.get('required',[]):
    if k not in v:errors.append(f'{p}.{k}: missing')
   if s.get('additionalProperties') is False:
    for k in v:
     if k not in s['properties']:errors.append(f'{p}.{k}: unknown')
   for k, r in s.get('properties',{}).items():
    if k in v:walk(v[k],r,p+'.'+k)
 walk(data,SCHEMA,'config')
 if isinstance(data,dict):
  if data.get('geometry')=='mixed' and (data.get('foliage_tone') in ('amber','gold','rust') or (data.get('foliage_tone','auto')=='auto' and data.get('season')=='autumn')):
   errors.append('mixed green geometry requires a green foliage target')
  species=data.get('species')
  if isinstance(species,str) and not species.strip(): errors.append('species cannot be blank')
  size=data.get('size_m')
  if isinstance(size,dict):
   if (data.get('architecture')=='palm' or (data.get('architecture','auto')=='auto' and species in ('枣椰树','枣椰','海枣','date palm'))) and size.get('clear_trunk') is not None and data.get('neck') is not None:
    errors.append('choose neck OR clear_trunk')
   h,c=size.get('height'),size.get('clear_trunk')
   if type(h) in (int,float) and type(c) in (int,float) and c>=h: errors.append('clear_trunk must be less than height')
 return errors
def dimensions(c):
 return [max(1,math.floor(c['size_m'][k]*c['scale']+0.5)) if c['size_m'][k] is not None else None for k in ('width','height','depth')]
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('file',type=pathlib.Path);p.add_argument('--require-confirmed',action='store_true')
 a=p.parse_args()
 try:c=json.loads(a.file.read_text(encoding='utf-8'))
 except (OSError,ValueError) as e:print('Invalid JSON:',e,file=sys.stderr);return 1
 e=check(c)
 if e:
  print('\n'.join(e),file=sys.stderr);return 1
 if a.require_confirmed and c['status']!='confirmed':
  print('Draft: user confirmation still required',file=sys.stderr);return 2
 result={'status':c['status'],'estimated_blocks_w_h_d':dimensions(c),'valid':True,
         'frozen_states':c['frozen_states'],
         'configuration_policy':'Confirmed structured fields override stale defaults and Agent-prefilled constraints; clarify only conflicting requirements explicitly added by the user.',
         'frozen_policy':'Allowed when useful; in-game stability unverified' if c['frozen_states'] else 'Disallow states that require freezing; use stable alternatives'}
 # Flag the reported stale-text pattern without silently rewriting user-entered text.
 if c['frozen_states'] and re.search(r'不使用依赖特殊冻结状态的方块|禁止冻结|不使用冻结|不用冻结',c['constraints']):
  result['warning']='Freeze toggle is true, but constraints mention a ban. Ignore if Agent-prefilled/stale; clarify only if explicitly added by the user. Do not silently disable freezing.'
 print(json.dumps(result,ensure_ascii=False))
 return 0
if __name__=='__main__':sys.exit(main())
