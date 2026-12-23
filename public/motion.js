'use strict';
// Only the illustration moves. The score, entered answers and lesson step stay in place.
window.showModel = function(model, {before='',target='',automatic=true}={}){
  if(!model || !Element.prototype.animate)return;
  const lesson=model.classList.contains('ls-model');
  const all=q=>Array.from(model.querySelectorAll(q));
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const cues=[];
  const pop=[{opacity:0,transform:'scale(.55)'},{opacity:1,transform:'scale(1.1)',offset:.7},{opacity:1,transform:'scale(1)'}];
  const reveal=[{opacity:0,transform:'translateY(8px)'},{opacity:1,transform:'none'}];
  const glow=[{boxShadow:'0 0 0 0 #ed9c1300'},{boxShadow:'0 0 0 5px #f8ae28',offset:.24},{boxShadow:'0 0 0 5px #f8ae28',offset:.75},{boxShadow:'0 0 0 0 #ed9c1300'}];
  let end=0;
  function cue(node,frames,delay,duration=490,fill='backwards'){
    if(!node)return;
    cues.push(()=>node.animate(frames,{delay,duration,fill,easing:'ease-out'}));
    end=Math.max(end,delay+duration);
  }
  // Appear in reading order. Leave a gap between groups so children can count.
  function sequence(nodes,spacing){
    let start=80;
    nodes.forEach((n,i)=>{
      if(i && (n.parentElement!==nodes[i-1].parentElement||
        n.matches('.gold,.second,.extra')!==nodes[i-1].matches('.gold,.second,.extra')))start+=540;
      if(!n.matches('.gone'))cue(n,pop,start,350);
      start+=spacing;
    });
  }
  sequence(all('.ls-array>div,.counters>div'),400);
  sequence(all('.bundles .block-group'),360);
  sequence(all('.number-trail b'),420);
  sequence(all('.wb-token'),230);
  all('.wb-join').forEach(el=>cue(el,reveal,end+90));
  const hops=all('.wb-step');
  if(model.querySelector('.wb-before'))hops.reverse();
  hops.forEach((el,i)=>cue(el,glow,i*250,310,'none'));
  all('.wb-cut').forEach(el=>cue(el,pop,end+20));
  const stars=all('.ls-stars i,.stars button');
  sequence(stars,stars.length>10?190:310);
  // For subtraction show the starting set in full, then cross out each removed star.
  const gone=stars.filter(el=>el.matches('.gone'));
  const from=end+700;
  gone.forEach((el,i)=>{
    const full=el.cloneNode(true);
    full.classList.remove('gone');
    full.classList.add('before-cross');
    full.setAttribute('aria-hidden','true');
    full.removeAttribute('data-go');
    if(full.tagName==='BUTTON')full.disabled=true;
    full.tabIndex=-1;
    el.parentElement.insertBefore(full,el);
    const pos=stars.filter(s=>s.parentElement===el.parentElement).indexOf(el), cols=Number(model.style.getPropertyValue('--cols'))||5;
    for(const node of [el,full]){
      node.style.gridColumn=String(1+pos%cols);
      node.style.gridRow=String(1+Math.floor(pos/cols));
    }
    // The crosses are very last, after the bright starting group.
    cue(full,[{opacity:1},{opacity:0}],from+500*i,260);
    cue(el,[{opacity:0},{opacity:1}],from+500*i,380);
  });
  const line=model.querySelector('.ls-line');
  if(line){
    const start=line.querySelector('.here'), finish=line.querySelector('.there')||start.previousElementSibling;
    const hop=document.createElement('i');hop.className='hop';start.append(hop);
    const dx=finish.offsetLeft-start.offsetLeft;
    cue(hop,[{transform:'translateX(0)',opacity:1},{transform:'translate('+dx/2+'px,-23px)',opacity:1},{transform:'translateX('+dx+'px)',opacity:1},{transform:'translateX('+dx+'px)',opacity:0}],500,1500);
    cue(finish,glow,1500,1100,'none');
  }
  const parts=all('.ls-bond b,.ls-bond i,.ls-bar b,.ls-bar i,.story-bar b,.story-bar i,.bond i');
  parts.forEach((el,i)=>cue(el,i===0?reveal:pop,i*630));
  const digits=all('.ls-columns b');
  if(digits.length){
    const source=document.createElement('div');source.innerHTML=before;
    const prior=Array.from(source.querySelectorAll('.ls-columns b'),e=>e.textContent);
    const changes=digits.filter((d,i)=>prior[i]!=null && prior[i]!==d.textContent);
    // The place we trade FROM changes before the one receiving the trade.
    if(changes.length===2 && Number(changes[0].textContent)>Number(prior[digits.indexOf(changes[0])]))changes.reverse();
    if(!changes.length)digits.forEach((d,i)=>cue(d,pop,i*600));
    changes.forEach((d,i)=>{
      const previous=document.createElement('em'),value=document.createElement('span');
      previous.className='was';previous.textContent=prior[digits.indexOf(d)];previous.setAttribute('aria-hidden','true');
      value.className='now-value';value.textContent=d.textContent;
      d.replaceChildren(previous,value);
      const at=700+i*850;
      cue(d,glow,at-420,1150,'none');
      cue(previous,[{opacity:1},{opacity:0,transform:'translateY(-10px)'}],at,240);
      cue(value,reveal,at+150,430);
    });
  }
  const divide=model.querySelector('.ls-div');
  if(divide){
    const quotient=divide.querySelector('b'), dividend=divide.querySelector('i');
    const at=quotient.textContent.replaceAll('·','').length-1;
    [quotient,dividend].forEach((n,i)=>{
      const s=n.textContent;
      n.innerHTML=esc(s.slice(0,at))+'<u>'+esc(s[at])+'</u>'+esc(s.slice(at+1));
      const focus=n.querySelector('u');
      if(i===0)cue(focus,[{opacity:0},{opacity:1}],950);
      cue(focus,glow,i===1?80:1000,1000,'none');
    });
  }
  all('.ls-sum').forEach(el=>cue(el,reveal,end+130));
  if(target){
    const caps=all('.ls-keyboard span,.ls-keyboard button');
    const letters=all('.ls-word i');
    const press=[{background:'#ffcf57',transform:'translateY(2px)'},{background:'#ffe597',transform:'translateY(0)'}];
    Array.from(target).forEach((c,i)=>{
      const key=c===' '?'Space':shiftedKeys[c]||c.toUpperCase();
      if(c!==c.toLowerCase()||shiftedKeys[c])cue(caps.find(k=>k.textContent==='Shift'),press,i*820,740,'none');
      cue(caps.find(k=>k.textContent===key),press,i*820+140,570,'none');
      cue(letters[i],glow,i*820+140,570,'none');
    });
  }
  if(model.querySelector('.ls-editor'))cue(model.querySelector('.ls-lit'),glow,150,1100,'none');
  if(!cues.length)return;
  const tools=document.createElement('div');tools.className='show-again';
  tools.innerHTML='<button type="button" class="inline-link replay-model">'+icon('refresh',17)+(lesson?' Replay':' Replay picture')+'</button><button type="button" class="inline-link pause-model" hidden>Pause</button>';
  (lesson?$('.ls-progress'):$(".help")).append(tools);
  const [play,toggle]=tools.children;
  let live=[],paused=false;
  function focus(){
    const el=model.querySelector('.ls-editor[tabindex]')||$('#number');
    if(el&&!el.disabled)el.focus({preventScroll:true});
    else if(target)document.activeElement.blur();
  }
  function run(){
    live.forEach(a=>{a.onfinish=null;a.cancel();});
    live=cues.map(create=>create());
    paused=false;toggle.hidden=false;toggle.textContent='Pause';
    const last=live.reduce((a,b)=>a.effect.getComputedTiming().endTime>b.effect.getComputedTiming().endTime?a:b);
    last.onfinish=()=>{toggle.hidden=true;};
  }
  play.onclick=()=>{run();focus();};
  toggle.onclick=()=>{
    paused=!paused;
    live.forEach(a=>{if(a.playState!=='finished')paused?a.pause():a.play();});
    toggle.textContent=paused?'Play':'Pause';
    focus();
  };
  if(automatic&&!reduced)run();
};
