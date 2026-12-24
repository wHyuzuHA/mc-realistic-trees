'use strict';
const C=window.TreeConfig, $=id=>document.getElementById(id);
const schema=JSON.parse($('schema-data').textContent);
const previews=JSON.parse($('preview-data').textContent);
let c=C.defaults(), confirmed=null, refNames=[], urls=[];
const scalar=['goal','species','scene','season','scale','shape','trunk','density','fragmentation','material','version','precision','seed','constraints'];
const bools=['non_full_blocks','decorations','frozen_states'];
const dims=['height','width','depth','clear_trunk'];
const outs=['schem','axiom_txt','preview'];
const all=[...scalar,...bools,...dims,...outs.map(x=>'out_'+x)];
const setstatus=(s,kind='')=>{$('status').textContent=s;$('status').className='status '+kind;};
function resetConfirmation(){confirmed=null;$('state').textContent='草稿 · 未确认';$('result').style.display='none';}
function clearPreview(){for(const u of urls)URL.revokeObjectURL(u);urls=[];$('thumbs').replaceChildren();$('refs').value='';}
function apply(d){
 c=JSON.parse(JSON.stringify(d)); c.status='draft';refNames=c.reference_files||[];clearPreview();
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
 let p=C.presetFor(c.species),src=p?.preview&&previews[p.preview];
 $('preview').style.display=src?'block':'none';
 if(src){$('preview').src=src;$('caption').textContent=p.name+' 历史资产参考 · 非实时渲染';}else{$('preview').removeAttribute('src');$('caption').textContent='暂无该树种样例。实际预览在生成后提供。';}
 $('summary').textContent='单棵 ｜ '+(c.species||'待选树种')+' ｜ '+label('scene')+' ｜ '+label('season')+'\n'+label('trunk')+' ｜ '+label('density')+' ｜ '+label('precision')+'\n输出：'+c.outputs.join(' / ');
 $('summary').style.whiteSpace='pre-line';
 $('freeze_warn').textContent=c.frozen_states?'已允许依赖冻结的特殊状态；是否使用取决于造型需求，须在游戏副本验证。':'已禁止特殊冻结状态；Agent 须采用稳定替代方块。';
}
function errors(d){let e=C.check(d,schema);for(const k of [...dims,'seed'])if($(k).validity.badInput)e.push(k+'：输入数字有误');return e;}
function requireValid(d){let e=errors(d);if(e.length){setstatus(e.slice(0,3).join('；'),'error');return false;}return true;}
function blobDownload(name,content,typ){let a=document.createElement('a');const u=URL.createObjectURL(new Blob([content],{type:typ}));a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}
function download(d){blobDownload('mc-tree-config-v2-'+d.status+'.json',JSON.stringify(d,null,2),'application/json');}
async function copy(s){try{await navigator.clipboard.writeText(s);setstatus('已复制，可以粘贴到原 Agent 对话。','success');}catch(e){const ta=document.createElement('textarea');ta.value=s;document.body.appendChild(ta);ta.select();let ok=false;try{ok=document.execCommand('copy');}catch{}if(ok){ta.remove();setstatus('已复制。','success');}else{ta.readOnly=true;ta.style.cssText='position:fixed;inset:12%;width:76%;height:76%;z-index:30;background:white;border:2px solid #287e4d';ta.focus();ta.select();ta.addEventListener('blur',()=>ta.remove(),{once:true});setstatus('浏览器未授予剪贴板权限，请手动复制选中文本。');}}}
for(const k of all)$(k).addEventListener('input',()=>{resetConfirmation();update();setstatus('草稿已修改，确认后才生效。');});
$('refs').addEventListener('change',()=>{
 const files=Array.from($('refs').files).slice(0,20);for(const u of urls)URL.revokeObjectURL(u);urls=[];$('thumbs').replaceChildren();
 refNames=[...new Set(files.map(x=>x.name))];
 for(const f of files){if(!f.type.startsWith('image/'))continue;const u=URL.createObjectURL(f);urls.push(u);const im=document.createElement('img');im.src=u;im.alt=f.name;$('thumbs').appendChild(im);}
 resetConfirmation();update();
});
$('clearrefs').addEventListener('click',()=>{refNames=[];clearPreview();resetConfirmation();update();});
$('parse').addEventListener('click',()=>{const goal=$('goal').value;const prev=refNames.slice();let d=C.draft(goal);if(d.scale<1||d.scale>1.5){setstatus('目标比例不在支持范围 1–1.5 格/米，请修改目标后重试。','error');return;}if(!d.species)d.species=$('species').value;d.reference_files=prev;apply(d);setstatus('已从描述提取关键词和尺寸。未识别的要求仍保留在初始目标中，检查推荐值后确认。');});
$('example').addEventListener('click',()=>{apply(C.draft('生成一棵成熟的夏季二球悬铃木，作为城市行道树。'));setstatus('已加载历史案例推荐配置（设计估值）。');});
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
