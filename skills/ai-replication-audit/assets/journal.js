const papers=[...document.querySelectorAll('.entry')], find=document.querySelector('.find'), filters=[...document.querySelectorAll('button[data-group]')];
let group='all';
function apply(){
  const words=find.value.trim().toLocaleLowerCase().split(/\s+/);
  let visible=0;
  for(const el of papers){
    const content=el.textContent.toLocaleLowerCase();
    el.hidden=(group!=='all'&&!el.classList.contains(group))||!words.every(w=>content.includes(w));
    if(!el.hidden) visible++;
  }
  filters.forEach(btn=>btn.setAttribute('aria-pressed',String(group===btn.dataset.group)));
  document.querySelector('#found').textContent=visible+' of '+papers.length;
  document.querySelector('.empty').hidden=visible!==0;
  label();
}
function label(){
 const active=papers.filter(el=>!el.hidden);
 expand.disabled=!active.length;
 expand.textContent=active.length && active.every(el=>el.open)?'Collapse all':'Expand all';
}
const expand=document.getElementById('expand');
expand.onclick=()=>{
  const next=papers.some(el=>!el.hidden&&!el.open);
  papers.filter(el=>!el.hidden).forEach(el=>el.open=next);
  label();
};
papers.forEach(el=>el.addEventListener('toggle',label));
filters.forEach(btn=>btn.onclick=()=>{
  const next=btn.dataset.group;
  group=next.startsWith('stat-') && group===next?'all':next;
  apply();
});
find.addEventListener('input',apply);
document.querySelector('.reset').onclick=()=>{group='all';find.value='';apply();find.focus()};
document.querySelector('#print').onclick=()=>window.print();
const theme=document.getElementById('theme');
function dark(state){
  document.body.classList.toggle('dashboard-dark',state);
  theme.textContent=state?'Light mode':'Dark mode';
}
dark(window.matchMedia('(prefers-color-scheme: dark)').matches);
theme.onclick=()=>dark(!document.body.classList.contains('dashboard-dark'));
function jump(){
 const item=document.getElementById(location.hash.slice(1));
 if(item && item.id==='awaiting') item.open=true;
 if(item&&item.classList.contains('entry')){
  group='all';find.value='';apply();item.open=true;
  item.scrollIntoView({block:'start'});
  item.querySelector('summary').focus({preventScroll:true});
 }
}
window.addEventListener('hashchange',jump);
document.getElementById('waitLink')?.addEventListener('click',()=>{
 document.getElementById('awaiting').open=true;
});
apply();jump();

// The same explanations serve the overview, filters and individual papers.
const meanings=[
 ['button.stat-matched', 'The arithmetic checks out at the printed precision, or the matrix is mathematically possible.'],
 ['button.stat-explained', 'Rounding can account for the difference, or the paper explains why the figures differ.'],
 ['button.stat-question', 'A reporting question remains. Several questions can concern one paper. This alone leaves claim ratings unchanged.'],
 ['button.stat-conflict', 'A contradiction was confirmed after matching the methods, samples and measures.'],
 ['button.stat-unknown', 'A required detail is missing or the figures are too rounded to decide.'],
 ['.verdict.confirmed', 'The results support the claim as the authors stated it.'],
 ['.verdict.limited, [data-group="qualified"]', 'The main finding holds within limits. For example, a study can show a link without showing that one thing caused the other.'],
 ['.verdict.changed', 'Unsupported means the results don’t back a claim. A zero means no claims received this rating.'],
 ['.counts .unresolved', 'Open means there isn’t enough information in the paper to judge a claim.'],
 ['.verify, .flagText, [data-group="figures"]', 'A detail could use more context. Sample sizes can differ if people skip questions. This flag alone doesn’t lower the score.'],
 ['.unscored .verdict, [data-group="unscored"]', 'We summarised these publications without scoring any claims.']
];
let currentHint, hideTimer, hintY;
function closeHint(){
 clearTimeout(hideTimer);
 if(currentHint) currentHint.hidden=true;
 currentHint=null;
}
function leaveHint(){hideTimer=setTimeout(closeHint,160)}
for(const [i,[selector,explanation]] of meanings.entries()){
 const hint=document.createElement('div');
 hint.id='meaning-'+i;
 hint.className='scoreHint';
 hint.setAttribute('role','tooltip');
 hint.hidden=true;
 hint.textContent=explanation;
 document.body.append(hint);
 hint.onpointerenter=()=>clearTimeout(hideTimer);
 hint.onpointerleave=leaveHint;
 for(const el of document.querySelectorAll(selector)){
  el.setAttribute('aria-describedby',hint.id);
  // Keep repeated scores out of the tab order. Each definition is reachable at the top.
  if(el.matches('.counts .verdict, span.flagText')) el.tabIndex=0;
  function showHint(){
   closeHint();
   const r=el.getBoundingClientRect();
   currentHint=hint;
   hintY=window.scrollY;
   hint.hidden=false;
   const x=r.left+(r.width-hint.offsetWidth)/2;
   const above=r.top-hint.offsetHeight-9;
   hint.style.left=Math.max(12,Math.min(x,document.documentElement.clientWidth-hint.offsetWidth-12))+'px';
   hint.style.top=(above>=8?above:r.bottom+9)+'px';
  }
  el.onpointerenter=e=>{if(e.pointerType!=='touch')showHint()};
  el.onpointerleave=e=>{if(e.pointerType!=='touch')leaveHint()};
  el.onfocus=()=>{if(el.matches(':focus-visible'))showHint()};
  el.onblur=closeHint;
  el.addEventListener('click',e=>{
   if(e.pointerType==='touch' || e.pointerType==='pen'){
    if(el.closest('summary'))e.preventDefault();
    showHint();
   }
  });
 }
}
document.addEventListener('pointerdown',e=>{
 if(!e.target.closest('[aria-describedby],.scoreHint'))closeHint();
});
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeHint()});
window.addEventListener('scroll',()=>{if(window.scrollY!==hintY)closeHint()});
window.addEventListener('resize',closeHint);

const typeChoice=document.getElementById('journalFont');
function setFont(){document.body.dataset.font=typeChoice.value}
typeChoice.addEventListener('change',setFont);
setFont();
