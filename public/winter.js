'use strict';
(function(){
  const tier=id=>['Bronze','Silver','Gold'][id>=15?id-15:Math.floor(id/5)];
  const wonAlready=b=>b.earnedAt!=null;
  const total=list=>list.filter(wonAlready).length;
  const progress=b=>`${b.current} / ${b.target}`;
  const earned=b=>new Date(1000*b.earnedAt).toLocaleDateString('en-US',{month:'short',day:'numeric'});
  const closest=list=>list.filter(b=>!wonAlready(b)&&b.id!==14)
    .sort((a,b)=>Number(!!a.today)-Number(!!b.today)||b.current/b.target-a.current/a.target)[0]||list[14];

  function link(){
    const list=profile.achievements;
    if(!list)return '';
    const latest=list.filter(wonAlready).sort((a,b)=>b.earnedAt-a.earnedAt)[0];
    return btn('winterOpen',winterMedal(latest?.id??0,49)+`<span>Achievements<small>${total(list)} of ${list.length} medals</small></span>`+icon('arrowRight',17),'winter-link');
  }
  function won(s){
    if(!s.newMedals?.length)return '';
    const list=s.newMedals.map(id=>profile.achievements[id]);
    return btn('winterOpen:'+list[0].id,`<span class="winter-burst">${list.map(b=>winterMedal(b.id,60)).join('')}</span>
      <span><small>${list.length>1?'Medals unlocked!':'Medal unlocked!'}</small>${list.map(b=>esc(b.title)).join(' & ')}</span>${icon('arrowRight',18)}`,
      'winter-won','aria-live="polite"');
  }
  function parent(k){
    const list=k.achievements;
    if(!list)return '';
    return `<details class="p-box winter-parent"><summary>Winter achievements · ${total(list)} of ${list.length}</summary>
      ${list.map(b=>`<div>${winterMedal(b.id,43)}<span><b>${esc(b.title)}</b><small>${esc(b.goal)}</small></span>
       <strong>${wonAlready(b)?'✓ '+earned(b):progress(b)}</strong></div>`).join('')}</details>`;
  }
  function tile(b){
    const done=wonAlready(b);
    const label=b.title+' · '+(done?'Earned '+earned(b):progress(b));
    return btn('winterPick:'+b.id,`<span class="winter-token">${winterMedal(b.id,76)}<i>${icon(done?'check':'lock',13)}</i></span>
      <b>${esc(b.title)}</b><small>${done?'Earned':progress(b)}</small>`,
      'winter-tile '+(done?'complete':'collecting'),`aria-label="${esc(label)}" aria-pressed="false"`);
  }
  function shelf(list){
    const id=list[0].id;
    return `<section class="winter-shelf tier-${id}"><h2>${id===15?'Daily quests':tier(id)}<span></span><small>${total(list)} / ${list.length}</small></h2>
      <div class="winter-grid">${list.map(tile).join('')}</div></section>`;
  }
  function nextStep(b){
    if(wonAlready(b))return {info:'Earned '+earned(b),label:'Next goal',action:'winterNext'};
    if(b.id===14)return {info:'Each medal brings you closer.',label:'Find a goal',action:'winterNext'};
    if(b.id>=15)return {info:profile.quests.ready?'Your chest is ready!':'Three quests unlock a chest.',label:'Daily quests',action:'questOpen'};
    if(b.today)return {info:'Today counts! Try again on another day.',label:'Next goal',action:'winterNext'};
    let info='',label='Practice',action='winterGo:math';
    if(b.cleared){
      if(kid==='fox'){
        const left=Array.from({length:12},(_,i)=>i+1).filter(n=>!b.cleared.includes(n));
        info='Still to master · '+left.map(n=>'×'+n).join('  ');
        label='Try ×'+left[0];action='winterGo:tables:'+left[0];
      }else{
        const track=b.id===10?'math':'reading';
        const left=profile[track].levels.filter(l=>!l.locked&&!b.cleared.includes(l.id)&&(track==='reading'||l.id>=35));
        const level=left[0]?.id||profile[track].current;
        info=left.length?'Next up · '+left[0].title:'Keep unlocking lessons.';
        label=trackName(track)+' '+level;action='winterGo:'+track+':'+level;
      }
    }else if(b.id===3&&profile.popQuiz){
      if(profile.popQuiz.state==='closed')return {info:'A new quiz opens Monday.',label:'Next goal',action:'winterNext'};
      label='Quiz';action='popInvite';
    }else if(b.id===4){
      label='Try puzzles';action='finishOpen';
    }else{
      if(b.remaining)info='Left today · '+b.remaining.map(trackName).join(', ');
      const track=b.remaining?.[0]||({2:'typing',7:kid==='fox'?'fractions':'reading',8:'chess',11:'fractions',12:'typing',13:'chess'})[b.id]||'math';
      label=trackName(track);action='winterGo:'+track;
    }
    if(profile.active)return {info,label:'Resume round',action:'resume'};
    return {info,label,action};
  }
  function select(id,scroll=true){
    const b=profile.achievements[Number(id)];
    const {info,label,action}=nextStep(b);
    const done=wonAlready(b), all=total(profile.achievements)===profile.achievements.length;
    const el=$('#winter-focus');
    el.innerHTML=`<div class="winter-shine">${winterMedal(b.id,124)}</div>
      <div class="winter-copy"><small>${tier(b.id)} · ${done?'Unlocked':progress(b)}</small>
      <h2>${esc(b.title)}</h2><p>${esc(b.goal)}</p>
      ${done?'':meter(b.current/b.target)}${info?`<p class="winter-note">${esc(info)}</p>`:''}
      <div class="actions">${btn('winterHear',icon('sound',17)+' Listen','winter-hear')}
      ${all?'':btn(action,label+icon('arrowRight',16),'primary')}</div></div>`;
    for(const t of root.querySelectorAll('.winter-tile'))t.setAttribute('aria-pressed',String(t.dataset.go==='winterPick:'+b.id));
    if(scroll)el.scrollIntoView({block:'nearest'});
  }
  async function open(id){
    profile=await api('/api/profile?kid='+kid);
    const list=profile.achievements, count=total(list);
    page('Winter achievements',`<div class="winter-summary">
      ${portrait(kid)}<b>${names[kid]}</b>${meter(count/list.length)}<strong>${count} of ${list.length}</strong></div>
      <section id="winter-focus" aria-live="polite"></section>
      <p class="winter-guide">Tap a medal to see its goal.</p>
      ${[0,5,10].map(i=>shelf(list.slice(i,i+5))).join('')}
      ${shelf(list.slice(15))}
      <p class="winter-guide">Practice rounds need at least 5 questions. Days don’t have to be in a row.</p>
      ${btn('hub','Back home','soft')}`,'winter-room');
    select(id??closest(list).id,false);
  }
  function next(){
    const list=profile.achievements.filter(b=>!wonAlready(b)&&b.id!==14);
    const current=Number($('.winter-tile[aria-pressed=true]').dataset.go.split(':')[1]);
    const active=list.filter(b=>!b.today);
    const choices=active.length?active:list;
    select((choices.find(b=>b.id>current)||choices[0]||profile.achievements[14]).id);
  }
  function go(track,level){
    if(profile.active)return resumePrompt();
    if(track==='tables'){subject='math';return actions.flashcards(Number(level));}
    subject=track;
    return pickLesson(level||profile[track].current,'all');
  }
  Object.assign(actions,{
    winterOpen:open,winterPick:select,winterNext:next,winterGo:go,
    winterHear:()=>say(Array.from(root.querySelectorAll('.winter-copy h2,.winter-copy p'),el=>el.textContent).join('. '))
  });
  window.winter={link,won,parent};
})();
