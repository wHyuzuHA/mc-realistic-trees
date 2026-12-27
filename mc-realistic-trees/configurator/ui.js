'use strict';
const C=window.TreeConfig, $=id=>document.getElementById(id);
const schema=JSON.parse($('schema-data').textContent);
const previews=JSON.parse($('preview-data').textContent);
let c=C.defaults(), confirmed=null, refNames=[], urls=[];
const scalar=['goal','species','scene','season','scale','shape','trunk','density','fragmentation','material','version','precision','seed','constraints'];
const bools=['non_full_blocks','decorations','frozen_states'];
const dims=['height','width','depth','clear_trunk'];
const outs=['schem','axiom_txt','preview'];
const choices=["architecture", "region", "cultivation", "maturity", "view", "geometry", "bark_tone", "foliage_tone"], nums=["diameter_m","bias", "taper", "voids", "tiers", "twist", "lift", "reach", "bend", "pads", "thickness", "fronds", "neck", "peak", "drop"], locks=["skeleton", "canopy", "detail"];
const groups={"common": ["region", "cultivation", "maturity", "view", "bias", "taper", "voids", "geometry"], "tiered": ["tiers", "twist", "lift"], "bonsai": ["reach", "bend", "pads", "thickness"], "palm": ["fronds", "neck", "peak", "drop"]};
const all=[...choices,...nums,...locks.map(k=>'lock_'+k),...scalar,...bools,...dims,...outs.map(x=>'out_'+x)];
const setstatus=(s,kind='')=>{$('status').textContent=s;$('status').className='status '+kind;};
function resetConfirmation(){confirmed=null;$('state').textContent='草稿 · 未确认';$('result').style.display='none';}
function clearPreview(){for(const u of urls)URL.revokeObjectURL(u);urls=[];$('thumbs').replaceChildren();$('refs').value='';}
function apply(d){
 c=JSON.parse(JSON.stringify(d)); c.status='draft';$('show_reference').checked=false;refNames=c.reference_files||[];clearPreview();
 for(const k of choices)$(k).value=c[k]??(k==='region'?'':'auto');
 for(const k of nums)$(k).value=c[k]??'';
 for(const k of locks)$('lock_'+k).checked=(c.locks||[]).includes(k);
 for(const k of scalar)$(k).value=c[k]??'';
 // Allow a valid non-step scale imported from Agent. UI slider supports hundredths.
 if(Number(c.scale)!==Number($('scale').value)){$('scale').step='any';$('scale').value=c.scale;}
 for(const k of bools)$(k).checked=c[k];
 for(const k of dims)$(k).value=c.size_m[k]??'';
 for(const k of outs)$('out_'+k).checked=c.outputs.includes(k);
 resetConfirmation(); update();
}
function read(){
 let d=C.defaults();
 for(const k of choices)if($(k).value)d[k]=$(k).value;
 for(const k of nums)if($(k).value!=='')d[k]=Number($(k).value);
 d.locks=locks.filter(k=>$('lock_'+k).checked);
 for(const k of scalar){const v=$(k).value;d[k]=k==='scale'?Number(v):k==='seed'?(v===''?null:Number(v)):v;}
 for(const k of bools)d[k]=$(k).checked;
 for(const k of dims)d.size_m[k]=$(k).value===''?null:Number($(k).value);
 d.outputs=outs.filter(k=>$('out_'+k).checked);
 d.reference_files=refNames.slice(); return d;
}
function label(id){let e=$(id);return e.selectedOptions?.[0]?.textContent||e.value;}
function update(){
 c=read();$('scaleVal').textContent=c.scale.toFixed(2).replace(/0$/,'')+' 格';
 const [w,h,d]=C.dimensions(c);$('dw').textContent=w??'自动';$('dh').textContent=h??'自动';$('dd').textContent=d??'自动';
 $('filenames').textContent=refNames.length?refNames.join(' · '):'未添加参考图片';
 const route=c.architecture==='auto'?(C.presetFor(c.species.trim())?.architecture??(c.shape==='weeping'?'weeping':undefined)):c.architecture;
 for(const k of ['tiered','bonsai','palm'])$('group_'+k).style.display=k===route?'block':'none';
 $('group_drop').style.display=['weeping','palm'].includes(route)?'block':'none';
 $('route').textContent=(['tiered','bonsai','palm','weeping'].includes(route)?'专用构造 · '+({tiered:'直立层冠',bonsai:'盆景展枝',palm:'放射叶轴',weeping:'拱枝下垂'})[route]:'按树种交给 Agent 建模')+' · TXT 默认保护已有方块'+(c.locks.length?' · 需旧模型':'');
 if(c.geometry==='mixed')$('route').textContent+=' · 绿色目标；允许全方块与非整格时混合薄片/活板门，否则仅近色叶材。';
 let p=C.presetFor(c.species),src=$('show_reference').checked?(previews[route]||(p?.preview&&previews[p.preview])):null;
 if(route==='palm'&&c.neck!=null&&c.size_m.clear_trunk!=null)$('route').textContent+=' · 冠颈比例与枝下高请二选一';
 $('preview').style.display=src?'block':'none';
 if(src){$('preview').src=src;$('caption').textContent=(route==='weeping'?'垂枝合成样例（允许冻结）':previews[route]?'同构造合成样例':p.name)+' 参考 · 非实时渲染';}else{$('preview').removeAttribute('src');$('caption').textContent='历史参考默认隐藏；实际预览在生成后提供。';}
 $('summary').textContent='单棵 ｜ '+(c.species||'待选树种')+' ｜ '+label('scene')+' ｜ '+label('season')+'\n'+label('trunk')+' ｜ '+label('density')+' ｜ '+label('precision')+'\n输出：'+c.outputs.join(' / ');
 $('summary').style.whiteSpace='pre-line';
 $('freeze_warn').textContent=c.frozen_states?'已允许依赖冻结的特殊状态；依赖项见模型 risks，须副本验证。':'已禁止特殊冻结状态；Agent 须采用稳定替代方块。';
 if(route==='weeping'){
  $('freeze_warn').textContent+=c.non_full_blocks&&c.frozen_states?
   (['foliage','mixed'].includes(c.geometry)?' 持久叶冠，细枝接头仍可能依赖冻结。':' 细叶束使用竹、垂滴叶和细茎，部分墙栅需要冻结。'):' 使用持久树叶和常规接头。';
 }
 if(route==='palm'&&c.non_full_blocks){
  $('freeze_warn').textContent+=c.frozen_states?' 主干的滴水石锥需要冻结，关闭装饰也会保留。':' 主干使用相近色栅栏，保留堆肥桶冠颈。';
 }
 if(['tiered','bonsai','palm'].includes(route)&&c.frozen_states&&c.non_full_blocks&&c.decorations){
  $('freeze_warn').textContent+=' 可能使用'+({tiered:c.season==='autumn'||c.season==='auto'?'蜡烛':'蕨',bonsai:'蕨',palm:'倾斜垂滴叶'})[route]?.toString()+'。';
 }
}
function errors(d){let e=C.check(d,schema);for(const k of [...dims,...nums,'seed'])if($(k).validity.badInput)e.push(k+'：输入数字有误');return e;}
function requireValid(d){let e=errors(d);if(e.length){setstatus(e.slice(0,3).join('；'),'error');return false;}return true;}
function blobDownload(name,content,typ){let a=document.createElement('a');const u=URL.createObjectURL(new Blob([content],{type:typ}));a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}
function download(d){blobDownload('mc-tree-config-v2-'+d.status+'.json',JSON.stringify(d,null,2),'application/json');}
async function copy(s){try{await navigator.clipboard.writeText(s);setstatus('已复制，可以粘贴到原 Agent 对话。','success');}catch(e){const ta=document.createElement('textarea');ta.value=s;document.body.appendChild(ta);ta.select();let ok=false;try{ok=document.execCommand('copy');}catch{}if(ok){ta.remove();setstatus('已复制。','success');}else{ta.readOnly=true;ta.style.cssText='position:fixed;inset:12%;width:76%;height:76%;z-index:30;background:white;border:2px solid #287e4d';ta.focus();ta.select();ta.addEventListener('blur',()=>ta.remove(),{once:true});setstatus('浏览器未授予剪贴板权限，请手动复制选中文本。');}}}
$('show_reference').addEventListener('input',update);
for(const k of all)$(k).addEventListener('input',()=>{resetConfirmation();update();setstatus('草稿已修改，确认后才生效。');});
$('refs').addEventListener('change',()=>{
 const files=Array.from($('refs').files).slice(0,20);for(const u of urls)URL.revokeObjectURL(u);urls=[];$('thumbs').replaceChildren();
 refNames=[...new Set(files.map(x=>x.name))];
 for(const f of files){if(!f.type.startsWith('image/'))continue;const u=URL.createObjectURL(f);urls.push(u);const im=document.createElement('img');im.src=u;im.alt=f.name;$('thumbs').appendChild(im);}
 resetConfirmation();update();
});
$('clearrefs').addEventListener('click',()=>{refNames=[];clearPreview();resetConfirmation();update();});
$('parse').addEventListener('click',()=>{const goal=$('goal').value;const prev=refNames.slice();let d=C.draft(goal);if(d.scale<1||d.scale>1.5){setstatus('目标比例不在支持范围 1–1.5 格/米，请修改目标后重试。','error');return;}if(!d.species)d.species=$('species').value;d.reference_files=prev;apply(d);setstatus('已从描述提取关键词和尺寸。未识别的要求仍保留在初始目标中，检查推荐值后确认。');});
$('example').addEventListener('click',()=>{let d=C.draft('生成一棵成熟的夏季二球悬铃木，作为城市行道树。');[d.size_m.height,d.size_m.width,d.size_m.depth]=[16.8,20,16.8];apply(d);$('show_reference').checked=true;update();setstatus('已主动加载历史示例（设计估值），不影响新目标默认值。');});
$('reset').addEventListener('click',()=>{const g=$('goal').value,sp=$('species').value,refs=refNames.slice();let d=C.draft(g,sp);if(d.scale<1||d.scale>1.5){setstatus('目标比例不在支持范围 1–1.5 格/米，请修改目标后重试。','error');return;}d.reference_files=refs;apply(d);setstatus('已恢复推荐值，请检查。');});
$('import').addEventListener('change',async()=>{const f=$('import').files[0];if(!f)return;try{if(f.size>1000000)throw new Error('JSON 文件过大');const d=JSON.parse(await f.text());const e=C.check(d,schema);if(e.length)throw new Error(e.slice(0,3).join('；'));apply(d);setstatus('已导入配置，需重新确认后交接。','success');}catch(e){setstatus('导入失败：'+e.message,'error');}finally{$('import').value='';}});
$('draft').addEventListener('click',()=>{const d=read();if(requireValid(d)){download(d);setstatus('已下载草稿 JSON，尚未确认生成。');}});
$('confirm').addEventListener('click',()=>{const d=read();if(!requireValid(d))return;d.status='confirmed';confirmed=d;$('state').textContent='已确认 · 等待交给 Agent';$('jsonout').textContent=JSON.stringify(d,null,2);$('result').style.display='block';setstatus('已确认。请下载 JSON 或复制提示词，并发送到原 Agent 对话。','success');$('result').scrollIntoView({behavior:'smooth',block:'nearest'});});
$('download').addEventListener('click',()=>{if(confirmed)download(confirmed);});
$('copyjson').addEventListener('click',()=>{if(confirmed)copy(JSON.stringify(confirmed,null,2));});
$('copyprompt').addEventListener('click',()=>{if(confirmed)copy(C.prompt(confirmed));});
for(const p of C.presets){let o=document.createElement('option');o.value=p.name;$('speciesList').appendChild(o);}
let initial=JSON.parse($('initial-data').textContent);
if(initial&&C.check(initial,schema).length===0)apply(initial);else apply(C.defaults());
