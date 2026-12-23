'use strict';
const root = document.querySelector('#app');
const $ = selector => document.querySelector(selector);
const esc = value => String(value).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const names = {bear:'Bear',fox:'Fox'};
const grades = {bear:'Kindergarten',fox:'Grade 3'};
let packCounts = {};
const matchup = () => names.fox+' vs '+names.bear;
const shiftedKeys={'!':'1','?':'/',':':';','"':"'",'@':'2','#':'3','$':'4','%':'5','^':'6','&':'7','*':'8','(':'9',')':'0','_':'-','+':'='};
const paths = {
  chess:'M5 3h3v3h3V3h2v3h3V3h3v6l-3 2 1 6 2 1v3H5v-3l2-1 1-6-3-2ZM8 11h8M7 17h10',
  fractions:'M12 2v10h10A10 10 0 1 1 12 2Zm4 0v6h6a8 8 0 0 0-6-6Z',
  gamepad:'M8 6h8c3 0 4 3 5 8s-1 7-4 4l-2-2H9l-2 2c-3 3-5 1-4-4s2-8 5-8Zm0 3v4m-2-2h4m5 1h.1m2-2h.1',
  tv:'M4 4h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Zm6 4 5 3-5 3Zm-2 13h8',
  cone:'M7 12l5 10 5-10M6 12a2.5 2.5 0 0 1 0-5 6.1 6.1 0 0 1 12 0 2.5 2.5 0 0 1 0 5Z',
  arrowLeft:'M20 12H4m7-7-7 7 7 7', arrowRight:'M4 12h16m-7-7 7 7-7 7', arrowDown:'M12 4v16m-7-7 7 7 7-7',
  lock:'M6 10h12a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2Zm1 0V7a5 5 0 0 1 10 0v3m-5 5v2',
  gift:'M2 8h20v5H2zM4 13v8h16v-8m-8-5v13m0-13C4 8 4 2 7 2s5 6 5 6 2-6 5-6 3 6-5 6Z',
  close:'M6 6l12 12M6 18 18 6', check:'M4 12l5 5L20 6', plus:'M12 4v16M4 12h16',
  math:'M2 6h8M6 2v8m8-4h8M3 15l6 6m0-6-6 6m11-5h8m-8 4h8',
  keyboard:'M4 5h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2Zm2 4h.1m3.9 0h.1m3.9 0h.1m3.9 0h.1M6 12.4h.1m3.9 0h.1m3.9 0h.1m3.9 0h.1M8 16h8',
  clock:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM12 7v5l3 2',
  edit:'M3 21l5-1L21 7l-4-4L4 16zM14 6l4 4', trash:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15m-8 4v7m4-7v7',
  chart:'M4 20V10m8 10V4m8 16v-7', pin:'M15 15a7 7 0 1 0-6-6L2 16v6h5v-4h4zM16 8h.1',
  book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
  refresh:'M3 4v6h6M3.3 10a9 9 0 1 1 1.5 7',
  heart:'M12 21 3.5 12C-2 5 7 0 12 6c5-6 14-1 8.5 6Z',
  mix:'M3 6h3c6 0 6 12 12 12h3m-4-4 4 4-4 4M3 18h3q2 0 3-2m6-8q1-2 3-2h3m-4-4 4 4-4 4',
  sound:'M3 9h4l5-4v14l-5-4H3Zm13 0a5 5 0 0 1 0 6m3-9a9 9 0 0 1 0 12',
  mute:'M3 9h4l5-4v14l-5-4H3Zm13 0 6 6m0-6-6 6',
  bulb:'M9 17c0-4-4-4-4-9A7 7 0 0 1 19 8c0 5-4 5-4 9Zm1 4h4',
  map:'M2 5l7-3 6 3 7-3v17l-7 3-6-3-7 3ZM9 2v17m6-14v17',
  star:'M12 2l3.15 6.45 7.15 1-5.2 5.05 1.25 7L12 18.2 5.65 21.5l1.25-7-5.2-5.05 7.15-1Z',
  play:'M6 4q0-2 2-1l13 8q1 1 0 2L8 21q-2 1-2-1Z',
  spark:'M12 0Q13 10 22 12 13 13 12 24 11 13 2 12 11 10 12 0',
  sun:'M6 12a6 6 0 1 1 12 0 6 6 0 1 1-12 0M12 1v2m0 18v2M1 12h2m18 0h2M4 4l1 1m14 14 1 1M4 20l1-1M19 5l1-1'
};
function icon(name,size=22) {
  return `<svg class="i-${name}" width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true" fill="${['star','play','spark'].includes(name)?'currentColor':'none'}" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="${name==='spark'?0:2.25}"><path d="${paths[name]}"/></svg>`;
}
function btn(action, text, cls='soft', extra='') {
  return `<button type="button" data-go="${action}" class="${cls}" ${extra}>${text}</button>`;
}
function portrait(id){ return `<img src="art/${id}.webp" alt="" draggable="false">`; }
function meter(n){ return `<div class="meter"><span style="width:${Math.min(n,1)*100}%"></span></div>`; }
const plural = (n,word) => n+' '+word+(n===1?'':'s');
const tracks = () => ['math','typing',kid==='fox'?'fractions':'reading','chess'];
const trackIcon = s => icon(({typing:'keyboard',reading:'book'})[s]||s,24);
const trackName = s => s[0].toUpperCase()+s.slice(1);
let profile, kid, subject='math', round=null, sound=true, audio, busy=false, view='', noticeTimer;
try { sound=localStorage.getItem('chimes')!=='off'; } catch(e){}
function bell(notes=[660],volume=.045){
  if(!sound) return;
  try {
    if (!audio) audio=new (window.AudioContext||window.webkitAudioContext)();
    if(audio.state==='suspended') audio.resume();
    notes.forEach((hz,i)=>{
      const t=audio.currentTime+.09*i, osc=audio.createOscillator(), gain=audio.createGain();
      osc.frequency.value=hz;
      gain.gain.setValueAtTime(0,t);
      gain.gain.linearRampToValueAtTime(volume,t+.012);
      gain.gain.exponentialRampToValueAtTime(.0001,t+.44);
      osc.connect(gain); gain.connect(audio.destination); osc.start(t); osc.stop(t+.46);
    });
  } catch(e){}
}
function soundBtn(){return btn('sound',icon(sound?'sound':'mute',22),'glass round-btn',`aria-label="${sound?'Mute':'Enable'} sounds"`);}
function say(text){
  const synth=window.speechSynthesis;
  const voice=synth && synth.getVoices().find(v=>v.localService && /^en[-_]/i.test(v.lang));
  if(!voice){notify('No local English voice is available on this computer.');return;}
  synth.cancel();
  const spoken=text.replace(/(^|\s)\?(?=[\s,]|$)/g,'$1what')
    .replaceAll('−',' minus ').replaceAll('×',' times ').replaceAll('÷',' divided by ')
    .replaceAll('+',' plus ').replaceAll('=',' equals ');
  const phrase=new SpeechSynthesisUtterance(spoken);
  phrase.voice=voice; phrase.rate=.83; synth.speak(phrase);
}
function notify(message){
  const n=$('#notice'); n.textContent=message;
  clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>n.textContent='',4700);
}
async function api(path, body){
  const controller=new AbortController(), timeout=setTimeout(()=>controller.abort(),10000);
  try {
    const resp=await fetch(path,{credentials:'same-origin',cache:'no-store',signal:controller.signal,
      ...(body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})});
    const data=await resp.json();
    if(!resp.ok) throw Object.assign(new Error(data.error||'Please try again.'),{status:resp.status});
    const quiz=data.popQuiz||data.result?.popQuiz;
    if(quiz?.refreshIn)quiz.refreshAt=Date.now()+1000*quiz.refreshIn;
    else if(quiz?.endsAt)quiz.refreshAt=quiz.endsAt*1000;
    return data;
  }catch(err){
    if(err.status)throw err;
    throw new Error('Can’t reach the server. Check your Wi-Fi and try again.');
  }finally{clearTimeout(timeout);}
}
async function task(fn){
  if(busy)return;
  busy=true; root.setAttribute('aria-busy','true');
  try {await fn();}
  catch(err){
    notify(err.message);
    if(err.status===409 && kid) {
      try{await refreshHub();}catch(e){home();}
    }
  }finally {busy=false; root.removeAttribute('aria-busy');}
}
function screen(type, content) {
  window.treasure?.close();
  if(window.speechSynthesis)window.speechSynthesis.cancel();
  view=type; document.body.dataset.view=type; root.innerHTML=content;
  clearTimeout(quizTimer);
  window.dailyQuests?.watch(type);
  if(type==='hub'||$('.pop-page, .rewards'))watchQuiz();
  window.scrollTo(0,0);
}
function home(){
  kid=null;profile=null;round=null;subject='math';
  screen('home',`<section class="welcome">
    <nav class="top">${soundBtn()}${btn('parent',icon('lock',18)+' Parents','glass')}</nav>
    <div class="welcome-inner">
      <div class="brand">
        <h1 aria-label="Starlight">Starl<span>ı${icon('spark',38)}</span>ght</h1>
        <div class="subtitle"><i></i>Academy<i></i></div>
        <div class="sprinkles" aria-hidden="true">${[28,15,12,13,27,16].map(x=>icon('spark',x)).join('')}</div>
      </div>
      <h2>Who’s playing?</h2>
      <div class="players">${Object.keys(names).map(id=>btn('kid:'+id,
        `${portrait(id)}<span><b>${names[id]}<small>${grades[id]}</small></b><i>${icon('arrowRight',27)}</i></span>`,'player '+id)).join('')}
      </div>
    </div>
  </section>`);
  if(window.speechSynthesis) window.speechSynthesis.getVoices();
}
function nav(back='home',label='Players'){
  return `<nav class="top">${btn(back,icon('arrowLeft',20)+label,'glass')}
    <div>${btn('rewards',icon('star',19)+fmt(profile.points)+'<i></i>'+icon('gift',21)+'<span class="optional">Rewards</span>','glass purse','aria-label="Rewards, '+profile.points+' points"')}${soundBtn()}</div></nav>`;
}
const modeNames={review:'Review',mix:'Mix it up',timed:'Time trial',drill:'Practice'};
function activity(r){
  if(r.mode==='pop')return 'game time pop quiz';
  if(r.mode==='prep')return 'Quiz practice';
  if(r.mode==='level')return 'Level '+r.level;
  if(r.mode==='flash')return r.level===13?'Mixed tables quiz':'× '+r.level+' quiz';
  if(r.mode==='checkpoint')return 'Checkpoint · '+r.level;
  if(r.mode==='drill')return profile[r.subject].drills[r.level-1].title;
  return modeNames[r.mode];
}
function applyReward({balance,earned,walletVersion}){
  Object.assign(profile,{points:balance,earned,walletVersion});
}
async function refreshHub(){
  profile=await api('/api/profile?kid='+kid);
  if(profile.active)subject=profile.active.subject;
  hub();
}
function teamProgress(f){
  return (Math.min(f.target,f.days.fox)+Math.min(f.target,f.days.bear))/(2*f.target);
}
function goalCard(){
  const f=profile.family, today=f.today[kid];
  return btn('rewards',`<span class="badge team-icon">${icon('heart',25)}</span>
    <span><small>Family goal</small><b>${esc(f.name)}</b>${meter(teamProgress(f))}</span>
    <span class="today"><small>Today</small>${['math','typing'].map(s=>`<i class="${today[s]?'lit':''}">${today[s]?icon('check',16):''}${trackName(s)}</i>`).join('')}</span>`,'goal-card');
}
function workbookLink(){
  if(subject!=='math')return '';
  if(kid==='bear')return btn('drills',pictureIcon('frog')+'<span>Picture workbook<small>Count to 20, compare and add</small></span>'+icon('arrowRight',20),'practice-link cards-link');
  return btn('flashcards',icon('book',22)+'<span>Multiplication flashcards<small>Tables 0–12 · Study or quiz</small></span>'+icon('arrowRight',20),'practice-link cards-link');
}
function suggestions(checkpoint,typingDue){
  const review=checkpoint?btn('checkpoint',icon('mix',22)+
    `<span>Review checkpoint<small>5 questions · No points${checkpoint>1?' · '+checkpoint+' ready':''}</small></span>`+icon('arrowRight',18),'practice-link checkpoint-link'):'';
  const type=typingDue?btn('typingNext',icon('keyboard',22)+'<span>Time for typing<small>Try a keyboard lesson</small></span>'+icon('arrowRight',18),'practice-link type-link'):'';
  return review||type?`<div class="suggestions">${review}${type}</div>`:'';
}
// The server owns the clock. Wake up an idle quiz screen at opening, retry or
// closing time, and cancel that wake-up when the child starts another task.
let quizTimer;
function watchQuiz(){
  const at=profile?.popQuiz?.refreshAt;
  if(!at)return;
  function refresh(){
    if(busy)quizTimer=setTimeout(refresh,250);
    else task($('.rewards')?openRewards:refreshHub);
  }
  quizTimer=setTimeout(refresh,Math.max(0,at-Date.now()));
}
function retryTime(q){
  const time=new Date(Math.ceil(q.retryAt)*1000).toLocaleTimeString('en-US',{
    weekday:'short',hour:'numeric',minute:'2-digit',second:'2-digit'
  });
  return time;
}
function practiceButton(q,again=false){
  if(q.available<q.practiceCount)return '';
  const label=q.practiceRequired?'Start required practice':again?'Practice again':'Optional practice';
  return btn('popPractice',icon('bulb',24)+'<span>'+label+'<small>'+q.practiceCount+
    ' questions with hints · No points</small></span>'+icon('arrowRight',19),'practice-link pop-prep');
}
const quizTry=q=>'Try '+(q.attempts+1)+(q.maxAttempts===null?'':' of '+q.maxAttempts);
function retrySteps(q){
  if(q.maxAttempts===null||!q.attempts||!['cooldown','practice','open'].includes(q.state))return '';
  const waiting=q.state==='cooldown';
  const step=(done,symbol,text)=>`<li class="${done?'done':''}">${icon(done?'check':symbol,20)}${text}</li>`;
  return `<div class="pop-steps"><b>${quizTry(q)}</b><ul>
    ${step(!waiting,'clock',waiting?'Wait ends '+retryTime(q):'One hour has passed')}
    ${step(!q.practiceRequired,'book',q.practiceRequired?'Finish '+q.practiceCount+' practice questions':
      'Practice complete · '+q.practiceCount+' questions')}
  </ul></div>`;
}
const passDay=day=>new Date(day+'T12:00:00').toLocaleDateString('en-US',{month:'short',day:'numeric'});
function quizCard(inRewards=false,q=profile.popQuiz){
  if(!q || q.state==='closed')return '';
  const played=q.state==='used', earned=q.state==='earned';
  if(!inRewards && (played || profile.active?.mode==='pop'))return '';
  if(q.state==='cooldown'||q.practiceRequired){
    const waiting=q.state==='cooldown', resume=profile.active?.mode==='prep';
    const title=q.practiceRequired?'Finish quiz practice':'Practice complete';
    const note=waiting?'Wait ends '+retryTime(q):'One hour has passed';
    return btn(resume?'resume':'popInvite',`<span class="pop-pad">${icon(q.practiceRequired?'book':'clock',34)}</span>
      <span><small>game time · ${quizTry(q)}</small><b>${title}</b><span>${note}</span></span>
      <i>${resume?'Resume':q.practiceRequired?'Practice':'Details'} ${icon('arrowRight',18)}</i>`,'pop-card waiting');
  }
  const day=passDay(q.date);
  const tag=played||earned?day+(played?' · Redeemed':' · Pass earned'):
    q.paused?'Quiz saved':q.attempts?quizTry(q)+' · Ready':'Weekly pop quiz';
  const title=earned||played?'1 hour of game time':'Win 1 hour of game time';
  const note=played?rewardDate(q.usedAt):earned?'No points needed':
    q.available<q.count?q.available+' of '+q.count+' questions ready · Finish more lessons':
    'Get '+q.pass+' of '+q.count+' right · Keep your points';
  const ticket=`<span class="pop-pad">${icon('gamepad',38)}${icon('spark',17)}${icon('spark',11)}</span>
    <span><small>${tag}</small><b>${title}</b><span>${note}</span></span>`;
  if(played)return '<div class="pop-card pass spent">'+ticket+'</div>';
  if(earned)return btn('passPreview:'+q.date,ticket+'<i>Redeem '+icon('arrowRight',18)+'</i>','pop-card pass');
  const resume=profile.active?.mode==='pop';
  return btn(resume?'resume':'popInvite',ticket+
    '<i>'+(resume||q.paused?'Resume':q.available<q.count?'Details':q.attempts?'Retry':'Play')+icon('arrowRight',18)+'</i>','pop-card');
}
function popInvite(){
  if(profile.active)return resumePrompt();
  const q=profile.popQuiz;
  if(!q)return hub();
  const waiting=q.state==='cooldown';
  const intro='Get '+q.pass+' out of '+q.count+' right to earn an hour of game time.';
  const rules=q.available<q.count?'Earn stars in the lessons above to unlock the quiz. You have '+q.available+' of '+q.count+' questions ready. Practice opens at '+q.practiceCount+'.':
    q.maxAttempts===null?'Aim for at least '+q.minPercent+'%. You can try again right away until you pass.':
    q.practiceRequired?(waiting?'Practice while you wait. ':'')+'Finish every practice question. Any practice score counts.':
    waiting?'You finished practice. Come back when the wait is over.':
    q.attempts===q.maxAttempts-1?'This is your last try this week.':
    'You get '+q.maxAttempts+' tries. If you score below '+q.pass+', wait 1 hour and finish quiz practice.';
  const items=kid==='bear'?'Math, typing and short stories':'Math, typing and fractions';
  page('Weekly pop quiz',`${q.attempts?'':'<div class="pop-gift">'+icon('gamepad',51)+'</div>'}
    <h2>${intro}</h2><p>${items}</p>
    ${retrySteps(q)}
    <p class="desc">${rules} Use a keyboard for typing. A new quiz starts each Monday.</p>
    ${practiceButton(q)}
    <div class="actions">${btn('popHear',icon('sound',18)+' Listen','soft')}
      ${q.state==='open'&&!(q.available<q.count)?btn('popStart',icon('play',18)+(q.paused?' Resume quiz':q.attempts?' Retry quiz':' Start quiz'),'primary'):''}</div>`,'pop-page');
}
function hub(){
  round=null;
  const t=profile[subject], current=t.levels[t.current-1], active=profile.active;
  const guided=!active && subject==='chess' && t.firstMoves;
  const start=active?'resume':'choose:level:'+current.id;
  const l=active?active.level:t.current;
  const heading=active?activity(active):current.title;
  const sub=active?(active.seconds?'The clock is running':'Question '+(active.index+1)+' of '+active.count+(active.mode==='checkpoint'?' · No points':'')):current.skill;
  const cp=profile.checkpoint;
  const first=t.focus[0];
  const focus=first&&first.length<=16?'Try '+esc(first):first?'Practice again':'Tricky spots';
  const practice=subject==='chess'?
    [['chGuide','book','Names & moves','Piece guide'],['chPlay','chess','Solo or together','Play a game'],
      guided?['levels','map','Original quizzes','All lessons']:['choose:review','refresh','Five questions','Review']]:
    subject==='reading'?
    [['letters','edit','Match & trace','Letters'],['spelling','sound','30 words','Listen & spell'],['choose:review','refresh','Read it again','Story review']]:
    subject==='fractions'?
    [['explore','fractions','Try a model','Explore'],['levels','map','Step by step','Lessons'],['choose:review','refresh','Five questions','Review']]:
    [['review','refresh',focus],['mix','mix',subject==='math'&&kid==='fox'?'All four signs':'A surprise set'],['timed','clock','1 or 2 minutes']];
  screen('hub',`<div class="frame">${nav()}
    <section class="hub">
      <header class="greeting">${portrait(kid)}<div><h1>Hi, ${names[kid]}!</h1>${dailyQuests.title()}</div>${winter.link()}</header>
      ${dailyQuests.link()}
      ${libraryLink()}
      ${coach.tiles()}
      ${quizCard()}
      <div class="tabs">${tracks().map(s=>btn('tab:'+s,trackIcon(s)+trackName(s),'','aria-pressed="'+(s===subject)+'"')).join('')}</div>
      <div class="paper board">
        ${active?'':suggestions(cp?.pending,profile.typingDue&&['math','fractions'].includes(subject))}
        ${guided?firstMoves.home(guided):`<div class="board-head">
          ${subject==='chess'?chess.emblem(current):''}
          <div><p class="tag">${active?'In progress':'Level '+l+' of '+t.levels.length}</p>
          <h2>${esc(heading)}</h2><p>${esc(sub)}</p></div>
          ${btn(start,icon('play',19)+(active?'Resume':current.completed?'Replay':subject==='chess'?'Learn':'Play'),'primary big')}
        </div>
        <div class="trail-row">
          ${active?btn('discard',active.mode==='pop'?'Save for later':'Leave this round','inline-link'):trail(t)}
          ${btn('levels',icon('map',20)+' All lessons','lesson-link')}
        </div>`}
        ${coach.suggestion()}
        ${workbookLink()}
        ${subject==='chess'?chess.matchLink()+chess.finishLink():''}
        ${subject==='chess'?chess.objective():''}
        <div class="modes">${practice.map(([mode,sym,small,title],i)=>btn(title?mode:'choose:'+mode,
          `<span class="badge">${icon(sym,24)}</span><span>${title||modeNames[mode]}<small>${small}</small></span>`,'mode '+['review','mix','timed'][i])).join('')}</div>
        <div class="more">
          ${guided?btn('choose:review',icon('refresh',18)+' Review quiz','inline-link'):
            t.levels.some(l=>l.completed)?btn('levels:replay',icon('refresh',18)+' Replay lessons','inline-link'):''}
          ${t.drills.length&&(subject==='typing'||kid==='fox')?btn('drills',icon(subject==='typing'?'keyboard':'book',20)+(subject==='typing'?' Keyboard practice':' Math workbook'),'inline-link'):''}
          ${['math','typing'].includes(subject)?btn('learn',icon('bulb',20)+' Learn','inline-link'):''}</div>
        ${subject==='typing'&&!active?btn('plan',icon('sun',18)+' 30-day plan · Day '+t.plan.day+icon('arrowRight',17),'plan-link'):''}
        ${cp&&!cp.due?`<p class="checkpoint-note">Review checkpoint in ${plural(cp.nextAt-cp.sessions,'session')} · No points</p>`:''}
      </div>
      ${goalCard()}
    </section>
  </div>`);
}
function trail(t){
  const start=Math.min(Math.max(0,t.current-3),t.levels.length-5);
  return `<div class="trail">${t.levels.slice(start,start+5).map(l=>
    btn(l.locked?'levels':'choose:level:'+l.id, l.locked?icon('lock',18):l.id+(l.completed?icon('star',16):''),
      l.completed?'won':l.locked?'locked':'here',`aria-label="Level ${l.id} ${esc(l.title)}${l.locked?', locked':l.completed?', replay':''}"`)).join('')}</div>`;
}
function page(title,content,extra='',back='hub'){
  screen('page',`<div class="frame">${nav(back,'Back')}<section class="paper page ${extra}"><h1>${title}</h1>${content}</section></div>`);
}
const lessonStates={
  all:{label:'All'},
  replay:{label:'Replay',icon:'refresh',empty:'Get 80% on a lesson to earn a star and play it again.'},
  unlocked:{label:'Unlocked',icon:'play',empty:'You earned every star! Pick a lesson to replay.'},
  locked:{label:'Locked',icon:'lock',empty:'All lessons are open!'}
};
const lessonState=l=>l.locked?'locked':l.completed?'replay':'unlocked';
async function levels(filter='all',focusId){
  // Results can have just awarded a star. Always open the list with the saved progress.
  profile=await api('/api/profile?kid='+kid);
  renderLevels(filter,subject,focusId);
}
function renderLevels(filter,track,focusId){
  subject=track;
  const list=profile[subject].levels;
  const matches=key=>list.filter(l=>key==='all'||lessonState(l)===key);
  const visible=matches(filter);
  const active=profile.active;
  const filters=Object.entries(lessonStates).map(([key,s])=>btn('filter:'+key,
    (s.icon?icon(s.icon,16):'')+s.label+' <b>'+matches(key).length+'</b>',key,`aria-pressed="${filter===key}"`)).join('');
  const cards=visible.map(l=>{
    const state=lessonState(l), status=lessonStates[state];
    const saved=active&&active.subject===subject&&active.mode==='level'&&active.level===l.id;
    const best=l.best==null?'':' · Best\u00a0'+l.best+'%';
    const text=saved?'Resume':status.label;
    return btn('pick:'+l.id+':'+filter,
      `<i>${l.id}</i><span>${esc(l.title)}<small>${esc(l.skill)}${best}</small></span>
       <b>${icon(saved?'play':status.icon,16)}${text}</b>`,state,
      `aria-label="Lesson ${l.id}, ${esc(l.title)}, ${status.label}${saved?', Resume':''}${best}" ${l.locked?'disabled':''}`);
  }).join('');
  page(esc(names[kid])+'’s lessons',`
    <div class="tabs">${tracks().map(s=>btn('lessonsFor:'+s,trackIcon(s)+trackName(s),'',`aria-pressed="${s===subject}"`)).join('')}</div>
    <p class="desc">${matches('replay').length===list.length?'Every star earned!':subject==='reading'?'Get 4 of 5 right, including a story line, to unlock the next story.':'Get 80% to unlock the next lesson.'} Replays earn up to 5 points.</p>
    <div class="lesson-filters" role="group" aria-label="Show lessons">${filters}</div>
    ${filter==='all'&&profile[subject].current>6?btn('jumpLesson','Jump to lesson '+profile[subject].current+icon('arrowDown',17),'inline-link'):''}
    ${cards?`<div class="level-list">${cards}</div>`:`<p class="empty-list">${lessonStates[filter].empty}</p>${btn('filter:all','Show all lessons','inline-link')}`}
    <div class="actions">${btn('hub',icon('arrowLeft',18)+' Back home','soft')}</div>`,'catalog lesson-map');
  if(focusId){
    const card=$('.level-list [data-go="pick:'+focusId+':'+filter+'"]');
    if(card){card.focus({preventScroll:true});card.scrollIntoView({block:'nearest'});}
  }
}
function pickLesson(id,filter){
  const level=Number(id), a=profile.active;
  if(!profile[subject].levels[level-1]||profile[subject].levels[level-1].locked)return;
  const back='levels:'+filter+':'+level;
  if(!a)return choose('level',level,back);
  if(a.mode==='level'&&a.subject===subject&&a.level===level)return actions.resume();
  const title=esc(profile[subject].levels[level-1].title);
  page('Switch lessons?',`<p class="desc">You have a ${trackName(a.subject).toLowerCase()} round in progress.</p>
    <p class="rule">${a.mode==='pop'?'You can come back to your quiz. Your answers stay saved.':'Switching ends that round without points. You keep your stars and best scores.'}</p>
    <p>Switch to ${trackName(subject)} · ${level}. ${title}?</p>
    <div class="actions">${btn('switchLevel:'+id+':'+filter,'Leave & switch','soft') + btn('resume','Resume round','primary')}</div>`,'ready',back);
}
function drills(){
  const typing=subject==='typing';
  if(!typing&&kid==='bear')return workbook.menu();
  const groups=typing?[['Find the keys',[1,2,3,4,9]],['Build speed',[5,6,7,8]]]:
    [['Addition & subtraction',[1,2,3,4]],['Multiplication',[12,5,6,7,8,9]],['Division',[13,10,11]]];
  const keys=profile.typing.keys||{};
  const tricky=Object.keys(keys).filter(k=>keys[k].misses).sort((a,b)=>keys[b].misses/(keys[b].hits+keys[b].misses)-keys[a].misses/(keys[a].hits+keys[a].misses)).slice(0,5);
  page(typing?'Keyboard practice':'Math workbook',`<p class="desc">${typing?'Try any key or practice with words.':'Pick a skill. Learn first or jump right in.'}</p>
    ${workbookLink()}
    ${typing&&tricky.length?`<p class="tricky">Keep practicing ${tricky.map(k=>`<kbd>${k===' '?'Space':esc(k)}</kbd>`).join(' ')}</p>`:''}
    ${groups.map(([title,ids])=>`<h2 class="group-name">${title}</h2><div class="drill-list">${ids.map(n=>{
      const d=profile[subject].drills[n-1];
      return d?btn('choose:drill:'+n,`<span>${esc(d.title)}<small>${esc(d.skill)}</small></span>${icon('arrowRight',20)}`,'drill-row'):'';
    }).join('')}</div>`).join('')}`,'catalog');
}
const fmt=n=>n.toLocaleString('en-US');
const pointText=n=>fmt(n)+(n===1?' point':' points');
const rewardDate=at=>new Date(at*1000).toLocaleString('en-US',{month:'short',day:'numeric',hour:'numeric',minute:'2-digit'});
function prizeCard(r){
  const left=profile.points-r.cost;
  const symbol=/game time/i.test(r.name)?'gamepad':/\b(tv|movie)\b/i.test(r.name)?'tv':/family outing/i.test(r.name)?'cone':'gift';
  return btn('preview:'+r.id,`<i class="badge ${symbol}">${icon(symbol,25)}</i>
    <span>${esc(r.name)}<small>${left<0?pointText(-left)+' to go':'You’d have '+pointText(left)+' left'}</small></span>
    <b>${icon('star',18)}${fmt(r.cost)}</b>
    <span class="preview-label">${left<0?icon('lock',16)+' Not yet':'Preview '+icon('arrowRight',16)}</span>`,
    'prize',`aria-label="${esc(r.name)}, ${pointText(r.cost)}. ${left<0?pointText(-left)+' to go':'Preview purchase'}" ${left<0?'disabled':''}`);
}
function rewards(message=''){
  const f=profile.family, n=f.days[kid], today=f.today[kid];
  const receipts=profile.redemptions||[];
  page('My rewards',`<div class="my-points">${portrait(kid)} ${names[kid]} ${icon('star',22)} ${pointText(profile.points)}</div>
    ${quizCard(true)}
    ${(profile.popPasses||[]).filter(p=>p.date!==profile.popQuiz?.date)
      .map(p=>quizCard(true,{...p,state:p.usedAt==null?'earned':'used'})).join('')}
    ${message?`<p class="rule" role="alert">${esc(message)}</p>`:''}
    <p class="desc">Preview a reward to see how your points will change.</p>
    <div class="prizes">${profile.rewards.map(prizeCard).join('')||'A parent can add rewards here.'}</div>
    ${receipts.length?`<details class="receipts"><summary>My recent rewards</summary>
      ${receipts.map(r=>`<div><span>${esc(r.name)}<small>${rewardDate(r.at)} · Receipt #${r.id}</small></span><b>−${fmt(r.cost)}</b></div>`).join('')}
      </details>`:''}
    ${profile.deductions?.length?`<details class="receipts"><summary>Chess sportsmanship</summary>
      ${profile.deductions.map(r=>`<div><span>Points removed by a parent<small>${rewardDate(r.at)}</small></span><b>−${fmt(r.cost)}</b></div>`).join('')}
      </details>`:''}
    <div class="family"><p class="tag">${icon('heart',19)} Family goal</p><h2>${esc(f.name)}</h2>
    ${meter(teamProgress(f))}
    <p>${f.redeemed?'You did it together! Your family reward has been redeemed.':f.ready?'You both did it! Ask a parent to redeem your family reward.':
      `You each need ${f.target} days. Finish a math round and a typing round with at least 5 questions and 80% or more in each. Spending points keeps your progress safe.`}</p>
    <div class="daily">${plural(n,'day')} for you · Today ${['math','typing'].map(s=>`<i class="${today[s]?'lit':''}">${today[s]?icon('check',16):''}${trackName(s)}</i>`).join('')}</div>
    <small>${buddyIdea(f)}</small></div>
    ${btn('hub','Back to practice','primary')}`,'rewards');
}
async function openRewards(message){
  profile=await api('/api/profile?kid='+kid);
  rewards(message);
}
function passPreview(date){
  const pass=profile.popPasses.find(p=>p.date===date&&p.usedAt==null);
  if(!pass)return openRewards();
  const offer={kid,date,earnedAt:pass.earnedAt};
  const question=names[kid]+', use your '+passDay(date)+' quiz pass for 1 hour of game time?';
  const rule='You keep all your points. You can only use this pass once.';
  page('Ready to play?',`<div class="pop-gift">${icon('gamepad',51)}</div>
    <h2>${question}</h2><p>${rule}</p>
    <div class="actions">${btn('rewards','Save for later','soft')}
      <button type="button" id="use-pass" class="primary">Redeem now</button></div>
    <button type="button" id="hear-pass" class="inline-link">${icon('sound',18)} Listen</button>`,'pop-page','rewards');
  $('#hear-pass').onclick=()=>say(question+' '+rule);
  $('#use-pass').onclick=()=>task(async()=>{
    let reply;
    try{reply=await api('/api/pop-quiz/use',offer);}
    catch(e){
      if(e.status===409)return openRewards(e.message);
      throw e;
    }
    profile=reply.profile;
    page('Pass redeemed!',`<div class="pop-gift">${icon('check',48)}</div>
      <h2>${names[kid]} · 1 hour of game time</h2>
      <p>${passDay(date)} quiz · Redeemed ${rewardDate(reply.receipt.usedAt)}</p>
      <p class="rule">Show this to a parent. You kept all your points!</p>
      <div class="actions">${btn('hub','Back home','soft')}${btn('rewards','My rewards','primary')}</div>`,'pop-page','rewards');
    bell([523,659,784,1047]);
  });
}
function pointEquation(before,cost,after){
  const cell=(title,n)=>`<span><small>${title}</small><b>${fmt(n)}</b></span>`;
  return `<div class="point-equation" aria-label="Points">${cell('Before',before)}<i>−</i>${cell('Cost',cost)}<i>=</i>${cell('After',after)}</div>`;
}
function previewReward(id){
  const r=profile.rewards.find(item=>item.id===Number(id));
  if(!r||profile.points<r.cost)return openRewards();
  const before=profile.points, after=before-r.cost;
  const offer={kid,id:r.id,name:r.name,cost:r.cost,points:before,walletVersion:profile.walletVersion};
  // Prices are editable. Compare with the most expensive alternative first.
  const others=profile.rewards.filter(item=>item!==r).reverse();
  page('Spend or save?',`<p class="my-points">${portrait(kid)} ${names[kid]}’s points</p>
    <h2>${esc(r.name)}</h2>
    ${pointEquation(before,r.cost,after)}
    ${others.length?`<section class="compare">
      <label>Saving for
        ${others.length===1?`<strong>${esc(others[0].name)}</strong>`:`<select id="saving-for">${others.map(item=>`<option>${esc(item.name)}</option>`).join('')}</select>`}
      </label>
      <div id="comparison" aria-live="polite"></div></section>`:''}
    <p class="trade-note">You can’t undo a purchase.</p>
    <div class="actions">${btn('rewards','Keep saving','soft')}
      <button class="primary" id="spend" disabled>Spend ${pointText(r.cost)}</button></div>
    <button class="inline-link" id="read-offer">${icon('sound',18)} Read aloud</button>`,'checkout','rewards');
  const select=$('#saving-for'), spend=$('#spend');
  const goal=()=>others[select?select.selectedIndex:0];
  function compare(){
    const target=goal();
    const row=(label,value)=>`<div class="saving-row"><div><span>${label}</span>
      <b>${value>=target.cost?'Enough for '+fmt(Math.floor(value/target.cost)):pointText(target.cost-value)+' to go'}</b></div>${meter(value/target.cost)}</div>`;
    $('#comparison').innerHTML=`<small>Goal · ${pointText(target.cost)}</small>${row('If I save',before)}${row('If I spend',after)}`;
  }
  if(others.length)compare();
  if(select)select.addEventListener('change',compare);
  $('#read-offer').addEventListener('click',()=>{
    const target=goal();
    say(`${names[kid]}, you have ${pointText(before)}. ${r.name} costs ${pointText(r.cost)}. You would have ${pointText(after)} left.`+
      (!target?'':after>=target.cost?` You would still have enough for ${target.name}.`:
        ` You would need ${pointText(target.cost-after)} more for ${target.name}.`));
  });
  // A second tap on Preview should never confirm a purchase.
  setTimeout(()=>{spend.disabled=false;},500);
  spend.addEventListener('click',()=>task(()=>buyReward(offer,spend)));
}
async function buyReward(offer,button){
  button.disabled=true;
  button.textContent='Saving…';
  let result;
  try{
    result=await api('/api/redeem',offer);
  }catch(err){
    if(err.status===409){
      return openRewards('Your balance or the reward changed. Check your recent rewards and preview again.');
    }
    // A lost reply can mean the purchase succeeded. Do not invite another charge.
    page('Check your rewards',`<p>We couldn’t confirm the purchase. Check your recent rewards before trying again.</p>
      <div class="actions">${btn('rewards','My rewards','primary')}</div>`,'checkout','rewards');
    return;
  }
  profile=result.profile;
  const r=result.receipt;
  page('Reward redeemed!',`<p class="my-points">${portrait(kid)} ${names[kid]}’s points</p>
    <h2>${esc(r.name)}</h2>${pointEquation(r.before,r.cost,r.after)}
    <p>Show this receipt to a parent.</p>
    <small class="trade-note">Receipt #${r.id} · ${rewardDate(r.at)}</small>
    <div class="actions">${btn('rewards','My rewards','soft')}${btn('hub','Back to practice','primary')}</div>`,'checkout receipt','rewards');
  bell([523,659,784,1047]);
}
function buddyIdea(f){
  const ideas=[
    `${names.fox}, show ${names.bear} how to find F and J by touch. ${names.bear}, teach it back with your eyes closed.`,
    `${names.bear}, hold up 3 fingers. ${names.fox}, ask how many more make 5. Switch roles!`,
    `${names.fox}, say a letter. ${names.bear}, find it on the keyboard. Now give ${names.fox} a letter to find.`,
    `${names.fox}, hide some of 5 pennies. ${names.bear}, count the ones you see and guess how many are hiding.`,
    `${names.bear}, clap twice. ${names.fox}, clap three more times. Count together, then swap.`,
    `${names.fox}, type a word for ${names.bear} to spell. ${names.bear}, pick a word for ${names.fox}.`
  ];
  return ideas[Math.max(f.days.fox,f.days.bear)%ideas.length];
}
function plan(){
  const t=profile.typing, p=t.plan, n=p.day, young=kid==='bear';
  const drills=young?[1,9,2,1,5,6,4]:[1,9,5,2,6,3,7];
  const challenge=n%7===0?'choose:timed':'choose:drill:'+drills[(n-1)%drills.length];
  const last=n%7===0?'One minute at your own pace':t.drills[drills[(n-1)%drills.length]-1].title;
  const weeks=young?['Find the home keys','Reach up and come home','Finish the alphabet','Use spaces and type short phrases']:
    ['Find the home keys','Reach up and come home','Finish the alphabet and use numbers','Use Shift and type sentences'];
  const steps=[['choose:review','Warm up','Review keys you have seen.'],
    ['choose:level:'+t.current,'Play level '+t.current,t.levels[t.current-1].title],
    [challenge,'Try a challenge',last]];
  page('My 30-day typing plan',`<p class="desc">Take about ${young?'5':'10'} minutes. Go slowly and try to get 9 out of 10 keys right.</p>
    <div class="day-box"><p class="tag">Day ${n}</p><h2>${weeks[Math.min(3,Math.floor((n-1)/7))]}</h2>
      <p>${plural(p.rounds,'full round')} today · ${plural(p.days,'practice day')} so far</p>${meter(p.rounds/3)}</div>
    <p class="desc">Try three rounds. Finish at least five prompts in each. Take a break whenever you need one.</p>
    <div class="plan-steps">${steps.map(([key,title,detail],i)=>btn(key,
      `<i>${i+1}</i><span>${title}<small>${esc(detail)}</small></span>${icon('arrowRight',18)}`,'drill-row')).join('')}</div>
    ${btn('learn',icon('book',19)+' Learn the keys','inline-link')}`,'plan');
}
let selection, selectionBack;
function choose(mode,level,back=mode==='drill'?'drills':'hub'){
  if(profile.active){resumePrompt();return;}
  const t=profile[subject];
  selection={kid,subject,mode,level};
  if(subject==='reading'&&mode==='drill'&&back==='drills')back=t.drills[level-1].group;
  selectionBack=back;
  if(subject==='chess')return chess.lesson();
  const info=mode==='drill'?t.drills[level-1]:mode==='level'?t.levels[level-1]:null;
  const descriptions={
    review:t.focus.length?'Let’s practice these again. '+t.focus.slice(0,2).join('  ·  '):'Practice tricky spots and bring back things you learned earlier.',
    mix:subject==='math'&&kid==='fox'?'Add, subtract, multiply and divide.':'Five surprises from your open levels.',
    timed:'How many can you finish? Get one point for each good answer.'
  };
  const story=subject==='reading'&&mode!=='drill';
  if(story)descriptions.review='Read a story again.';
  const lesson=subject==='fractions'?'fractionTeach':subject==='reading'?'readingTeach':'teach';
  const sheet=kid==='fox'&&subject==='math'&&mode==='drill'&&level<3;
  const replay=info&&info.completed;
  const text=replay?'Replay for up to 5 points. You keep your star.':story&&mode==='level'?'Get 4 right, including a story line, to earn a star.':mode==='level'?'Get 80% to earn a star and 10 bonus points.':'Earn up to 10 points.';
  page(esc(info?info.title:modeNames[mode]),`<div class="pre-icon">${trackIcon(subject)}</div>
    ${mode==='level'?`<p class="tag">Lesson ${level}${replay?' · Best '+info.best+'%':''}</p>`:''}
    <p class="desc">${esc(info?info.skill:descriptions[mode])}</p>
    <p class="rule">${mode==='timed'?'Choose your time.':'5 questions · '+text}</p>
    ${story?'<p class="story-rule">You can look back at the story for help.</p>':''}
    <div class="actions">${subject==='fractions'&&mode==='review'?'':btn(lesson,icon('book')+' Learn first',subject==='fractions'&&!replay?'primary':'soft')}
    ${mode==='timed'?btn('start:60','1 minute','primary')+btn('start:120','2 minutes','primary'):btn('start',replay?icon('refresh',18)+' Replay lesson':icon('play',17)+(story?' Read story':' Jump in'),subject==='fractions'&&mode==='level'&&!replay?'soft':'primary')}</div>
    ${sheet?btn('start:210',icon('clock',19)+' 64 facts in 3½ minutes','inline-link sheet'):''}`,'ready',back);
}
function resumePrompt(){
  const a=profile.active;
  page('Finish your round?',`<p class="desc">${trackName(a.subject)} · ${esc(activity(a))}</p>
    <p class="rule">${a.mode==='pop'?'Your answers stay saved. Come back before Monday to finish this try.':'Leaving early gives no points. We’ll remember what to practice.'}</p>
    <div class="actions">${btn('abandon',a.mode==='pop'?'Save for later':'Leave round','soft')}${btn('resume','Resume','primary')}</div>`,'ready');
}
const actions={
  passPreview,
  popInvite,popHear:()=>say(Array.from(root.querySelectorAll('.pop-page h2, .pop-page p, .pop-steps b, .pop-steps li, .pop-prep small'),el=>el.textContent).join('. ')),
  home, hub:refreshHub, levels, drills, plan, rewards:openRewards, preview:previewReward,
  jumpLesson:()=>renderLevels('all',subject,profile[subject].current),
  explore:()=>{
    if(profile.active)return resumePrompt();
    selection={kid,subject,mode:'level',level:profile.fractions.current};
    selectionBack='hub';
    fractions.teach(selection.level);
  },
  fractionTeach:()=>fractions.teach(selection.level),
  fractionBack:()=>choose(selection.mode,selection.level,selectionBack),
  typingNext:async()=>{
    profile=await api('/api/profile?kid='+kid);
    if(profile.active)return resumePrompt();
    subject='typing';
    const t=profile.typing;
    if(t.levels[t.current-1].completed)choose('review');
    else choose('level',t.current);
  },
  filter:key=>renderLevels(key,subject), lessonsFor:s=>renderLevels('all',s), pick:pickLesson,
  switchLevel:async(id,filter)=>{
    await api('/api/quit',{id:profile.active.id});
    profile=await api('/api/profile?kid='+kid);
    return pickLesson(id,filter);
  },
  kid:async id=>{kid=id;await refreshHub();},
  parent:()=>{screen('parent',''); window.showParent({root,api,esc,icon,home,retryTime});},
  tab:id=>{if(profile.active && id!==profile.active.subject)return resumePrompt();subject=id;hub();},
  choose:(mode,n)=>choose(mode,n?Number(n):undefined),
  discard:resumePrompt,
  abandon:async()=>{await api('/api/quit',{id:profile.active.id});await refreshHub();},
  sound:()=>{
    sound=!sound;
    try{localStorage.setItem('chimes',sound?'on':'off');}catch(e){}
    $('[data-go=sound]').outerHTML=soundBtn();
    if(sound)bell([523,784]);
    else {
      window.treasure?.mute();
      if(window.speechSynthesis)window.speechSynthesis.cancel();
    }
  }
};
root.addEventListener('click', e=>{
  const b=e.target.closest('button[data-go]');
  if(!b || b.disabled || busy)return;
  const [action,...args]=b.dataset.go.split(':');
  if(!['sound','say','hint','count','answer','next','pickChoice','hearWord'].includes(action))bell([523],.025);
  task(()=>actions[action](...args));
});
$('.snow').innerHTML=Array.from({length:48},()=>`<i style="left:${Math.random()*100}%;width:${Math.random()*3+2}px;animation-delay:-${Math.random()*20}s;animation-duration:${Math.random()*11+12}s"></i>`).join('');
async function welcome(){
  try {
    const players = await api('/api/players');
    Object.assign(names, players.names);
    packCounts = players.packs;
    home();
  } catch(error) {
    screen('home', '<section class="welcome"><div class="paper page"><h1>Starlight</h1><p class="desc">'+
      esc(error.message)+'</p>'+btn('welcome','Try again','primary')+'</div></section>');
  }
}
actions.welcome=welcome;
welcome();
