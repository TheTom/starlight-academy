'use strict';
(()=>{
  const current=()=>profile.quests;
  const reward=q=>pointText(q.chestPoints)+' and a title';
  const title=()=>current()?.title?`<small class="quest-title">${icon('star',14)}${esc(current().title)}</small>`:'';
  const stars=n=>`<span class="quest-stars" aria-hidden="true">${[1,2,3].map(i=>
    `<i class="${i<=n?'lit':''}">${icon('star',19)}</i>`).join('')}</span>`;
  function link(){
    const q=current();
    if(!q)return '';
    const line=q.ready?'Chest ready · '+pointText(q.chestPoints):q.completed===3?'All done today':q.heading;
    return btn('questOpen',`${q.ready?questChest(54):questFox(54)}
      <span><b>Daily quests</b><small>${esc(line)}</small></span>
      ${stars(q.completed)}<strong>${q.completed}/3</strong>${icon('arrowRight',19)}`,
      'quest-link'+(q.ready?' quest-ready':''));
  }
  function won(s){
    const n=s.questCompleted;
    if(!n)return '';
    return btn('questOpen',`${n===3?questChest(48):questFox(48)}
      <span><small>Daily quests · ${n} of 3</small><b>${n===3?'Your chest is ready!':'Quest complete!'}</b></span>
      ${icon('arrowRight',20)}`,'quest-link quest-ready','aria-live="polite"');
  }
  function parent(k){
    const q=k.quests;
    if(!q)return '';
    return `<details class="p-box quest-parent">
      <summary>Daily quests · ${q.completed} of 3${q.ready?' · Chest ready':''}</summary>
      <p>${passDay(q.date)} · ${esc(q.heading)} · ${q.opened} ${q.opened===1?'chest':'chests'} opened · ${pointText(q.chestPoints)} per chest${q.title?' · '+esc(q.title):''}</p>
      ${q.tasks.map(t=>`<div><span>${esc(t.goal)}</span><b>${t.done?'✓ Done':t.current?t.current+'%':'To do'}</b></div>`).join('')}
      </details>`;
  }
  function row(t,i){
    const best=!t.done&&t.current?`<small>Best today · ${t.current}%</small>`:'';
    return `<li class="${t.done?'complete':''}">
      <span class="quest-mark">${trackIcon(t.subject)}<i>${t.done?icon('check',12):'!'}</i></span>
      <div><h3>${esc(t.name)}</h3><p>${esc(t.goal)}</p>${best}</div>
      ${t.done?`<b>${icon('check',17)} Done</b>`:btn('questPlay:'+i,'Go '+icon('arrowRight',16),'primary',
        'aria-label="Start '+esc(t.name)+' · '+esc(t.goal)+'"')}
    </li>`;
  }
  function prize(q){
    const collected=q.titles.some(t=>t.day===q.date);
    const ready=q.ready;
    const label=ready?passDay(ready)+' chest':collected?'Chest opened!':'Treasure chest';
    const note=ready?(q.waiting>1?q.waiting+' chests ready. ':'')+reward(q)+' inside!':
      collected?'You got '+reward(q)+'!':'Finish all 3 for '+reward(q)+'.';
    return `<div class="quest-prize ${ready?'quest-ready':''}">
      ${questChest(77,!ready&&collected)}
      <div><h3>${label}</h3><small>${note}</small></div>
      ${ready?btn('questClaim:'+ready,'Open chest','primary'):collected?icon('check',25):icon('lock',22)}
    </div>`;
  }
  function badge(q){
    const b=profile.achievements.slice(15).find(m=>m.earnedAt==null)||profile.achievements[17];
    return btn('winterOpen:'+b.id,`${winterMedal(b.id,54)}<span><small>${b.earnedAt?'Medal earned':'Next medal'}</small>
       <b>${esc(b.title)}</b></span><strong>${q.opened}${b.earnedAt?'':' / '+b.target} ${b.target===1?'chest':'chests'}</strong>${icon('arrowRight',15)}`,'quest-medal');
  }
  function titles(q){
    if(!q.opened)return '';
    return `<details class="quest-titles"><summary>My titles · ${q.opened}</summary>
      <p>Pick a title to wear under your name.</p>
      ${q.titles.slice().reverse().map(t=>`<div class="quest-title-row">
        ${btn('questEquip:'+t.day,`${icon(t.name===q.title?'check':'star',17)}${esc(t.name)}<small>${passDay(t.day)}</small>`,
          'quest-name','aria-pressed="'+(t.name===q.title)+'"')}
        ${btn('chestReplay:'+t.day,icon('refresh',18),'quest-rewind',
          'aria-label="Replay '+esc(t.name)+' opening" title="Replay opening"')}
      </div>`).join('')}</details>`;
  }
  function board(){
    const q=current();
    page('Daily quests',`<div class="quest-scene">
      ${questFox(119)}
      <div><small>Pip the fox · ${passDay(q.date)}</small><h2>${esc(q.heading)}</h2>
      <p>${esc(q.completed===3?q.ending:q.story)}</p></div>
      </div>
      <div class="quest-count">${stars(q.completed)}<b>${q.completed} of 3</b>
        ${btn('questHear',icon('sound',19)+' Listen','inline-link')}</div>
      <ul class="quest-tasks">${q.tasks.map(row).join('')}</ul>
      ${prize(q)}
      ${q.opened?btn('chestReplay:'+q.titles[q.opened-1].day,icon('refresh',17)+' Replay opening','inline-link quest-replay'):''}
      ${badge(q)}${titles(q)}
      <p class="quest-tip">Play in any order. Scored rounds need 5 or more answers. New quests arrive at midnight. Earned chests stay here.</p>
      ${btn('hub','Back home','soft')}`,'quest-board');
  }
  async function open(){
    // Warm the local landscape while the quest board is open.
    const sky=new Image();
    sky.src='chest-sky.svg';
    profile=await api('/api/profile?kid='+kid);
    board();
  }
  function hear(){
    const q=current();
    const tasks=q.tasks.filter(t=>!t.done).map(t=>t.name+'. '+t.goal).join(' ');
    say('Pip the fox. '+q.heading+'. '+(tasks?q.story+' '+tasks:q.ending)+
      (q.ready?' Tap Open chest to get '+reward(q)+'.':tasks?' Finish all three for '+reward(q)+'.':''));
  }
  async function play(i){
    const day=current().date;
    profile=await api('/api/profile?kid='+kid);
    const q=current(),t=q.tasks[i];
    if(day!==q.date||t.done)return board();
    if(profile.active)return resumePrompt();
    subject=t.subject;
    if(t.kind==='moves')return firstMoves.next();
    if(t.kind==='flash'){
      const tables=profile.achievements[10].cleared;
      return actions.flashcards(Array.from({length:12},(_,n)=>n+1).find(n=>!tables.includes(n))||13);
    }
    let level=profile[subject].current;
    if(t.kind==='reading'){
      // Rotate short, unlocked stories so the daily never requires a harder text.
      const stories=profile.reading.levels.filter(l=>!l.locked&&l.id<=6);
      level=stories[(Math.floor(Date.parse(day)/86400000))%stories.length].id;
    }
    return choose('level',level,'questOpen');
  }
  async function claim(date){
    const result=await api('/api/quests/open',{kid,date});
    profile=result.profile;
    treasure.show(date,result.newMedals,result.points);
  }
  async function equip(date){
    const result=await api('/api/quests/title',{kid,date});
    profile=result.profile;
    const top=window.scrollY;
    board();
    $('.quest-titles').open=true;
    window.scrollTo(0,top);
    notify('Now wearing '+current().title+'!');
  }
  let timer;
  function watch(view){
    clearTimeout(timer);
    if(!profile?.quests||!(view==='hub'||$('.quest-board,.winter-room')))return;
    const day=current().date;
    const refresh=()=>{
      if(busy){timer=setTimeout(refresh,300);return;}
      if(!profile||current()?.date!==day)return;
      const medal=$('.winter-tile[aria-pressed=true]');
      task($('.quest-board')?open:medal?()=>actions.winterOpen(medal.dataset.go.split(':')[1]):refreshHub);
    };
    timer=setTimeout(refresh,Math.max(1000,current().resetsAt*1000-Date.now()+500));
  }
  Object.assign(actions,{questOpen:open,questHear:hear,questPlay:play,questClaim:claim,questEquip:equip});
  window.dailyQuests={link,title,won,parent,watch};
})();
