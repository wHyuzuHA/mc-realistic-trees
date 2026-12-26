// Shared offline draft and validation logic. No network or external dependencies.
(function(root){
const presets=[
 {name:'水杉',aliases:['水杉','metasequoia','dawn redwood'],scene:'landscape',season:'autumn',shape:'layered',architecture:'tiered'},
 {name:'迎客松',aliases:['迎客松','盆景松'],scene:'landscape',season:'summer',shape:'custom',architecture:'bonsai'},
 {name:'枣椰树',aliases:['枣椰树','枣椰','海枣','date palm'],scene:'landscape',season:'summer',shape:'custom',architecture:'palm'},
 {name:'香樟',aliases:['香樟','樟树','camphor'],scene:'street',season:'summer',size:[14.4,15.2,13.6],shape:'round',preview:'camphor'},
 {name:'二球悬铃木',aliases:['二球悬铃木','法国梧桐','法桐','悬铃木','plane tree'],scene:'street',season:'summer',size:[16.8,20,16.8],shape:'vase',preview:'plane'},
 {name:'银杏',aliases:['银杏','白果树','ginkgo'],scene:'street',season:'autumn',size:[17.6,13.6,12],shape:'layered',preview:'ginkgo'},
 {name:'黄山栾树',aliases:['黄山栾树','栾树'],scene:'street',season:'auto',shape:'auto'},
 {name:'广玉兰',aliases:['广玉兰'],scene:'street',season:'auto',shape:'auto'},
 {name:'桂花',aliases:['桂花'],scene:'landscape',season:'auto',shape:'auto'},
 {name:'鸡爪槭',aliases:['鸡爪槭','红枫'],scene:'landscape',season:'auto',shape:'auto'},
 {name:'紫薇',aliases:['紫薇'],scene:'landscape',season:'auto',shape:'auto'},
 {name:'垂柳',aliases:['垂柳','柳树'],scene:'landscape',season:'auto',shape:'weeping'}
];
const defaults=()=>({schema:'mc-realistic-trees/v2',status:'draft',goal:'',species:'',scene:'auto',season:'auto',scale:1.25,size_m:{height:null,width:null,depth:null,clear_trunk:null},shape:'auto',trunk:'simple',density:'moderate',fragmentation:'natural',material:'all_blocks',non_full_blocks:true,decorations:true,frozen_states:true,version:'Java 1.21.11 + Axiom',precision:'standard',seed:null,outputs:['schem','axiom_txt','preview'],reference_files:[],constraints:''});
const presetFor=s=>presets.find(p=>p.aliases.some(a=>s.toLowerCase()===a.toLowerCase()));
function draft(goal,speciesOverride=''){
 let c=defaults(); c.goal=goal.trim().slice(0,2000);
 let p=speciesOverride?presetFor(speciesOverride):presets.find(p=>p.aliases.some(a=>goal.toLowerCase().includes(a.toLowerCase())));
 c.species=speciesOverride||(p?.name||'');
 if(p){if(p.architecture)c.architecture=p.architecture;c.scene=p.scene;c.season=p.season;c.shape=p.shape;if(p.size)[c.size_m.height,c.size_m.width,c.size_m.depth]=p.size;}
 if(/行道树|道路树|街道树/.test(goal))c.scene='street';
 else if(/景观树|公园|庭院/.test(goal))c.scene='landscape';
 for (const [pat,v] of [[/春季|春天/,'spring'],[/夏季|夏天/,'summer'],[/秋季|秋天|金秋/,'autumn'],[/冬季|冬天/,'winter']])if(pat.test(goal))c.season=v;
 const dims=[['clear_trunk',/(?:枝下高|净空)\s*(?:约|为|是|[:：])?\s*(\d+(?:\.\d+)?)\s*(?:米|m\b)/i],['height',/(?:树高|高度|(?:^|[，,。；; ])高)\s*(?:约|为|是|[:：])?\s*(\d+(?:\.\d+)?)\s*(?:米|m\b)/i],['width',/(?:冠幅|冠宽|宽度)\s*(?:约|为|是|[:：])?\s*(\d+(?:\.\d+)?)\s*(?:米|m\b)/i],['depth',/(?:冠深|进深)\s*(?:约|为|是|[:：])?\s*(\d+(?:\.\d+)?)\s*(?:米|m\b)/i]];
 for(const [k,re] of dims){const m=goal.match(re);if(m)c.size_m[k]=Number(m[1]);}
 let scale=goal.match(/1\s*(?:米|m)\s*(?:=|＝|对应|约等于|转为)\s*(\d+(?:\.\d+)?)\s*格/i)||goal.match(/(\d+(?:\.\d+)?)\s*格\s*[/／]\s*米/);
 if(scale)c.scale=Number(scale[1]);
 if(/疏朗|稀疏|透空/.test(goal))c.density='sparse';
 if(/丰茂|茂盛/.test(goal))c.density='lush';
 if(/高精度|精细/.test(goal))c.precision='fine';
 if(/禁止冻结|不用冻结|不使用冻结/.test(goal))c.frozen_states=false;
 // Keep original goal for context; confirmed fields override superseded values. Do not duplicate options in constraints.
 return c;
}
function check(c,schema){
 const errors=[];
 function walk(v,s,p){
  if(s.enum&&!s.enum.some(x=>x===v)){errors.push(p+'：不支持的选项');return;}
  const typ=v===null?'null':Array.isArray(v)?'array':typeof v;
  const types=Array.isArray(s.type)?s.type:[s.type];
  if(s.type&&!types.includes(typ)&&!(types.includes('integer')&&typ==='number'&&Number.isInteger(v))){errors.push(p+'：类型错误');return;}
  if(typ==='number'&&(!Number.isFinite(v)||(s.minimum!==undefined&&v<s.minimum)||(s.maximum!==undefined&&v>s.maximum)))errors.push(p+'：超出范围');
  if(typ==='string'&&((s.minLength!==undefined&&v.length<s.minLength)||(s.maxLength!==undefined&&v.length>s.maxLength)))errors.push(p+'：长度不合法');
  if(typ==='array'){if(v.length<(s.minItems||0)||v.length>(s.maxItems??Infinity))errors.push(p+'：数量不合法');if(s.uniqueItems&&new Set(v).size!==v.length)errors.push(p+'：重复');v.forEach((x,i)=>walk(x,s.items,p+'['+i+']'));}
  if(typ==='object'&&v){for(const k of s.required||[])if(!Object.prototype.hasOwnProperty.call(v,k))errors.push(p+'.'+k+'：缺少字段');if(s.additionalProperties===false)for(const k of Object.keys(v))if(!Object.prototype.hasOwnProperty.call(s.properties||{},k))errors.push(p+'.'+k+'：未知字段');for(const[k,rule]of Object.entries(s.properties||{}))if(Object.prototype.hasOwnProperty.call(v,k))walk(v[k],rule,p+'.'+k);}
 }
 walk(c,schema,'配置');
 if(c?.size_m?.height!==null&&c?.size_m?.clear_trunk!==null&&typeof c?.size_m?.clear_trunk==='number'&&typeof c?.size_m?.height==='number'&&c.size_m.clear_trunk>=c.size_m.height)errors.push('枝下高必须小于树高');
 if(typeof c?.species==='string'&&!c.species.trim())errors.push('请输入树种');
 if(c?.neck!=null&&c?.size_m?.clear_trunk!=null&&(c.architecture==='palm'||((!c.architecture||c.architecture==='auto')&&typeof c.species==='string'&&presetFor(c.species)?.architecture==='palm')))errors.push('请在冠颈比例和枝下高之间任选一项');
 return errors;
}
const dimensions=c=>['width','height','depth'].map(k=>Number.isFinite(c.size_m[k])?Math.max(1,Math.round(c.size_m[k]*c.scale)):null);
const prompt=c=>'使用 MC 现实树库 Skill V2.1.0；三类专用构造用 generate.py，其他类型按树种建模；请按下面已经确认的配置制作一棵树。最新明确要求及确认字段优先于历史默认值、初始目标中已调整的值、Agent 自动补充的 constraints。constraints 只补充字段未覆盖的要求；不得按更严格的旧限制覆盖配置。若确为用户亲自提出的冲突补充要求，仅澄清该项。frozen_states=true 允许依赖冻结的材料，false 才禁用；特殊状态须实测。null 或 auto 表示授权模型按真实资料合理选择，不是零。不要自动批量生成。若参考文件名已列出，请读取本对话中的对应实际附件；缺失时不要假称已读。\n\n'+JSON.stringify(c,null,2);
const api={presets,presetFor,defaults,draft,check,dimensions,prompt};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.TreeConfig=api;
})(typeof globalThis!=='undefined'?globalThis:this);
