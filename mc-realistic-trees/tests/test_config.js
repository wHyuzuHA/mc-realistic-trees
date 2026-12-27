// Test configuration logic and actual UI event handlers, with a lightweight local DOM test double.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.join(__dirname,'..'),D=path.join(root,'configurator');
const C=require(path.join(D,'core.js')),schema=JSON.parse(fs.readFileSync(path.join(D,'config.schema.json')));
let draft=C.draft('生成一棵秋季银杏，行道树，树高约 12 米，冠幅 8米，冠深7米，枝下高3米，1米=1.5格，禁止冻结。');
assert.equal(draft.species,'银杏');assert.equal(draft.season,'autumn');assert.equal(draft.scale,1.5);
assert.equal(draft.frozen_states,false);assert.deepEqual(C.dimensions(draft),[12,18,11]);assert.deepEqual(C.check(draft,schema),[]);
assert(C.check({...draft,scale:2},schema).length);assert(C.check({...draft,outputs:[]},schema).length);
assert(C.check({...draft,size_m:{...draft.size_m,clear_trunk:12}},schema).length);
let unk=C.draft('生成一棵未知树种');assert.equal(unk.species,'');assert(C.check(unk,schema).length);
let a0=C.draft('生成一棵水杉');assert.equal(a0.season,'auto');assert.equal(a0.size_m.height,null);
assert.equal(a0.foliage_tone,undefined);assert.equal(a0.bark_tone,undefined);
let a=C.draft('生成一棵黄山栾树');assert.equal(a.size_m.height,null);assert.equal(a.shape,'auto');
const prefill=process.argv[2]==='--prefill';
const html=fs.readFileSync(prefill?process.argv[3]:path.join(D,'index.html'),'utf8'),ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
assert.equal(ids.length,new Set(ids).size);
const elements={};let downloads=[],clipboard=[],scrolled=0;
class E {
 constructor(){this.value='';this.checked=false;this.style={};this.textContent='';this.children=[];this.validity={badInput:false};this.handlers={};this.files=[];}
 addEventListener(k,fn){this.handlers[k]=fn;}
 appendChild(x){this.children.push(x);}
 replaceChildren(){this.children=[];}
 removeAttribute(k){delete this[k];}
 scrollIntoView(){scrolled++;}
 click(){if(this.download)downloads.push(this.download);return this.handlers.click?.({target:this});}
 fire(k){return this.handlers[k]?.({target:this});}
}
for(const id of ids)elements[id]=new E;
elements['schema-data'].textContent=JSON.stringify(schema);elements['initial-data'].textContent='null';elements['preview-data'].textContent='{}';
let downloaded;
if(prefill){
 assert(!/<script[^>]*\bsrc=|<link[^>]*\bhref=/i.test(html));
 for(const [,id,value] of html.matchAll(/<script type="application\/json" id="([^"]+)">([\s\S]*?)<\/script>/g))
  elements[id].textContent=value;
}
const ctx={console,document:{getElementById:id=>{assert(elements[id],'unknown id '+id);return elements[id]},createElement:()=>new E(),body:new E()},navigator:{clipboard:{writeText:async s=>clipboard.push(s)}},Blob,URL:{createObjectURL:b=>{downloaded=b;return 'blob:test'},revokeObjectURL:()=>{}},setTimeout:()=>{},Math,Number,JSON,Array,Set,Object,Infinity};
ctx.window=ctx;ctx.globalThis=ctx;vm.createContext(ctx);
// Exercise the two inline scripts from the actual generated file.
const scripts=Array.from(html.matchAll(/<script>([\s\S]*?)<\/script>/g),m=>m[1]);
assert.equal(scripts.length,2);
for(const src of scripts)vm.runInContext(src,ctx);
async function handoff(){
 const e=elements, initial=JSON.parse(fs.readFileSync(process.argv[4],'utf8'));
 assert.deepEqual(JSON.parse(e['initial-data'].textContent),initial);
 assert.equal(e.species.value,initial.species);
 assert.equal(e.show_reference.checked,false);
 e.download.click();assert.equal(downloads.length,0);
 if(initial.architecture==='palm'&&initial.fronds===9){
  assert.equal(e.group_palm.style.display,'block');
  e.fronds.value='10';e.fronds.fire('input');
 }
 if(initial.architecture==='weeping')assert.equal(e.group_drop.style.display,'block');
 e.confirm.click();e.download.click();
 assert.deepEqual(downloads,['mc-tree-config-v2-confirmed.json']);
 const raw=await downloaded.text();
 assert.deepEqual(JSON.parse(raw),JSON.parse(e.jsonout.textContent));
 await e.copyprompt.click();
 assert(clipboard.at(-1).includes('--require-confirmed confirmed.json'));
 assert(clipboard.at(-1).endsWith(raw));
 e.height.value='13';e.height.fire('input');e.download.click();
 assert.equal(downloads.length,1);assert.equal(e.result.style.display,'none');
 fs.writeFileSync(process.argv[5],raw);
}
async function go(){
 const el=id=>elements[id];el('confirm').click();assert(el('status').className.includes('error'));assert.notEqual(el('result').style.display,'block');
 el('example').click();assert.equal(el('species').value,'二球悬铃木');assert.equal(el('dw').textContent,25);assert.equal(el('dh').textContent,21);
 el('scale').value='1.5';el('scale').fire('input');assert.equal(el('dw').textContent,30);
 el('confirm').click();assert.equal(el('result').style.display,'block');assert.equal(JSON.parse(el('jsonout').textContent).status,'confirmed');
 el('download').click();assert.equal(downloads.at(-1),'mc-tree-config-v2-confirmed.json');
 await el('copyprompt').click();assert(clipboard.at(-1).includes('"status": "confirmed"'));assert(scrolled>0);
 el('density').value='sparse';el('density').fire('input');assert.equal(el('result').style.display,'none');el('download').click();assert.equal(downloads.length,1);
 el('draft').click();assert.equal(downloads.at(-1),'mc-tree-config-v2-draft.json');
 el('height').value='2';el('clear_trunk').value='3';el('confirm').click();assert(el('status').className.includes('error'));
 el('goal').value='生成一棵秋季银杏，1米=1.5格，树高约12米，冠幅8米，冠深7米。';el('parse').click();assert.equal(el('species').value,'银杏');assert.equal(el('dw').textContent,12);assert.equal(el('dh').textContent,18);
 el('goal').value='生成银杏 1米=2格';el('parse').click();assert(el('status').className.includes('error'));
 el('import').files=[{size:200,text:async()=>JSON.stringify({...draft,status:'confirmed'})}];await el('import').fire('change');assert.equal(el('state').textContent,'草稿 · 未确认');assert.equal(el('species').value,'银杏');
 // Regression: user changes the freeze option even though the draft contains a stale text restriction.
 el('import').files=[{size:350,text:async()=>JSON.stringify({...draft,constraints:'不使用依赖特殊冻结状态的方块'})}];await el('import').fire('change');
 assert.equal(el('frozen_states').checked,false);
 el('frozen_states').checked=true;el('frozen_states').fire('input');assert(el('freeze_warn').textContent.includes('已允许'));
 el('confirm').click();assert.equal(JSON.parse(el('jsonout').textContent).frozen_states,true);
 await el('copyprompt').click();assert(clipboard.at(-1).includes('不得按更严格的旧限制覆盖配置'));assert(clipboard.at(-1).includes('frozen_states=true 允许'));assert(clipboard.at(-1).includes('完整 bundle'));assert(clipboard.at(-1).includes('不以 ZIP 取代独立文件'));
 el('frozen_states').checked=false;el('frozen_states').fire('input');assert(el('freeze_warn').textContent.includes('已禁止'));
 el('confirm').click();assert.equal(JSON.parse(el('jsonout').textContent).frozen_states,false);
 el('import').files=[{size:10,text:async()=>'{x'}];await el('import').fire('change');assert(el('status').className.includes('error'));
 for(const [species,k,param,num] of [['水杉','tiered','tiers',6],['迎客松','bonsai','pads',4],['枣椰','palm','fronds',11],['垂柳','weeping','drop',0.8]]){
  el('goal').value='生成'+species;el('parse').click();
  assert.equal(el('architecture').value,k);
  for(const g of ['tiered','bonsai','palm'])assert.equal(el('group_'+g).style.display,g===k?'block':'none');
  assert.equal(el('group_drop').style.display,['palm','weeping'].includes(k)?'block':'none');
  el(param).value=String(num);el(param).fire('input');el('confirm').click();
  assert.equal(JSON.parse(el('jsonout').textContent)[param],num);
  el(param).value='-1';el(param).fire('input');el('confirm').click();assert(el('status').className.includes('error'));
 }
 el('goal').value='水杉';el('parse').click();assert.equal(el('season').value,'auto');
 el('bark_tone').value='gray_brown';el('bark_tone').fire('input');
 el('foliage_tone').value='gold';el('foliage_tone').fire('input');
 el('geometry').value='mixed';el('geometry').fire('input');el('confirm').click();assert(el('status').className.includes('error'));
 el('foliage_tone').value='green';el('foliage_tone').fire('input');
 el('confirm').click();const beforeRef=el('jsonout').textContent;
 el('show_reference').checked=true;el('show_reference').fire('input');
 assert.equal(el('jsonout').textContent,beforeRef);
 assert.equal(JSON.parse(beforeRef).geometry,'mixed');assert.equal(JSON.parse(beforeRef).bark_tone,'gray_brown');assert.equal(JSON.parse(beforeRef).foliage_tone,'green');
 el('goal').value='枣椰树';el('parse').click();
 el('decorations').checked=false;el('decorations').fire('input');
 el('frozen_states').checked=true;el('frozen_states').fire('input');
 assert(el('freeze_warn').textContent.includes('滴水石锥'));assert(!el('freeze_warn').textContent.includes('垂滴叶'));
 el('frozen_states').checked=false;el('frozen_states').fire('input');
 assert(el('freeze_warn').textContent.includes('相近色栅栏'));
 console.log('PASS: core parser + schema + actual event handlers: input, dimension updates, confirmation, copy, download, invalidation, import and error checks.');
}
(prefill?handoff():go()).catch(e=>{console.error(e);process.exitCode=1});
