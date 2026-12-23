'use strict';
(()=>{
  let active;
  const clamp=n=>Math.max(0,Math.min(1,n));
  const beats=[4.1,4.85];
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');

  function mute(){
    active?.stopMusic?.();
    if(active)active.stopMusic=null;
  }
  function close(){
    if(!active)return;
    cancelAnimationFrame(active.frame);
    mute();
    window.removeEventListener('resize',resize);
    document.removeEventListener('visibilitychange',background);
    window.removeEventListener('pagehide',skip);
    document.removeEventListener('keydown',escape);
    active=null;
  }
  function escape(e){
    if(e.key==='Escape'&&!active.done)skip();
  }
  function background(){
    if(document.hidden)skip();
  }
  function skip(){
    if(!active)return;
    cancelAnimationFrame(active.frame);mute();render(9);
  }
  function resize(){
    const s=active;
    const ratio=Math.min(window.devicePixelRatio||1,2,1920/Math.max(s.el.clientWidth,s.el.clientHeight));
    s.w=s.el.clientWidth;s.h=s.el.clientHeight;
    s.canvas.width=Math.round(s.w*ratio);
    s.canvas.height=Math.round(s.h*ratio);
    s.ctx?.setTransform(ratio,0,0,ratio,0,0);
    render(s.elapsed);
  }

  function show(date,unlocks,points){
    const q=profile.quests;
    const n=q.titles.findIndex(t=>t.day===date);
    if(n<0)return actions.questOpen();
    const title=q.titles[n].name;
    // A replay always uses the original day's title, even after changing outfits.
    // Chest milestones can be reconstructed without writing a second receipt.
    const replay=unlocks===undefined;
    if(replay){
      const milestone=({1:15,5:16,10:17})[n+1];
      const badges=profile.achievements;
      unlocks=milestone&&badges[milestone]?.earnedAt!=null?[milestone]:[];
      if(milestone===17&&badges[14].earnedAt!=null&&badges[14].earnedAt===badges[17].earnedAt)unlocks.push(14);
    }
    // Save the Winter Crown for the final flourish if both arrive at once.
    const medals=unlocks.map(id=>profile.achievements[id]).filter(Boolean)
      .sort((a,b)=>Number(a.id===14)-Number(b.id===14));
    const medal=b=>btn('winterOpen:'+b.id,`${winterMedal(b.id,68)}
      <span><small>${replay?'Medal':'Medal unlocked'}</small>${esc(b.title)}</span>${icon('arrowRight',16)}`,'chest-medal');
    const name=names[kid];
    // Only a live receipt can announce a credit. Replay uses the saved title.
    const credit=!replay&&points>0;
    const receipt=credit?`<p class="chest-credit">${icon('star',20)}<b>+${pointText(points)}</b> · ${fmt(profile.points)} total</p>`:
      `<p>${q.title===title?'You’re wearing this title!':'Choose this title in My titles.'}</p>`;
    screen('chest',`<section class="chest-stage quest-reveal ${medals.length?'':'title-only'}" aria-label="Quest chest">
      <canvas aria-hidden="true"></canvas>
      <div class="chest-nav">${btn('questOpen',icon('arrowLeft',18)+' Quests','glass')}
        <div>${btn('chestSkip','Skip '+icon('arrowRight',16),'glass chest-skip')}${soundBtn()}</div>
      </div>
      <div class="chest-intro" aria-hidden="true"><p class="chest-eyebrow">${passDay(date)} · Daily quests</p>
        <h2>${name}’s treasure</h2></div>
      <div class="chest-heading"><p class="chest-eyebrow">${name}’s ${replay?'title · Replay':'new title'}</p>
        <h1>${esc(title)}</h1></div>
      <div class="chest-badges">${medals.map(medal).join('')}</div>
      <div class="chest-bottom">
        ${receipt}
        <div>${btn('chestReplay:'+date,icon('refresh',18)+' Replay','glass chest-again')}
        ${q.ready?btn('questOpen','Next chest '+icon('arrowRight',18),'primary'):btn('hub','Back home '+icon('arrowRight',18),'primary')}</div>
      </div>
      <span class="chest-sr" role="status"></span>
    </section>`);
    const el=$('.chest-stage'),canvas=el.querySelector('canvas');
    const ctx=canvas.getContext('2d');
    const s=active={el,canvas,ctx,elapsed:0,done:false,finish:medals.length?beats[medals.length-1]+.48:3.78,
      intro:$('.chest-intro'),heading:$('.chest-heading'),badges:[...el.querySelectorAll('.chest-medal')],
      bottom:$('.chest-bottom'),skip:$('.chest-skip'),status:$('.chest-sr'),
      message:`${replay?'Replay. ':''}${name} · ${title}. ${credit?pointText(points)+' added. '+pointText(profile.points)+' total. ':''}${medals.map(b=>b.title).join('. ')}`};
    s.status.textContent='Opening '+name+'’s chest';
    window.addEventListener('resize',resize);
    document.addEventListener('visibilitychange',background);
    window.addEventListener('pagehide',skip);
    document.addEventListener('keydown',escape);
    if(reduced.matches||!ctx||!window.paintTreasure||!window.treasureModel){
      s.elapsed=9;resize();
      bell([659,880]);
      return;
    }
    resize();
    s.skip.focus({preventScroll:true});
    if(sound&&audio)try{s.stopMusic=chestMusic(audio,medals.length)}catch(e){/* Silent devices still show every prize. */}
    const zero=performance.now();
    function tick(now){
      if(active!==s)return;
      const t=Math.max(0,(now-zero)/1000);
      if(reduced.matches)return skip();
      render(t);
      if(t<9)s.frame=requestAnimationFrame(tick);
    }
    s.frame=requestAnimationFrame(tick);
  }

  function pop(el,progress,distance){
    const p=clamp(progress);
    el.style.visibility=p?'visible':'hidden';
    el.style.opacity=clamp(p*3);
    const k=p-1;
    el.style.transform=`translateY(${distance*(1-p)**3}px) scale(${1+.63*(3*k*k*k+2*k*k)})`;
  }
  function render(t){
    const s=active;
    s.elapsed=t;
    if(s.ctx){
      try{paintTreasure(s.ctx,s.w,s.h,t,s.badges.length)}
      catch(err){
        s.ctx=null;
        s.canvas.hidden=true;
        console.warn('Chest artwork unavailable',err);
      }
    }
    if(s.done)return;
    const fade=clamp((t-2.03)/.27);
    s.intro.style.opacity=1-fade;
    s.intro.style.transform='translateY('+(-24*fade)+'px)';
    pop(s.heading,(t-3.04)/.41,s.h*.12);
    s.badges.forEach((badge,i)=>pop(badge,(t-beats[i]+.13)/.36,s.h*.23));
    pop(s.bottom,(t-s.finish+.24)/.24,25);
    if(t>=s.finish){
      s.done=true;
      const transfer=document.activeElement===s.skip;
      s.skip.hidden=true;
      s.status.textContent=s.message;
      if(transfer)s.bottom.querySelector('.primary').focus({preventScroll:true});
    }
  }
  window.treasure={show,close,mute};
  Object.assign(actions,{chestReplay:date=>show(date),chestSkip:skip});
})();
