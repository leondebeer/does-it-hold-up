'use strict';
const $=s=>document.getElementById(s), papers=JSON.parse($('data').textContent), ids=Object.keys(papers);
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const as=(n,d=2)=>Number(n).toFixed(d).replace('-','−'),pp=n=>(Number(n)>0?'+':'')+as(n),dec=(n,d=3)=>as(n,d).replace(/^0\./,'.'),pval=n=>+n<.0001?'&lt;.0001':dec(n,4),range=(l,h)=>'['+as(l)+', '+as(h)+']';
const contract=JSON.parse($('contract').textContent),storeKey=contract.version;
const connected=location.protocol==='http:'&&location.hostname==='127.0.0.1';
const logged=x=>x.impact==='label'&&x.autoLog===true;
const withheld=(x,r)=>!!x.history?.withheld||[r,x.history?.response].some(a=>
 ['issue','vote'].some(k=>['Disagree','Suggest'].includes(a?.[k])));
const informational=x=>x.impact==='holds'||logged(x);
const inErrata=x=>['none','label'].includes(x.impact)&&!x.keep&&x.edit;
const allRs=x=>[...x.dims].sort((a,b)=>a-b).map(i=>'R'+i).join(' ');
const kindOf=x=>x.correction?.kind||'text';
const typeName=x=>({text:'Text correction',label:'Label correction',table:'Updated table',figure:'Updated figure',analysis:'Reanalysis'})[kindOf(x)];
const correctionTitle=x=>({text:'Proposed text for the errata',label:'Proposed label correction',table:'Proposed table correction',figure:'Proposed figure correction',analysis:'Proposed reanalysis'})[kindOf(x)];
const correctionAsk=x=>({
 text:'Do you agree with this wording for the informal errata?',
 label:'Would you use the corrected label or caption?',
 table:'Would you use the revised table in the replication package?',
 figure:'Would you use the revised figure in the replication package?',
 analysis:'Would you include this analysis in the replication package?'
})[kindOf(x)];
const pendingWork=x=>x.correction?.state==='pending';
const workSummary=x=>x.correction?.state?(pendingWork(x)?'Awaiting analysis':x.correction.state==='reconstruction'?'Reconstruction':'Result')+' — '+x.correction.summary:'';
const decisions=id=>papers[id].order.filter(k=>!informational(papers[id].cards[k])).length;
const total=ids.reduce((s,i)=>s+decisions(i),0),ncMain=ids.reduce((s,i)=>s+Object.keys(papers[i].claims).length,0);
const plural=(n,w)=>n+' '+w+(n===1?'':'s');
const dims=['All items','Reproducibility','Robustness','Rigor of inference'];
const impactLabel={substantial:'Major issue',none:'Minor issue',label:'Labeling error',holds:'Holds up'};
const impacts=Object.keys(impactLabel);
let images, storage=true, blocked=false, pending=null, exportName='', pid,D,cards,order,prior,checks,sources,subjects,seeds,state,current,home=true;
let book,revision=0,active=false,dirty=false,conflict=false,copyAll=false;
const panels=()=>D.panels?globalThis.evidencePanels:null;
function initial(){
 const base={version:storeKey,paper:ids[0],papers:{}};
 for(const id of ids){
   const d=papers[id];
   base.papers[id]={version:d.key,last:d.order[0],answers:JSON.parse(JSON.stringify(d.seeds)),
      dim:0,subject:'',impact:'',group:'subject',notes:Object.fromEntries(Object.keys(d.claims).map(c=>[c,'']))};
 }
 return base
}
function restore(obj){
 const fresh=initial();
 if(obj.version!==storeKey||!ids.includes(obj.paper)||Object.keys(obj.papers).length!==ids.length)throw Error('Wrong review');
 fresh.paper=obj.paper;
 for(const p of ids){
   const d=papers[p],v=obj.papers[p],dest=fresh.papers[p];
   if(!v||v.version!==d.key||!d.order.includes(v.last)||![0,1,2,3].includes(v.dim)||
       !['',...d.subjects].includes(v.subject)||!['subject','primary','impact'].includes(v.group)||
       ('impact' in v&&!['',...impacts].includes(v.impact)))throw Error('Invalid paper');
   dest.last=v.last;dest.dim=v.dim;dest.subject=v.subject;dest.group=v.group;dest.impact=v.impact||'';
   if(!v.notes||typeof v.notes!=='object'||Array.isArray(v.notes))throw Error('Invalid record');
   for(const c of Object.keys(d.claims)){
     if(!(c in v.notes))continue;
     if(typeof v.notes[c]!=='string')throw Error('Invalid record');
     dest.notes[c]=v.notes[c]
   }
   const valid=['','Agree','Disagree','Suggest'];
   for(const k of d.order){
     const z=v.answers[k];
     if(!z||!valid.includes(z.vote)||!valid.includes(z.issue)||typeof z.note!=='string'||typeof z.issueNote!=='string'||
        typeof z.alternative!=='string'||typeof z.minor!=='boolean'||('flag' in z&&typeof z.flag!=='string'))throw Error('Invalid response');
     dest.answers[k]={vote:z.vote,issue:z.issue,issueNote:z.issueNote,note:z.note,alternative:z.alternative,minor:z.minor};
     if('flag' in z)dest.answers[k].flag=z.flag;
   }
 }
 return fresh
}
// Persist reading position even when the current item takes no response.
let lastPlace;
function positionKey(){
 const s=book.papers[book.paper];
 return JSON.stringify([book.paper,s.last,s.dim,s.subject,s.group,s.impact])
}
function rememberPlace(){
 book.paper=pid;
 if(positionKey()!==lastPlace)save();
 else remember()
}
function remember(){
 book.paper=pid;
 if(!blocked&&!connected){
   try{localStorage.setItem(storeKey,JSON.stringify(book));storage=true}catch{storage=false}
   $('saved').textContent=storage?'Saved in browser':'Session only';
   if(!storage)warn('Browser storage is unavailable. Save a backup before closing.')
 }
}
function save(){
 remember();lastPlace=positionKey();
 if(!connected||blocked||conflict)return;
 dirty=true;
 $('saved').textContent='Saving…';
 flush()
}
async function flush(){
 if(active||!connected||conflict||blocked)return;
 active=true;
 try{
   while(dirty){
     dirty=false;
     const body=JSON.stringify({revision,book});
     const r=await fetch('answers',{method:'POST',body,headers:{'Content-Type':'application/json'},cache:'no-store',
          keepalive:new Blob([body]).size<60000});
     if(r.status===409)conflict=true;
     if(!r.ok)throw Error('Write failed');
     const result=await r.json();
     if(result.revision!==revision+1)throw Error('Bad revision');
     revision=result.revision
   }
   warn('');$('saved').textContent='Saved to audit folder'
 }catch{
   dirty=true;
   $('saved').textContent='Changes unsaved';
   warn(conflict?'Another session saved a newer version. Save your backup first, then reload to review the newer answers.':
      'The local file could not be updated. Keep this tab open or save a backup.');
   if(!conflict)$('warn').insertAdjacentHTML('beforeend',' <button data-do="flush">Retry</button>')
 }finally{active=false}
}
window.addEventListener('beforeunload',e=>{if(active||dirty||(!storage&&!connected)){e.preventDefault();e.returnValue=''}});
function retryOnReturn(){if(dirty&&!active&&!blocked&&!conflict)flush()}
window.addEventListener('online',retryOnReturn);
window.addEventListener('focus',retryOnReturn);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)retryOnReturn()});
async function start(){
 let resume=false;
 try{
   if(connected){
     const r=await fetch('answers',{cache:'no-store'});
     if(!r.ok)throw Error('Saved answers unavailable');
     const data=await r.json();
     if(!Number.isSafeInteger(data.revision)||data.revision<0)throw Error('Bad revision');
     revision=data.revision;
     book=data.book===null?initial():restore(data.book);
     resume=!!data.book;
     $('saved').textContent=revision?'Saved to audit folder':'Autosave ready';
   }else{
     let raw;
     try{raw=localStorage.getItem(storeKey)}catch{storage=false}
     if(raw)book=restore(JSON.parse(raw));
     resume=!!book;book=book||initial()
   }
 }catch{
   blocked=true;
   warn('The existing answers could not be opened. They are protected. Open the review from its local launcher or restore a matching backup.');
   $('saved').textContent='Saving paused';
   if(connected)return;
   book=initial()
 }
 $('footStatus').textContent=connected?'Answers and your place save automatically in this review folder.':'Browser storage only. Use the local launcher to save directly to the audit folder.';
 lastPlace=positionKey();
 window.addEventListener('hashchange',route);
 if(resume&&!location.hash){
    pick(book.paper);go(state.last,false)
 }else route();
 if(connected&&!revision&&!active&&!dirty)save()
}
function pick(id){
 pid=id;D=papers[pid];({cards,order,prior,checks,sources,subjects,seeds}=D);
 state=book.papers[pid];current=state.last;
}
const a=k=>state.answers[k],idx=k=>order.indexOf(k),num=k=>cards[k].number,ref=k=>num(k)+' · '+cards[k].topic;
const decOf=(r,f=false)=>{
 const v=f?r.issue:r.vote;
 return v==='Suggest'&&!(f?r.issueNote:r.alternative).trim()?'':v
};
// A single decision rule drives the screen, progress counts and exports.
function reviewState(x,r){
 // Old votes on informational checks remain available as history. A flag is independent of every decision.
 if(informational(x))return {required:false,assessment:'',mode:'information',vote:'',editable:false,finished:false,
    approved:false,view:'No response needed',edit:'',flag:r.flag?.trim()?r.flag:'',withheld:withheld(x,r)};
 const assessment=decOf(r,true), disagreement=assessment==='Disagree';
 const revision=assessment==='Suggest';
 let mode='waiting';
 if(pendingWork(x))mode='pending';
 else if(x.keep)mode='none';
 else if(disagreement)mode='disputed';
 else if(assessment==='Agree')mode='required';
 else if(revision)mode='optional';
 const editable=mode==='required'||mode==='optional';
 const vote=editable?decOf(r):'';
 const finished=!!assessment&&(!editable||!!vote||(mode==='optional'&&!r.vote));
 const approved=mode==='required'&&vote==='Agree';
 const view=assessment?label(assessment):r.issue==='Suggest'?'Draft':'Open';
 const edit=editable?(vote?label(vote):r.vote==='Suggest'?'Draft':mode==='optional'?'Optional':'Open'):
   ({waiting:'Awaiting assessment',pending:'Awaiting analysis',none:'No change proposed',disputed:'Skipped'})[mode];
 return {required:true,assessment,mode,vote,editable,finished,approved,view,edit,flag:'',
    withheld:x.keep&&(withheld(x,{})||['Disagree','Suggest'].includes(r.vote))}
}
const answered=k=>reviewState(cards[k],a(k)).finished;
const needsAnswer=k=>!informational(cards[k])&&!answered(k);
const resumeAt=()=>needsAnswer(current)?current:order.find(needsAnswer);
const approved=(d,k,r)=>reviewState(d.cards[k],r).approved;
const counted=(id,by)=>papers[id].order.filter(k=>by(book.papers[id].answers[k],k,papers[id])).length;
const completed=id=>counted(id,(r,k,d)=>reviewState(d.cards[k],r).finished);
const flagged=id=>counted(id,(r,k,d)=>!!reviewState(d.cards[k],r).flag);
const agreed=id=>counted(id,(r,k,d)=>approved(d,k,r)),allcount=fn=>ids.reduce((s,id)=>s+fn(id),0);

const label=v=>({Agree:'Agree',Disagree:'Disagree',Suggest:'Suggestion','':'Open'}[v]),dname=i=>'R'+i+' · '+dims[i];
const byClaim=(d,c)=>d.order.filter(k=>d.cards[k].claim===c),goBtn=(k,t,cl='text')=>'<button class="'+cl+'" data-go="'+k+'">'+esc(t)+'</button>';
function header(){
 const n=home?total:decisions(pid);
 $('count').textContent=n?(home?allcount(completed):completed(pid))+'/'+n:'';
 $('answerBtn').title=n?'Only items requiring a decision count toward progress.':'No decisions needed. Review any flags.';
 $('pastBtn').hidden=home?!ids.some(p=>papers[p].prior.length):!prior.length;
 $('homeBtn').hidden=home
}
function gotoHash(p,k){
 let h='#'+p+(k?'/'+k:'');if(location.hash!==h)try{history.pushState(null,'',h)}catch(e){location.hash=h}
}
function closeDialog(){if($('modal').open)$('modal').close()}
function openHome(p=pid,push=true,scroll=true){
 closeDialog();pick(p);home=true;$('landing').hidden=false;$('reader').hidden=true;
 if(push)gotoHash(p);remember();header();document.title='Does It Hold Up? · Author review';
 $('homeTitle').textContent=plural(ncMain,'claim')+' across '+plural(ids.length,'paper');
 $('catalog').innerHTML=[...ids].sort((a,b)=>papers[b].year.localeCompare(papers[a].year)).map(id=>{
   const d=papers[id],n=decisions(id);
   return '<button class="chartRow book" data-book="'+id+'" aria-current="'+(id===p)+'" aria-controls="claimDeck">'+
   '<span class="paperName"><span class="journal">'+esc(d.year)+'</span><span class="paperLink">'+esc(d.short)+'</span></span>'+
   '<span>'+Object.keys(d.claims).length+'</span><span class="progress">'+(n?completed(id)+' / '+n:'No decisions needed')+'</span></button>'
 }).join('');
 const resume=resumeAt();
 $('claimDeck').innerHTML='<div class="publication"><span>'+esc(D.journal)+' · '+esc(D.year)+'</span>'+(D.doi?'<span>DOI '+esc(D.doi)+'</span>':'')+'</div>'+
 '<div class="headActions"><h2>'+esc(D.title)+'</h2><button class="solid" data-do="resumePaper">'+
 (resume?(completed(pid)?'Continue review':'Start review'):'Browse evidence')+' →</button></div>'+
 Object.keys(D.claims).map(c=>{
  const ks=byClaim(D,c),ts=[...new Set(ks.map(k=>cards[k].subject))],n=ks.filter(k=>!informational(cards[k])).length;
  return '<button class="claimRow" data-claim="'+c+'"><span class="claimNo">Claim '+c.slice(1)+'</span><span>'+
    '<span class="headline">'+esc(D.claims[c].statement)+'</span><span class="hint">'+esc(ts.join(' · '))+'</span></span>'+
    '<span class="progress">'+(n?ks.filter(answered).length+' / '+n:'No response needed')+' →</span></button>'
 }).join('')+'<button data-do="thisAnswers" class="text">Answers for this paper →</button>';
 if(scroll)window.scrollTo(0,0)
}


function showClaim(c){
 state.dim=0;state.subject='';state.impact='';
 let ks=byClaim(D,c);go(ks.find(needsAnswer)||ks[0])
}
const subset=(dim,topic,impact=state.impact)=>order.filter(k=>
 (!dim||cards[k].dims.includes(dim))&&(!topic||cards[k].subject===topic)&&(!impact||cards[k].impact===impact));
function keys(){
 return subset(state.dim,state.subject).sort((j,k)=>
  (state.group==='impact'?impacts.indexOf(cards[j].impact)-impacts.indexOf(cards[k].impact):0)||
  cards[j].section-cards[k].section||
  (state.group==='primary'?cards[j].primary-cards[k].primary:0)||idx(j)-idx(k))
}
function heading(k){return state.group==='primary'?dname(cards[k].primary):cards[k].subject}
// Use identical, contiguous sections for the sidebar, compact menu and Browse dialog.
function sections(ks){
 const groups=[];
 for(const k of ks){
   const {claim,impact}=cards[k],last=groups.at(-1);
   if(!last||last.claim!==claim||(state.group==='impact'&&last.impact!==impact)){
     groups.push({claim,impact,items:[],newImpact:state.group==='impact'&&(!last||last.impact!==impact)})
   }
   groups.at(-1).items.push(k)
 }
 return groups
}
function showFilters(){
 $('rs').innerHTML=dims.map((t,i)=>{
  let n=subset(i,state.subject).length;
  return '<button class="rfilter" data-dim="'+i+'" aria-pressed="'+(state.dim===i)+'" '+(!n?'disabled':'')+'>'+(i?'<b>R'+i+'</b> ':'')+'<span>'+(i===3?'Rigor':t)+'</span> <small>'+n+'</small></button>'
 }).join('');
 $('subject').innerHTML=['',...subjects].map(s=>'<option value="'+esc(s)+'" '+(!subset(state.dim,s).length?'disabled':'')+'>'+esc(s||'All topics')+'</option>').join('');
 $('impact').innerHTML=['',...impacts].map(i=>{
   const count=subset(state.dim,state.subject,i).length;
   return '<option value="'+i+'" '+(!count?'disabled':'')+'>'+(i?impactLabel[i]+' ('+count+')':'All levels')+'</option>'
 }).join('');
 $('impact').value=state.impact;
 $('subject').value=state.subject;$('group').value=state.group;
 $('visiblecount').textContent=keys().length+' of '+order.length+' items';
 $('primaryLegend').textContent=(state.group==='impact'?'Sorted by impact':'Grouped by claim')+' · ⓘ No response needed';
 $('resetFilters').disabled=!state.dim&&!state.subject&&!state.impact&&state.group==='subject';
 $('compactReset').hidden=$('resetFilters').disabled;
}
function indexLinks(ks){
 return sections(ks).map(({claim:id,items,impact,newImpact})=>{
  const section=cards[items[0]].section;
  let html=newImpact?'<h3 class="impactGroup '+impact+'">'+impactLabel[impact]+'</h3>':'';
  html+='<section class="claimGroup '+(items.includes(current)?'currentClaim':'')+'"><div class="sidebarClaim"><span class="cap">Claim '+section+'</span><strong>'+esc(D.claims[id].statement)+'</strong></div>';
  let prev;
  for(const k of items){
   const x=cards[k];
   if(state.group!=='impact'&&(!prev||heading(k)!==heading(prev)))html+='<div class="cap group">'+esc(heading(k))+'</div>';
  const view=reviewState(x,a(k));
  const status=view.required?'Assessment '+view.view+' · Edit '+view.edit:impactLabel[x.impact]+' · '+(view.flag?'Flagged':'No response needed');
  const desc=ref(k)+' · '+x.dims.map(dname).join(', ')+' · '+(view.required?impactLabel[x.impact]+' · ':'')+status;
  const mark=view.required?(view.finished?'✓':'○'):(view.flag?'⚑':'ⓘ');
  const cls=view.required?(view.finished?'done':'left'):(view.flag?'flagged':'info');
  html+='<button class="row" data-go="'+k+'" aria-current="'+(k===current)+'" title="'+esc(desc)+'" aria-label="'+esc(desc)+'"><span class="num">'+num(k)+'</span><span>'+esc(x.topic)+'</span><span class="which">'+allRs(x)+'</span><small class="'+cls+'">'+mark+'</small></button>';
   prev=k
  }
  return html+'</section>'
 }).join('')
}
function update(){
 header();
 const list=$('list'),offset=list.scrollTop,ks=keys(),r=a(current),x=cards[current]; list.innerHTML=indexLinks(ks);list.scrollTop=offset;
 $('quick').innerHTML=sections(ks).map(({claim:c,impact,items})=>{
   const prefix=state.group==='impact'?impactLabel[impact]+' · ':'';
   return '<optgroup label="'+prefix+'Claim '+c.slice(1)+' · '+esc(D.claims[c].statement)+'">'+items.map(k=>{
   const v=reviewState(cards[k],a(k)),status=v.required?(v.finished?' ✓':''):(v.flag?' · Flagged':' · '+impactLabel[cards[k].impact]);
   return '<option value="'+k+'" '+(k===current?'selected':'')+'>C'+c.slice(1)+' · '+allRs(cards[k])+' · '+esc(ref(k))+status+'</option>'
 }).join('')+'</optgroup>'}).join('');
 const flow=reviewState(x,r);
 for(const [field,id,visible] of [['issue','clearIssue','issueState'],['vote','clearVote','editState']]){
   if(!$(id))continue;
   $(id).hidden=!r[field];
   $(visible).textContent=r[field]==='Suggest'&&!decOf(r,field==='issue')?'Draft · Add your suggestion':''
 }
 const controls=$('editControls');
 if(controls){
    controls.hidden=!flow.editable;
    controls.querySelectorAll('input,textarea,button').forEach(t=>t.disabled=!flow.editable);
    $('editHeader').textContent=correctionTitle(x)+(flow.mode==='optional'?' · Optional':'');
    $('editPreview').hidden=flow.mode==='disputed';
    $('waiting').hidden=flow.editable;
 }
 let str='';
 if(flow.withheld)str='Your earlier objection keeps this item out of reader copies.';
 else if(flow.flag)str='This item stays private while your flag is open.';
 else if(flow.assessment==='Disagree')str='The finding and correction will stay private.';
 else if(flow.mode==='pending')str='The correction decision will be available when the results are ready.';
 else if(flow.mode==='none')str=flow.assessment?'No change proposed. This item is complete.':'No change proposed. Only the assessment needs your response.';
 else if(flow.approved)str='Included in your private agreed edits.';
 else if(flow.vote==='Disagree')str='The finding and correction will stay private.';
 else if(flow.mode==='optional')str='Your qualification is recorded. You may skip the edit. It cannot enter agreed edits while the assessment is qualified.';
 else if(flow.vote==='Suggest')str='Your alternative is recorded for discussion.';
 $('statusLine').textContent=str.trim();$('statusLine').hidden=!str;

 const i=ks.indexOf(current);
 const remaining=ks.slice(i+1).concat(ks.slice(0,i)).filter(needsAnswer);
 const revisit=flow.required&&x.revisit&&remaining.find(k=>cards[k].revisit);
 const next=revisit||remaining[0];
 $('forward').dataset.do=next?'follow':'thisAnswers';
 if(next)$('forward').dataset.target=next;else delete $('forward').dataset.target;
 $('forward').textContent=revisit?'Next to revisit →':next?'Next issue →':'My answers →';
 $('nextHint').textContent=next?cards[next].topic:'Review this paper';
 document.querySelector('[data-do=prev]').disabled=i===0;
 document.querySelector('[data-do=next]').disabled=i===ks.length-1;
 $('resume').textContent=ks.some(needsAnswer)?'Next unanswered →':'Review answers →';
}
function claimFor(k){
 const x=cards[k],id=x.claim;
 $('claimSummary').innerHTML='<div class="cap">Paper’s claim '+x.section+' of '+Object.keys(D.claims).length+'</div><h1>'+esc(D.claims[id].statement)+'</h1>';
 $('tags').innerHTML=[...x.dims].sort((a,b)=>a-b).map(i=>'<span class="rtag" title="'+esc(x.links[i])+'"><b>R'+i+'</b> '+(i===3?'Rigor':dims[i])+'</span>').join('')
}
function question(k,f){
 const field=f?'issue':'vote',id=f?'issueNote':'alternative',r=a(k);
 const ask=f?'Given the evidence, do you agree with this assessment?':correctionAsk(cards[k]);
 const options=['Agree','Disagree','Suggest'];
 return '<fieldset class="choice"><legend>'+ask+'</legend><div class="choices">'+options.map((v,i)=>
   '<label><input type="radio" name="'+field+'" value="'+v+'" '+(r[field]===v?'checked':'')+'><span>'+
   (i===2?'Suggest something else':v)+'</span></label>').join('')+'</div></fieldset>'+
   '<div class="own" id="'+(f?'ownIssue':'own')+'" '+(r[field]==='Suggest'?'':'hidden')+'><label for="'+id+'">'+
   (f?'How would you describe what the evidence shows?':'What would you suggest instead?')+'</label>'+
   '<textarea id="'+id+'" rows="3" placeholder="A qualification is enough, even if you mostly agree."></textarea></div>'+
   '<div class="split choicebar"><span id="'+(f?'issueState':'editState')+'" aria-live="polite"></span>'+
   '<button class="text" id="'+(f?'clearIssue':'clearVote')+'" data-clear="'+field+'">Clear answer</button></div>'
}
function flagPrompt(raised){
 return '<div class="flagPrompt"><div class="split"><b>No response needed.</b>'+
   '<button type="button" id="flagBtn" data-do="flag" aria-controls="flagEntry" '+(raised?'hidden':'')+'>Flag an issue</button></div>'+
   '<div class="own" id="flagEntry" '+(raised?'':'hidden')+'><label for="flag">What should the audit recheck?</label>'+
   '<textarea id="flag" rows="3" placeholder="Describe the issue here."></textarea>'+
   '<div class="split choicebar"><span class="hint">Optional · Saved with your answers</span>'+
   '<button type="button" class="text" id="clearFlag" data-do="clearFlag">'+(raised?'Clear flag':'Cancel')+'</button></div></div></div>'
}
function workResult(x){
 const c=x.correction;
 if(!c?.state)return '';
 const title=pendingWork(x)?'Analysis pending':c.state==='reconstruction'?'Reconstruction':kindOf(x)==='text'?'Additional check':typeName(x);
 const button=x.comparison&&c.tables?.length?'View figures and results':x.comparison?'Compare figures':'Compare results';
 return '<div class="workResult"><b>'+esc(title)+(c.target?' · '+esc(c.target):'')+'</b><p>'+esc(c.summary)+'</p>'+
   (pendingWork(x)?'<p>'+esc(x.edit)+'</p><p class="hint">'+esc(c.trace)+' · The correction question will appear once results are available.</p>':'<button class="text" data-do="results" aria-haspopup="dialog">'+button+' ↗</button>')+'</div>'
}
function showResults(){
 const x=cards[current],c=x.correction;
 if(!c?.state||pendingWork(x))return;
 const intro='<p class="cap">'+esc(allRs(x))+' · '+esc(c.state==='reconstruction'?'Reconstruction':kindOf(x)==='text'?'Additional check':typeName(x))+'</p>'+
   '<p class="resultLead">'+esc(c.summary)+'</p><p>'+esc(c.method)+'</p>';
 const figures=x.comparison?'<section class="comparisonFigures"><h3>'+esc(x.comparison.title)+'</h3><p>'+esc(x.comparison.caption)+'</p>'+
   x.comparison.images.map((img,i)=>'<button class="figurePair" data-do="enlarge" data-index="'+i+'"><img src="'+esc(img.src)+'" alt="'+esc(img.alt)+'"><span>Enlarge figure ↗</span></button>').join('')+'</section>':'';
 const content=(c.tables||[]).map(t=>'<section class="resultTable"><h3>'+esc(t.title)+'</h3>'+markup(t.rows)+(t.note?'<p class="hint">'+esc(t.note)+'</p>':'')+'</section>').join('');
 modal(x.topic,intro+figures+content+'<div class="resultSource"><b>Evidence</b> '+esc(c.trace)+'</div><div class="answerbar"><button data-do="close">Return to review</button></div>','large workView')
}
function response(k){
 const x=cards[k],r=a(k),info=informational(x);
 const badge='<span class="impact '+x.impact+'" title="Impact on the conclusion in Claim '+x.section+'">'+impactLabel[x.impact]+'</span>';
 const entry=logged(x)?'<div class="erratum"><b>Private errata entry</b><p>'+esc(x.edit)+'</p>'+
   '<p class="hint">Logged automatically.</p>'+
   (r.issue?'<p class="hint">Earlier assessment · '+label(r.issue)+(r.vote?' · Original proposal · '+label(r.vote):'')+'</p>':'')+'</div>':'';
 const scope=x.correction?.state?'Earlier answers are preserved. You can revise them after seeing the results. Your decision stays private.':'Private draft only. Any journal action is a separate decision.';
 const edit=info||x.keep||pendingWork(x)?'':'<div class="decision" id="editPreview">'+step(4,'<b id="editHeader">'+correctionTitle(x)+'</b>')+
  '<p class="edit">'+esc(x.edit)+'</p><p class="hint">'+scope+'</p><p class="hint" id="waiting">Answer the assessment first.</p>'+
  '<div id="editControls" hidden>'+question(k,false)+'</div></div>';
 $('proposal').innerHTML='<div class="decision"><div class="split">'+step(3,!info&&x.revisit?'Audit assessment · Revisit':'Audit assessment')+badge+'</div>'+
   '<p class="claim">'+esc(x.assessment)+'</p>'+workResult(x)+(info?entry+flagPrompt(!!r.flag?.trim()):question(k,true))+'</div>'+edit+
   '<p id="statusLine" class="hint" aria-live="polite"></p><div class="nextbar"><span id="nextHint" class="hint"></span>'+
   '<button class="solid" data-do="next" id="forward">Next →</button></div>';
 if(info)$('flag').value=r.flag||'';
 else $('issueNote').value=r.issueNote;
 if(!info&&!x.keep&&!pendingWork(x))$('alternative').value=r.alternative
}
function judgment(k){
 const x=cards[k];
 if(state.dim&&state.dim!==x.primary)$('facts').querySelector('.proof h3').insertAdjacentHTML('afterend',
   '<p class="lens"><b>'+dname(state.dim)+'</b> '+esc(x.links[state.dim])+'</p>');
 if(panels())$('facts').insertAdjacentHTML('beforeend',panels().privateEvidence(k));
 if(x.comparison){
   const c=x.comparison;
   $('facts').querySelector('.proof').insertAdjacentHTML('beforeend',
    '<section class="comparisonFigures"><h3>'+esc(c.title)+'</h3><p>'+esc(c.caption)+'</p>'+
    c.images.map((img,i)=>'<button class="figurePair" data-do="plot" data-index="'+i+'" aria-haspopup="dialog">'+
      '<img loading="lazy" src="'+esc(img.src)+'" alt="'+esc(img.alt)+'"><span>Enlarge figure'+
      (c.images.length>1?' '+(i+1)+' of '+c.images.length:'')+' ↗</span></button>').join('')+'</section>')
 }
}
function showPlot(i,back=false){
 const c=cards[current].comparison,img=c.images[i],n=c.images.length;
 const controls=n>1?'<button data-do="plot" data-index="'+(i-1)+'" '+(i?'':'disabled')+'>← Previous</button>'+
    '<span class="hint">'+(i+1)+' of '+n+'</span><button data-do="plot" data-index="'+(i+1)+'" '+(i===n-1?'disabled':'')+'>Next →</button>':'';
 modal(c.title,'<div class="pagebar">'+(back?'<button data-do="results">← Back to results</button>'+controls.replaceAll('data-do="plot"','data-do="enlarge"'):controls)+'<button data-do="plotZoom" aria-controls="plotImage" aria-pressed="false">Zoom in</button></div>'+
    '<div class="plotScroll" tabindex="0" role="region" aria-label="Figure comparison"><img id="plotImage" src="'+esc(img.src)+'" alt="'+esc(img.alt)+'"></div>'+
    '<p class="transcript">'+esc(c.caption)+'</p>','plotView');
}
function priorAnswer(x,saved){
 const history=x.history?[x.history]:[];
 if(informational(x)){
    // Older reviews asked for a vote on some items that now need no response.
    const old=x.history?.response;
    if(['issue','issueNote','vote','alternative','minor','note'].some(field=>saved[field]&&saved[field]!==old?.[field]))
      history.push({finding:x.assessment,edit:x.edit,response:saved})
 }
 if(!history.length)return '';
 const intro=informational(x)?'Earlier answers are preserved here. They do not count as decisions or flags.':
   'These are your answers to the earlier wording. They stay on record if you change your response here.';
 return details('Previous answers and original wording','<p>'+intro+'</p>'+history.map(v=>{
    const r=v.response;
    const entry=(title,text,choice,note)=>'<p><b>'+title+'</b> '+esc(text)+'</p>'+
      (choice||note?'<p class="words">Your answer · '+(choice?label(choice):'Earlier draft')+(note?' · '+esc(note):'')+'</p>':'');
    return entry('Earlier finding',v.finding,r.issue,r.issueNote)+
      (v.edit||r.vote||r.alternative?entry('Earlier recommendation',v.edit,r.vote,r.alternative):'')+
      (r.minor?'<p>Earlier view · Too minor to warrant an edit.</p>':'')+(r.note?'<p class="words">'+esc(r.note)+'</p>':'')
 }).join(''))
}

function deeper(k){
 const x=cards[k],by=x.dims.map(i=>'<p><b>'+dname(i)+'</b> '+esc(x.links[i])+'</p>').join('');
 const refs=x.prior.length?details('Earlier interpretation',past(x.prior)):'';
 const more=x.moreEvidence?details(x.moreEvidence.title,'<p>'+esc(x.moreEvidence.note)+'</p>'+markup(x.moreEvidence.rows)):'';
 const support=panels()?panels().detailsForPaper(k):details('Evidence and source record',
      '<p>'+esc(x.trace)+'</p><div class="sourcebar">'+cite(x.sources[0],x.loc)+'</div>');
 $('details').innerHTML=(x.context?'<div class="evidenceNotes"><b>Context</b> '+esc(x.context)+'</div>':'')+
   '<div class="support">'+more+support+details('Why these R labels?',by+'<p class="hint">Related checks share one assessment.</p>')+refs+priorAnswer(x,a(k))+'</div>'
}

function render(){
 home=false;$('landing').hidden=true;$('reader').hidden=false;
 const x=cards[current];$('where').textContent='Item '+num(current)+'   ·   '+x.subject+'  /  '+x.loc;
 $('title').textContent=x.topic;$('paperCrumb').textContent=D.short;$('journal').textContent=D.journal+' · '+D.year;
 showFilters();claimFor(current);evidence(current);judgment(current);response(current);deeper(current);update();
 let el=$('list').querySelector('[aria-current=true]');if(el){const box=el.getBoundingClientRect(),outer=$('list').getBoundingClientRect();if(box.top<outer.top||box.bottom>outer.bottom)$('list').scrollTop+=box.top-outer.top-outer.height*.52}
 document.title=x.topic+' · '+D.short
}
function go(k,push=true){
 if(!order.includes(k))return;
 if(state.impact&&state.impact!==cards[k].impact)state.impact='';
 if(state.subject&&state.subject!==cards[k].subject)state.subject='';
 if(state.dim&&!cards[k].dims.includes(state.dim))state.dim=0;
 closeDialog();current=state.last=k;rememberPlace();render();if(push)gotoHash(pid,k);
 $('title').focus({preventScroll:true});window.scrollTo(0,0)
}
function filter(dim,sub,impact=state.impact){
 if(!subset(dim,sub,impact).length)return;
 state.dim=dim;state.subject=sub;state.impact=impact;
 const ks=keys();
 go(ks.includes(current)?current:ks.find(k=>cards[k].claim===cards[current].claim)||ks[0])
}
function route(){
 const [id,k]=location.hash.slice(1).split('/');pick(ids.includes(id)?id:book.paper);
 if(order.includes(k))go(k,false);else openHome(pid,false)
}
function library(){
 modal('Source pages · '+D.short,'<p>Page numbers follow the PDF used in this audit. Open a passage to see it highlighted in context.</p>'+Object.keys(D.claims).map(c=>{
 let links=[...new Set(byClaim(D,c).flatMap(k=>cards[k].sourceList||cards[k].sources))];return '<h3>Claim '+c.slice(1)+' · '+esc(D.claims[c].statement)+'</h3><div class="library">'+links.map(id=>cite(id,pageNum(id)+' · '+sources[id].label)).join('')+'</div>'
 }).join('')+'<p class="hint">'+esc(D.journal)+(D.doi?' · DOI '+esc(D.doi):'')+'</p>')
}
function guide(){
 modal('Review one claim at a time','<p>Choose a paper and a claim. Read the passage, why it was checked and the evidence. The page link opens the quotation in context.</p>'+
 '<h3>When the claim holds up</h3><p>No response is needed. Select <b>Flag an issue</b> only if the audit missed something. Describe what to recheck. You can edit or clear your flag at any time.</p>'+
 '<h3>What does the label mean?</h3><p><b>Holds up</b> means the check supports what the paper says. <b>Labeling error</b> covers a verified heading, unit, caption, copied number or rounding mistake that leaves the analysis and conclusion intact. It is logged automatically. If the calculation reproduces exactly and the interpretation stands, the labeling error costs no points. <b>Minor issue</b> means a correction or clarification leaves the conclusion intact but calls for judgment. <b>Major issue</b> means the evidence changes a conclusion or calls for a meaningful qualification.</p>'+
 '<h3>Private errata</h3><p>Only verified labeling errors are logged automatically. A declined correction stays private even if the item is relabeled or you later agree with the assessment alone. To reconsider it, ask to see the proposal again and review both questions. Logging an item never signals agreement.</p>'+
 '<h3>What would the correction involve?</h3><p>Text and label corrections can clarify a limitation, replace a number or fix a caption. When the proposal requires new calculations, a table or a figure, review the results before deciding. A reconstruction shows what can be recovered from the available inputs. If the calculation is still pending, the correction question waits. Earlier answers still refer to the original proposal. You can revise them after reviewing the results. No response approves a public release.</p>'+
 '<p>Choose Impact to see just one level. Sort by Impact puts major issues first across claims, followed by minor issues, labeling errors and checks that hold up. Each item appears once and shows every applicable R. Filters leave your progress unchanged.</p>'+
 '<h3>When there is an issue</h3><p>Decide whether you agree with the audit assessment. You have the final say. If you disagree with either the assessment or its correction, both stay in your private record and neither appears in the report, scorecard or errata. Disagree can include a concern you consider too small to pursue. If you qualify the assessment in writing, the change is optional.</p>'+
 '<p>Progress counts only issues that need a decision. <b>Next issue</b> skips ahead to the next unanswered issue. Use the item arrows or list to browse every check. ⓘ means no response needed. ⚑ marks an issue you flagged.</p>'+
 '<p>The audit assigns these labels before review. They have no automatic point value. Your responses and progress are recorded separately from grading. After review the auditor checks new evidence and records any justified change in the dated dashboard. Agreement alone never changes a grade.</p>'+
 '<h3>Saving your answers</h3><p>'+esc($('footStatus').textContent)+' Your answers stay private. A check mark means all applicable questions are answered. It does not indicate agreement. Unanswered questions stay open. Use the main review link to return to the last item you viewed. Wait for the saved message before closing the tab.</p>')
}
function earlier(){
 const ps=home?ids:[pid];
 modal('Earlier replies',ps.filter(i=>papers[i].prior.length).map(id=>'<h3>'+esc(papers[id].short)+'</h3>'+
   papers[id].prior.map(([q,r,n])=>'<div class="past"><b>'+esc(q)+'</b><p>'+esc(r)+'</p>'+(n?'<p class="words">'+esc(n)+'</p>':'')+'</div>').join('')).join(''))
}
function notes(r,flow){
 const list=[];
 if(flow.assessment==='Suggest')list.push('Your assessment — '+r.issueNote);
 if(flow.vote==='Suggest')list.push('Your alternative — '+r.alternative);
 if(r.note)list.push('Earlier response — '+r.note);

 return list
}
function tally(ps){
 const sum=f=>ps.reduce((n,id)=>n+f(id),0);
 const n=sum(decisions),info=sum(id=>papers[id].order.length)-n;
 return (n?sum(completed)+' of '+plural(n,'decision')+' made':'No decisions needed')+
   ' · '+plural(sum(agreed),'agreed edit')+' · '+plural(info,'informational check')+' · '+plural(sum(flagged),'flag')
}
function textCopy(only=false){
 const ps=copyAll?ids:[pid],out=['Does It Hold Up? · Private '+(only?'agreed edits':'author review'),'No publication or score changes authorized. Earlier answers apply to the original proposals.'];
 for(const p of ps){
  const d=papers[p],saved=book.papers[p];if(only&&!agreed(p))continue;
  out.push('\n'+d.title);if(d.doi)out.push('DOI '+d.doi);
  if(!only)out.push(tally([p]));
  for(const [c,ch] of Object.entries(d.claims)){
   const ks=byClaim(d,c).filter(k=>!only||approved(d,k,saved.answers[k]));if(!ks.length)continue;
   out.push('\nClaim '+c.slice(1)+' · '+ch.statement);
   for(const k of ks){
    const x=d.cards[k],r=saved.answers[k];
    out.push('\n'+x.number+' · '+x.topic+' · '+x.loc);
    if(!x.keep)out.push(typeName(x)+' · '+allRs(x));
    if(workSummary(x))out.push(workSummary(x));
    if(only){out.push(x.edit);continue}
    const v=reviewState(x,r);
    out.push(impactLabel[x.impact]+' · '+x.subject+' · '+x.dims.map(dname).join(' / '),
      'Why this was checked — '+x.why,'Audit assessment — '+x.assessment);
    if(!v.required){
      if(logged(x)){
        out.push('Private errata · Logged automatically — '+x.edit);
        if(r.issue)out.push('Earlier assessment · '+label(r.issue)+(r.vote?' · Original proposal · '+label(r.vote):''))
      }
      if(v.withheld)out.push('Withheld after an earlier objection.');
      out.push(v.flag?'Author flag — '+v.flag:'No response needed.');
      continue
    }
    out.push('Author on assessment — '+v.view);
    if(v.editable||pendingWork(x))out.push(correctionTitle(x)+' — '+x.edit);
    out.push('Edit — '+v.edit,...notes(r,v))
   }
  }
 }
 return out.join('\n')
}
// Proposals, including disputed ones, are distinct from the private agreed-edits list.
function errataReport(){
 const intro='This list collects details that leave the substantive conclusion intact. Automatic entries need no answer. Proposals show your response separately. A correction can matter for reuse even when the claim stands.';
 const output=['Private errata · Working draft',intro,'Nothing here authorizes publication.'];
 let n=0,auto=0;
 const html=ids.map(id=>{
   const d=papers[id],keys=d.order.filter(k=>inErrata(d.cards[k]));
   if(!keys.length)return '';
   output.push('\n'+d.title);if(d.doi)output.push('DOI '+d.doi);
   const body=keys.map(k=>{
     const x=d.cards[k],r=book.papers[id].answers[k],v=reviewState(x,r);
     const isLog=logged(x);
     n++;if(isLog)auto++;
     const state=v.withheld||v.flag?'Withheld':isLog?'Logged automatically':pendingWork(x)?'Awaiting analysis':v.approved?'Agreed privately':
       v.assessment==='Disagree'?'Disagree on assessment':v.vote==='Disagree'?'Correction declined':
       v.assessment==='Suggest'||v.vote==='Suggest'?'Alternative offered':'Pending review';
     const heading=x.number+' · '+x.topic;
     const remarks=isLog?[]:notes(r,v);
     if(isLog&&(r.issue||r.vote))remarks.push('Earlier assessment · '+label(r.issue)+(r.vote?' · Original proposal · '+label(r.vote):''));
     if(v.flag)remarks.push('Flag for review — '+v.flag);
     const line=impactLabel[x.impact]+' · '+state+(x.impact==='label'?'':' · '+typeName(x))+' · '+allRs(x);
     if(workSummary(x))remarks.unshift(workSummary(x));
     const text=(isLog?'Entry — ':pendingWork(x)?'Awaiting analysis — ':'Proposal — ')+x.edit;
     output.push('\n'+heading+' · '+x.loc,line,x.assessment,text,...remarks);
     return '<div class="resultrow errataRow"><button class="text" data-jump="'+id+'/'+k+'">'+esc(heading)+' ↗</button>'+
       '<div class="hint">'+esc(x.loc)+'</div><div class="reportline"><b>'+esc(line)+'</b></div><p>'+esc(text)+'</p>'+
       remarks.map(t=>'<p class="words">'+esc(t)+'</p>').join('')+'</div>'
   }).join('');
   return details(d.short+' · '+keys.length,body,id===pid)
 }).join('');
 return {n,auto,html,text:output.join('\n'),intro}
}
function showErrata(){
 const report=errataReport();
 modal('Private errata','<p>'+esc(report.intro)+'</p><p class="hint">Nothing here authorizes publication.</p>'+
   '<div class="answerbar"><b>'+report.auto+' logged automatically · '+plural(report.n-report.auto,'proposal')+'</b>'+
   '<button data-do="errataFile" '+(report.n?'':'disabled')+'>Save private list</button></div>'+report.html)
}
function answers(all=false){
 copyAll=all;const ps=all?ids:[pid],n=all?allcount(agreed):agreed(pid);exportName=all?'Audit':pid;
 const content=ps.map(id=>{
   const d=papers[id],r=book.papers[id].answers;
   const jump=k=>'<button class="text" data-jump="'+id+'/'+k+'">'+d.cards[k].number+' · '+esc(d.cards[k].topic)+' ↗</button>';
   const flags=d.order.filter(k=>reviewState(d.cards[k],r[k]).flag);
   const body=(flags.length?'<h3>Flagged for review</h3>'+flags.map(k=>
      '<div class="resultrow">'+jump(k)+'<p class="words">'+esc(r[k].flag)+'</p></div>').join(''):'')+
     Object.entries(d.claims).map(([c,ch])=>{
      const issues=byClaim(d,c).filter(k=>!informational(d.cards[k]));
      if(!issues.length)return '';
      return '<h3>Claim '+c.slice(1)+' · '+esc(ch.statement)+'</h3>'+issues.map(k=>{
        const x=d.cards[k],v=reviewState(x,r[k]);
        return '<div class="resultrow">'+jump(k)+'<div class="reportline">'+allRs(x)+' · '+impactLabel[x.impact]+(x.keep?'':' · '+typeName(x))+
         ' · <b>Assessment</b> '+v.view+' · <b>Edit</b> '+v.edit+'</div>'+
         (workSummary(x)?'<p class="hint">'+esc(workSummary(x))+'</p>':'')+(v.approved?'<p>'+esc(x.edit)+'</p>':'')+notes(r[k],v).map(line=>'<p class="words">'+esc(line)+'</p>').join('')+'</div>'
      }).join('')
     }).join('')+
     [true,false].map(isLog=>{
       const keys=d.order.filter(k=>isLog?logged(d.cards[k]):d.cards[k].impact==='holds');
       return keys.length?details((isLog?'Logged in private errata':'Checks that hold up')+' · No response needed',
         '<div class="library">'+keys.map(k=>isLog&&r[k].issue?'<div>'+jump(k)+'<div class="hint">Earlier assessment · '+label(r[k].issue)+(r[k].vote?' · Original proposal · '+label(r[k].vote):'')+'</div></div>':jump(k)).join('')+'</div>'):''
     }).join('');
   return all?details(d.short+' · '+tally([id]),body,id===pid):body
 }).join('');
 modal('My answers · '+(all?'All papers':D.short),
   '<p>'+tally(ps)+'</p>'+
   '<p class="hint">'+esc($('footStatus').textContent)+' The edit list records your decisions on proposals. Earlier answers do not imply that you reviewed a new result.</p>'+
   '<div class="answerbar"><button data-do="list" '+(n?'':'disabled')+'>Save agreed edits</button>'+
   '<button data-do="saveall">Save backup</button><button data-do="load">Restore</button>'+
   '<button data-do="copy" class="text">Copy summary</button></div><div id="fallback"></div>'+content)
}
async function readBackup(file){
 $('upload').value='';
 try{
   const raw=JSON.parse(await file.text());
   const src=raw.book||raw;
   pending=restore(src);
   modal('Restore answers?','<p>This replaces all answers and drafts in this review. Save a backup first to keep both versions.</p>'+
     '<div class="answerbar"><button data-do="saveall">Save current backup</button><button data-do="close">Cancel</button>'+
     '<button class="solid" data-do="apply">Restore answers</button></div>')
 }catch{pending=null;modal('Cannot restore file','<p>Choose a matching review backup. The current answers are unchanged.</p>')}
}
document.addEventListener('input',e=>{
 const t=e.target;
 if(t.id==='flag'&&informational(cards[current])){
   const r=a(current),wasRaised=!!r.flag?.trim(),raised=!!t.value.trim();
   if(raised)r.flag=t.value;
   else delete r.flag;
   if(raised!==wasRaised){
     $('clearFlag').textContent=raised?'Clear flag':'Cancel';
     update()
   }
   save();return
 }
 if(t.id==='issueNote'||t.id==='alternative'){
   const r=a(current),before=decOf(r,t.id==='issueNote');
   r[t.id]=t.value;
   if(before!==decOf(r,t.id==='issueNote')||!t.value.trim()){
     if(t.id==='issueNote'&&!t.value.trim())resetEdit();
     update()
   }
   save();
 }
});
function resetEdit(){
 a(current).vote='';
 for(const radio of document.querySelectorAll('input[name=vote]'))radio.checked=false;
 if($('own'))$('own').hidden=true
}
document.addEventListener('change',e=>{
 const t=e.target;
 if(t.name==='issue'||t.name==='vote'){
   const f=t.name==='issue';
   if(f&&a(current).issue!==t.value)resetEdit();
   a(current)[t.name]=t.value;
   $(f?'ownIssue':'own').hidden=t.value!=='Suggest';
   if(t.value==='Suggest')$(f?'issueNote':'alternative').focus({preventScroll:true});
   save();update()
 }
 if(t.id==='quick')go(t.value);
 if(t.id==='subject')filter(state.dim,t.value);
 if(t.id==='impact')filter(state.dim,state.subject,t.value);
 if(t.id==='group'){
   state.group=t.value;
   go(current,false);
   $('list').scrollTop=0
 }
 if(t.id==='upload'&&t.files[0])readBackup(t.files[0]);
 if(panels())panels().privateInput(t)
});

document.addEventListener('click',async e=>{
 const b=e.target.closest('button');if(!b||b.disabled)return;
 const d=b.dataset;
 if(d.book){openHome(d.book,true,false);$('claimDeck').scrollIntoView({block:'nearest'});return}
 if(d.jump){const [id,k]=d.jump.split('/');pick(id);return go(k)}
 if(d.claim)return showClaim(d.claim);
 if(d.go)return go(d.go);
 if(d.page)return page(d.page);
 if(d.dim!==undefined)return filter(+d.dim,state.subject);

 if(d.clear){
   if(d.clear==='issue')resetEdit();
   a(current)[d.clear]='';
   document.querySelectorAll('input[name='+d.clear+']').forEach(t=>t.checked=false);
   $(d.clear==='vote'?'own':'ownIssue').hidden=true;
   save();update();return
 }
 if(d.do==='flush'){flush();return}
 const ext=panels();
 switch(d.do){
 case 'results':showResults();break;
 case 'enlarge':showPlot(Number(d.index),true);break;
 case 'plot':showPlot(Number(d.index));break;
 case 'plotZoom':{
   const img=$('plotImage'),zoomed=img.classList.toggle('zoom');
   b.setAttribute('aria-pressed',String(zoomed));b.textContent=zoomed?'Fit width':'Zoom in';
   if(zoomed)img.parentElement.focus({preventScroll:true});
   break
 }
 case 'flag':
   $('flagBtn').hidden=true;$('flagEntry').hidden=false;$('flag').focus();break;
 case 'clearFlag':{
   const r=a(current),raised=!!r.flag?.trim();
   delete r.flag;$('flag').value='';$('flagEntry').hidden=true;$('flagBtn').hidden=false;
   $('clearFlag').textContent='Cancel';$('flagBtn').focus();
   if(raised){save();update()}
   break
 }
 case 'home':case 'paperHome':openHome();break;
 case 'answers':answers(home);break;
 case 'thisAnswers':answers(false);break;
 case 'resumePaper':state.subject='';state.dim=0;state.impact='';go(resumeAt()||current);break;
case 'help':guide();break;
 case 'errata':showErrata();break;
 case 'errataFile':exportName='Errata';download(errataReport().text,'txt');break;
 case 'past':earlier();break;
 case 'all':modal(state.group==='impact'?'Browse by impact':'Browse by claim',indexLinks(keys()));break;
 case 'resetFilters':state.group='subject';filter(0,'','');break;
 case 'follow':go(d.target);break;
 case 'next':case 'prev':{
 let ks=keys(),k=ks[ks.indexOf(current)+(d.do==='next'?1:-1)];if(k)go(k);else if(d.do==='next')answers();break}
 case 'resume':{
 let ks=keys(),i=ks.indexOf(current),k=ks.slice(i+1).concat(ks.slice(0,i+1)).find(needsAnswer);if(k)go(k);else answers();break}
 case 'library':library();break;
case 'close':$('modal').close();break;
 case 'highlight':b.textContent=$('scan').classList.toggle('plain')?'Show highlight':'Hide highlight';break;
 case 'zoom':{
 const el=$('scan'),v=el.parentElement,ratio=(v.scrollTop+v.clientHeight/2)/el.offsetHeight;
 b.textContent=el.classList.toggle('zoom')?'Fit width':'Zoom in';v.scrollTop=ratio*el.offsetHeight-v.clientHeight/2;break}
case 'copy':{
 let t=textCopy();
 try{await navigator.clipboard.writeText(t);b.textContent='Copied ✓'}
 catch(e){if($('fallback')){$('fallback').innerHTML='<p>Press Ctrl+C to copy the selected text.</p><textarea id="plaintext" aria-label="Review for chat" rows="4"></textarea>';$('plaintext').value=t;$('plaintext').select()}}
 break}


 case 'saveall':exportName='Audit';download(JSON.stringify(book,null,2),'json');break;
 case 'list':exportName=copyAll?'Audit':pid;if(copyAll?allcount(agreed):agreed(pid))download(textCopy(true),'txt');break;
 case 'load':$('upload').click();break;

 case 'apply':if(pending){book=pending;pending=null;blocked=false;warn('');openHome(book.paper);save();pop('Answers restored.')}break;
 default:if(ext)ext.privateAction(b)
 }
});
function warn(t){$('warn').textContent=t;$('warn').hidden=!t}
function pop(t){$('toast').textContent=t;$('toast').hidden=false;clearTimeout(pop.timer);pop.timer=setTimeout(()=>$('toast').hidden=true,2450)}
function pageTitle(id){
 const s=sources[id];if(!s.image)return 'Passage';return s.image.startsWith('appendix')?'Appendix PDF '+s.page:'PDF p. '+s.page
}
function cite(id,label){let s=sources[id];return '<button class="source" data-page="'+id+'">'+esc(label||s.label.split(' · ')[0]+' · '+pageTitle(id))+' ↗</button>'}
function markup(rows){return table(rows[0].map(esc),rows.slice(1).map(row=>row.map(esc)),'comparison')}
function step(num,txt){return '<h3 class="cap step"><span aria-hidden="true">'+num+'</span>'+txt+'</h3>'}
function evidence(k){
 const x=cards[k],s=x.sources[0],src=sources[s];
 let quote=src.quote;

 const plain='<blockquote>'+esc(quote)+'</blockquote>';
 const ext=panels(),[extracts,tableNote]=ext?ext.privateExcerpt(k,plain):[plain,''];
  $('facts').innerHTML='<div class="split">'+step(1,'In the paper')+cite(s,pageTitle(s))+'</div><p class="opening">'+esc(x.intro)+'</p>'+extracts+
 '<p class="smalltext">'+esc(x.reading)+'</p><div class="sourcebar">'+x.sources.slice(1).map(id=>cite(id)).join('')+'</div>'+
 '<p class="whyCheck"><b>Why the audit checked this</b> '+esc(x.why)+'</p>'+
 '<div class="proof">'+step(2,'What the audit found')+'<p>'+esc(x.finding)+'</p>'+markup(x.rows)+(tableNote?'<p class="hint">'+tableNote+'</p>':'')+(ext?ext.extra(k):'')+'</div>';
}
function pageNum(id){let s=sources[id];if(!s.image)return "Passage";return s.image.startsWith('appendix')?'Appendix PDF '+s.page:'PDF p. '+s.page}
function page(id){
 let p=sources[id];if(!p.image){modal(p.label,'<blockquote>'+esc(p.quote)+'</blockquote><button data-do="library">All passages</button>');return}images=images||JSON.parse($('images').textContent);
 modal(p.label+' · '+pageNum(id),'<div class="pagebar"><button data-do="library">All pages</button><button data-do="highlight">Hide highlight</button><button data-do="zoom">Zoom in</button></div><div class="scanview"><div class="scan" id="scan"><img id="paperpage" alt="'+esc(p.label)+'">'+p.regions.map(([l,t,w,h])=>'<i style="left:'+l+'%;top:'+t+'%;width:'+w+'%;height:'+h+'%"></i>').join('')+'</div></div><div class="transcript">'+esc(p.quote)+'</div>','viewer');
 const img=$('paperpage');
 function position(){
 if(img!==$('paperpage'))return;
 const container=img.closest('.scanview');
 container.scrollTop=img.offsetHeight*p.regions[0][1]/100-container.clientHeight*.19;
 }
 img.onload=position;img.src=images[p.image]
}
function download(text,ext){
 let a=document.createElement('a'),url=URL.createObjectURL(new Blob([text],{type:ext==='json'?'application/json':'text/plain;charset=utf-8'}));
 a.href=url;a.download=(exportName||pid)+'-private-review-'+new Date().toISOString().slice(0,19).replace(/[T:]/g,'-')+'.'+ext;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),12000)
}
function past(ids){return ids.map(n=>{let [a,b,t]=prior[n-1];return '<div class="past"><b>'+n+'. '+esc(a)+'</b><div>'+esc(b)+'</div>'+(t?'<p class="words">'+esc(t)+'</p>':'')+'</div>'}).join('')}
function modal(title,html,cls=''){
 $('modalTitle').textContent=title;$('modalbody').innerHTML=html;$('modal').className=cls;
 if(!$('modal').open)$('modal').showModal();
 $('modalbody').scrollTop=0;$('modal').querySelector('.close').focus({preventScroll:true})
}
function details(title,content,show=false){return '<details'+(show?' open':'')+'><summary>'+esc(title)+'</summary>'+content+'</details>'}
function table(headers,rows,cls=''){return '<div class="over"><table class="'+cls+'"><thead><tr>'+headers.map(h=>'<th scope="col">'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map((d,i)=>i?'<td>'+d+'</td>':'<th scope="row">'+d+'</th>').join('')+'</tr>').join('')+'</tbody></table></div>'}

start();
