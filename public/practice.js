'use strict';
(()=>{
  // Round data is authoritative on the server. Keep just this prompt's interaction in memory.
  let timer, pending, deadline, shown, cursor, misses, hints=true, hasError, response, phase;
  const current=()=>round.question;
  const typing=()=>round.subject==='typing';
  const timed=()=>Boolean(round.seconds);
  const active=()=>view==='practice' && round;
  const timeLabel=t=>Math.floor(t/60)+':'+String(t%60).padStart(2,'0');
  function stop(){
    clearInterval(timer);
    clearTimeout(pending);
  }
  function tick(){
    if(!active())return stop();
    const sec=Math.max(0,Math.ceil((deadline-Date.now())/1000));
    const t=$('#clock');
    t.textContent=timeLabel(sec);
    if(round.mode==='timed')$('.exercise .meter span').style.width=Math.min(100,100*sec/round.seconds)+'%';
    t.classList.toggle('low',sec<=10);
    if(!sec && !busy && phase!=='retry-finish')task(finish);
  }
  function enter(data){
    stop();
    round=data;
    subject=round.subject;
    if(timed()){
      deadline=Date.now()+round.remaining*1000;
      timer=setInterval(tick,180);
    }
    if(current().story)return literacy.openStory(current(),question);
    question();
  }
  function question(){
    const q=current(), r=round;
    subject=r.subject;
    phase='answer';cursor=0;misses={};hasError=false;response=null;
    const time=timed()?`<span class="time">${icon('clock',21)}<span id="clock">${timeLabel(r.remaining)}</span></span>`:'';
    const back=timed()?btn('finish','Finish','glass'):btn('saveExit',icon('arrowLeft',20)+' Save & exit','glass');
    screen('practice',`<section class="frame"><div class="top">${back}<div>${time}${soundBtn()}</div></div>
      <div class="paper exercise ${typing()?'type-ex':'math-ex'} ${r.subject}-round">
        <header>${trackIcon(r.subject)}<b>${esc(activity(r))}</b><span>${r.mode==='timed'?r.correct+' correct':(r.index+1)+' / '+r.count}</span></header>
        ${meter(r.mode==='timed'?r.remaining/r.seconds:r.index/r.count)}
        <div class="exercise-main">
          ${q.guided||q.kind==='chess'?'':`<p class="tag">${esc(q.skill)}</p>`}
          ${typing()?typeMarkup(q):q.kind==='chess'?chess.practice(q):q.kind==='reading'?literacy.practice(q):q.kind==='fractions'?fractions.practice(q):mathMarkup(q)}
        </div>
        <div id="feedback" aria-live="polite"></div>
      </div></section>`);
    if(r.mode==='pop')$('[data-go=hint]')?.remove();
    if(typing())highlight();
    else if(q.kind==='fractions')fractions.init(q);
    else if($('#number')){
      $('#number').focus({preventScroll:true});
      $('#math-form').addEventListener('submit',e=>{
        e.preventDefault();
        if(busy||phase!=='answer')return;
        const a=$('#number').value.trim(), rem=$('#remainder');
        if(!a || (rem&&!rem.value.trim()))return notify('Fill in the boxes first.');
        task(()=>answer(a+(rem?'r'+rem.value.trim():'')));
      });
    }
    if(timed())tick();
    else if(!typing()) {
      const picture=$('.wb-scene,.stars,.counters,.story-bar,.bond,.number-trail,.bundles');
      if(picture)showModel(picture,{automatic:false});
    }
    shown=performance.now();
  }
  const repeat=(n,f)=>Array.from({length:n},(_,i)=>f(i)).join('');
  // Use the same rods in demonstrations and in tap-to-count questions.
  window.tenBlocks=function(n,interactive=false){
    const tens=Math.floor(n/10), ones=n%10;
    const blocks=(count,size,start)=>repeat(count,i=>{
      const cubes=repeat(size,()=>'<i></i>');
      return interactive?btn('count:'+(start+i),cubes,'block-group',
        `aria-pressed="false" aria-label="${size===10?'Ten rod':'One cube'} ${i+1}"`):
        `<span class="block-group">${cubes}</span>`;
    });
    return `<div class="bundles"><div><b>Tens</b>${blocks(tens,10,0)}</div>
      <div><b>Ones</b>${blocks(ones,1,tens)}</div></div>`;
  };
  function visual(v){
    if(!v)return '';
    if(v.type==='array'){
      return `<div class="counters" aria-label="${v.rows} rows of ${v.cols} counters">${repeat(v.rows,r=>
        `<div class="${r>=5?'second':''}">${repeat(v.cols,()=>'<i></i>')}</div>`)}</div>`;
    }
    if(v.type==='bar')return `<div class="story-bar"><b>${v.whole??'?'}</b><div><i style="flex:${v.left??v.whole-v.right}">${v.left??'?'}</i><i style="flex:${v.right??v.whole-v.left}">${v.right??'?'}</i></div></div>`;
    if(v.type==='bond')return `<div class="bond"><i>${v.whole??'?'}</i><div><i>${v.left??'?'}</i><i>${v.right??'?'}</i></div></div>`;
    if(v.type==='trail')return `<div class="number-trail">${v.values.map(n=>
      n===null?'<b class="gap" aria-label="Missing number">?</b>':'<b>'+n+'</b>').join('')}</div>`;
    if(v.type==='bundles')return tenBlocks(v.n,true);
    if(['count','subtract','add'].includes(v.type)){
      const n=v.type==='count'?v.n:v.type==='add'?v.a+v.b:v.a;
      return `<div class="stars" style="--cols:${Math.min(5,n)}">${repeat(n,i=>{
        const gone=v.type==='subtract'&&i>=v.a-v.b;
        const kind=gone?'gone':v.type==='add'&&i>=v.a?'extra':'';
        return btn('count:'+i,icon('star',36),kind,`aria-label="${gone?'Crossed out star':'Star '+(i+1)}" ${gone?'disabled':'aria-pressed="false"'}`);
      })}</div>`;
    }
    return '';
  }
  function mathMarkup(q){
    if(q.visual?.type==='workbook')return workbook.practice(q);
    const rem=q.drill===11, expr=q.prompt.match(/^(\d+) ([+−×÷]) (\d+)$/);
    const stack=expr&&q.flash===undefined&&expr[2]!=='÷'&&!q.choices&&(!q.visual||q.visual.type!=='array') &&
      (Number(expr[1])>=10||Number(expr[3])>=10||[1,2].includes(q.drill));
    const prompt=q.visual?.type==='trail'?'Which number is missing?':q.prompt;
    const text=stack?`<div class="stack" aria-label="${esc(prompt)}"><div>${expr[1]}</div><div><span>${expr[2]}</span>${expr[3]}</div></div>`:
      `<h1 class="${prompt.length>16?'story':''}">${esc(prompt)}${expr&&!q.choices&&!rem?' =':''}</h1>`;
    const entry=(id,label)=>`<input id="${id}" aria-label="${label}" inputmode="numeric" pattern="[0-9]*" maxlength="6" autocomplete="off" required>`;
    const form=q.choices?`<div class="choices">${q.choices.map(a=>btn('answer:'+a,esc(a),'soft')).join('')}</div>`:
      `<div class="number-fields">${entry('number',rem?'Quotient':'Answer')}${rem?' R '+entry('remainder','Remainder'):''}</div>`;
    return `${visual(q.visual)}
      <form id="math-form"><div class="equation ${stack?'stacked':expr&&!rem&&!q.choices?'line':''}">${text}${form}</div>
        ${rem?'<p class="rem-help">R is the remainder. Write 0 if none are left.</p>':''}
        ${q.choices?'':'<button class="primary check-btn" type="submit">'+icon('check',20)+' Check</button>'}
      </form>
      <div class="help">${btn('hint',icon('bulb',19)+' Hint','inline-link')}${btn('say',icon('sound',19)+' Listen','inline-link')}</div>
      <div class="clue" hidden>${esc(q.hint)}</div>`;
  }

  // US keyboard. Alternate hands for shifted characters.
  const physical=k=>shiftedKeys[k]||k.toLowerCase();
  const label=k=>k===' '?'Space':k;
  function typeMarkup(q){
    const n=q.prompt.length;
    return `<div class="target ${n<6?'short':n>32?'long':''}" aria-label="Type ${esc(q.prompt)}">${Array.from(q.prompt,k=>`<span>${k===' '?'·':esc(k)}</span>`).join('')}</div>
      <p id="guide" aria-live="polite"></p>
      ${fingerCoach.keyboard(hints)}
      <footer class="typing-tools"><span>${esc(q.hint)}</span>${btn('toggleGuide',icon('keyboard',20)+(hints?' Hide keys':' Show keys'),'inline-link')}</footer>`;
  }
  function highlight(){
    const q=current(), k=q.prompt[cursor], key=k&&physical(k);
    const shift=key!==k?(fingerCoach.finger(key)<4?'ShiftR':'ShiftL'):'';
    root.querySelectorAll('.target span').forEach((e,i)=>{
      e.className=i<cursor?'hit':i===cursor?(hasError?'aim wrong':'aim'):'';
    });
    const who=fingerCoach.light(key,shift);
    const g=$('#guide');
    g.classList.toggle('retry',hasError);
    if(!k){g.textContent='';return;}
    let tip=hints?`${shift?'Hold '+(shift==='ShiftR'?'right':'left')+' Shift + ':''}${label(key).toUpperCase()} · ${who}`:'Type the highlighted character';
    if(hasError)tip='Try again · '+tip;
    g.textContent=tip;
  }
  window.addEventListener('keydown',e=>{
    if(!active()||e.ctrlKey||e.metaKey||e.altKey||e.isComposing)return;
    if(phase==='feedback' && e.key==='Enter' && !busy && !e.repeat && !e.target.closest('button,summary')){
      e.preventDefault();next();return;
    }
    if(!typing()||e.key.length!==1)return;
    if(e.key===' '&&e.target.closest('button'))return;
    e.preventDefault();
    if(phase!=='answer'||busy||e.repeat)return;
    const q=current(),k=q.prompt[cursor];
    if(!k)return;
    const actual=kid==='bear'&&!q.caseSensitive?e.key.toLowerCase():e.key;
    hasError=actual!==k;
    if(hasError){
      misses[k]=(misses[k]||0)+1;
      bell([220],.022);
    }else cursor++;
    highlight();
    if(cursor===q.prompt.length)task(()=>answer(q.prompt));
  });
  async function answer(value){
    if(!active() || phase!=='answer')return;
    const q=current();
    const mistakes=Object.values(misses).reduce((a,b)=>a+b,0);
    const body={id:round.id,index:round.index,answer:value,elapsed:Math.round(performance.now()-shown)};
    if(typing())Object.assign(body,{mistakes,missed:misses});
    phase='sending';
    try{response=await api('/api/answer',body);}
    catch(e){
      phase='answer';
      if(active()&&typing())$('#feedback').innerHTML=btn('retrySend','Try saving again','soft');
      throw e;
    }
    if(!response.answer)return results(response.result);
    phase='feedback';
    const ok=response.correct;
    const reading=q.kind==='reading';
    const display=q.kind==='math'?response.answer.replace('r',' R '):response.answer;
    const format=q.kind==='fractions'?fractions.format:esc;
    const msg=typing()?mistakes?'You fixed it!':'Perfect!':ok?'You got it!':'The answer is '+display;
    if(ok)bell([660,880]);else bell([392,330]);
    if(timed() && response.round && !response.result)deadline=Math.min(deadline,Date.now()+response.round.remaining*1000);
    if(response.result)clearInterval(timer);
    if(q.kind==='chess')return chess.feedback(q,response);
    if(!typing()){
      root.querySelectorAll('.exercise-main button, .exercise-main input').forEach(el=>el.disabled=true);
      const el=q.choices&&root.querySelectorAll('.choices button')[q.choices.findIndex(c=>String(c)===response.answer)];
      const blank=$('.wb-scene .wb-answer');
      if(blank)blank.textContent=response.answer;
      if(el)el.classList.add('yes');
      $('.help').hidden=true;
      const check=$('.check-btn');if(check)check.hidden=true;
    }
    $('#feedback').innerHTML=`<p class="feedback-line ${ok?'positive':''}">${ok?icon('check',23):icon('bulb',23)}${format(msg)}</p>`;
    if(reading){
      literacy.feedback(q,response);
      return;
    }
    if(!ok&&!timed()){
      $('.clue').hidden=true;
      $('#feedback').insertAdjacentHTML('beforeend',`<p class="feedback-tip">${format(q.hint)}</p>${q.kind==='math'?window.workedSteps(q,response.answer):''}
        <div class="actions">${btn('say',icon('sound',19)+' Listen','soft')}${btn('next','Next '+icon('arrowRight',18),'primary')}</div>`);
      $('#feedback').scrollIntoView({block:'nearest'});
    }else{
      pending=setTimeout(next,timed()?(ok?100:720):typing()?330:550);
    }
  }
  function next(){
    if(!active()||phase!=='feedback')return;
    clearTimeout(pending);
    if(response.result)return results(response.result);
    round=response.round;
    question();
  }
  async function finish(){
    if(!active())return;
    if(response&&response.result)return results(response.result);
    clearTimeout(pending);
    phase='finishing';
    try{results(await api('/api/finish',{id:round.id}));}
    catch(e){phase='retry-finish';throw e;}
  }
  const readAlouds=[
    ['A fox steps into the snow. One paw, two paws, three paws, four!', 'Paw prints'],
    ['Tap, tap, tap! A little bird is at my window.', 'A visitor'],
    ['I blow on my hot soup. A tiny cloud floats up.', 'Lunchtime'],
    ['My sled goes fast. I stop. My hat keeps going!', 'Down the hill'],
    ['The moon is a silver boat. Where will it sail tonight?', 'Night sky'],
    ['A red scarf hangs on the wall. The cat thinks it is a swing.', 'Playtime'],
    ['A small bear hugs a big pine tree. Snow falls on his nose.', 'A snowy hug'],
    ['One light shines in the dark. My friend is home!', 'A warm welcome']
  ];
  function popResults(s){
    const q=s.popQuiz;
    profile.popQuiz=q;
    const prep=round.mode==='prep', pass=!prep&&s.completed, waiting=q.state==='cooldown';
    const retry=!prep&&q.state==='open'&&q.maxAttempts===null;
    const title=prep?'Practice complete!':pass?'You earned an hour!':retry?'Try again?':waiting?'Get ready for another try':'Quiz complete';
    const line=prep?(s.practiceFocus?'One skill to review<br><strong>'+esc(s.practiceFocus)+'</strong>':'You worked through every question without a mistake!'):
      pass?'Open My rewards to redeem your game time pass or save it for later.':
      retry?'You need '+q.pass+' right to earn an hour of game time. Try now or practice first.':
      waiting?'You need '+q.pass+' right. Finish practice while you wait.':
      (q.attempts===q.maxAttempts?'You finished all '+q.maxAttempts+' tries.':'The quiz has ended.')+' You kept all your points.';
    const again=q.state==='open'||waiting;
    page(title,`<div class="pop-gift">${icon(prep?'bulb':pass?'gamepad':'spark',51)}</div>
      <h2>${s.correct} of ${s.total} right · ${s.accuracy}%</h2>
      ${winter.won(s)}
      <p>${line}</p>
      ${retrySteps(q)}
      ${q.available<q.count?'<p>Earn more lesson stars to unlock the quiz.</p>':''}
      ${again?practiceButton(q,prep):''}
      <div class="actions">${btn('hub','Back home','soft')}
        ${pass?btn('rewards',icon('gift',20)+' My rewards','primary'):retry?btn('popStart',icon('refresh',18)+' Retry now','primary'):
          q.state==='open'&&!(q.available<q.count)?btn('popInvite','Go to quiz '+icon('arrowRight',18),'primary'):''}
      </div>`,'pop-page');
    bell(pass?[523,659,784,1047]:[523,659,784]);
  }
  function results(s){
    stop();
    profile.active=null;
    profile.points=s.balance;
    if(round.mode==='pop'||round.mode==='prep')return popResults(s);
    const checkpoint=round.mode==='checkpoint', flash=round.mode==='flash';
    const practice=round.mode!=='level', t=!checkpoint&&typing(), win=practice?s.accuracy>=80:s.completed;
    const sheet=s.count===64;
    const heading=checkpoint?'Checkpoint complete!':timed()&&s.seconds>=round.seconds?'Time’s up!':!s.total?'Time to try again':win?s.unlocked?'Level complete!':'Well done!':'Keep practicing!';
    const passage=!checkpoint && s.total && (s.rounds-1)%3===0?readAlouds[Math.floor((s.rounds-1)/3)%readAlouds.length]:null;
    const line=s.evidenceTotal&&!s.evidenceCorrect?'Read each line. Pick the one that answers the question.':checkpoint?'Just for review. Your points and stars stay the same.':s.replay?'Lesson '+round.level+' replayed. You keep your star!':s.unlocked?'Level '+s.unlocked+' is open!':!practice&&!win?'Try again for 80% to earn a star.':s.total>=5&&win&&['math','typing','fractions'].includes(subject)?'This counts toward your family goal!':'Keep practicing at your own pace.';
    const again=checkpoint?'':flash?btn('flashcards:'+round.level,icon('book',18)+' Flashcards','soft'):
      btn('again',icon('refresh',18)+(!practice&&(s.completed||s.replay)?'Replay':'Try again'),'soft');
    const stat=(v,k)=>`<span><b>${v}</b>${k}</span>`;
    screen('results',`<div class="frame"><div class="top">${btn('hub',icon('arrowLeft',20)+' Home','glass')}${soundBtn()}</div>
      <section class="paper page results">
        <div class="medal">${icon('spark',27)}${portrait(kid)}${icon('spark',27)}</div>
        <h1>${heading}</h1><p class="desc">${line}</p>
        ${winter.won(s)}
        ${dailyQuests.won(s)}
        ${sheet?`<p class="sheet-result">${s.total} of 64 attempted · ${s.correct} correct in ${timeLabel(s.seconds)}</p>`:''}
        <div class="stats">
          ${checkpoint?stat(s.total,'Reviewed'):stat(t?s.wpm||0:s.correct+' / '+s.total,t?'Words/min':'Correct')}
          ${stat(s.accuracy+'%','Accuracy')}
          ${checkpoint?'':stat('+'+s.points,'Points')}
        </div>
        ${s.evidenceTotal?`<p class="typing-credit">Story clues found · ${s.evidenceCorrect} of ${s.evidenceTotal}</p>`:''}
        ${t?`<p class="typing-credit">${s.paid} of ${s.total} prompts earned points. Aim for 80% accuracy on each.</p>`:''}
        ${passage?`<section class="verse"><small>Read aloud</small><p>“${esc(passage[0])}”</p>
          <span>${esc(passage[1])}</span> ${btn('readPassage',icon('sound',19)+' Listen','inline-link')}</section>`:''}
        ${suggestions(s.checkpointDue?1:0,s.typingDue)}
        <div class="actions">${again}
          ${btn('levels',icon('map',18)+' All lessons','lesson-link')}
          ${s.unlocked?btn('advance:'+s.unlocked,'Next level '+icon('arrowRight',20),'primary'):btn('hub','Back home','primary')}</div>
      </section></div>`);
    bell(win?[523,659,784,1047]:[523,659,784]);
  }
  async function repeatRound(n){
    const mode=round.mode,level=round.level;
    profile=await api('/api/profile?kid='+kid);
    choose(mode,n?Number(n):level);
  }
  async function startSpecial(mode,level){
    profile=await api('/api/profile?kid='+kid);
    if(profile.active)return resumePrompt();
    enter(await api('/api/start',{kid,subject,mode,level}));
  }
  function refocus(){
    if(phase!=='answer'||!$('#number'))return;
    const empty=Array.from(root.querySelectorAll('input')).find(el=>!el.value);
    (empty||$('#number')).focus({preventScroll:true});
  }
  Object.assign(actions,{
    popStart:()=>startSpecial('pop'),
    popPractice:()=>startSpecial('prep'),
    checkpoint:()=>startSpecial('checkpoint'),
    flashQuiz:n=>startSpecial('flash',Number(n)),
    saveExit:async()=>{
      const partial=typing() && phase==='answer' && cursor>0;
      await refreshHub();
      if(partial)notify('Finished prompts saved. This one will start again.');
    },
    start:async seconds=>enter(await api('/api/start',{...selection,seconds:seconds?Number(seconds):undefined})),
    resume:async()=>{
      profile=await api('/api/profile?kid='+kid);
      if(profile.active)enter(profile.active);else hub();
    },
    hint:()=>{const tip=$('.clue');tip.hidden=!tip.hidden;if(!tip.hidden)tip.scrollIntoView({block:'nearest'});refocus();},
    say:()=>{
      const phrase=phase==='feedback'?$('#feedback p').textContent+'. '+current().hint:
        current().story||$('.clue').hidden?current().prompt:current().hint;
      say(current().kind==='fractions'?fractions.spoken(phrase):phrase);
      refocus();
    },
    count:i=>{const el=$('[data-go="count:'+i+'"]');el.setAttribute('aria-pressed',el.getAttribute('aria-pressed')==='true'?'false':'true');bell([523+i*19]);},
    toggleGuide:()=>{
      hints=!hints;$('#keys').hidden=!hints;
      const b=$('[data-go=toggleGuide]');b.innerHTML=icon('keyboard',20)+(hints?' Hide keys':' Show keys');b.blur();
      highlight();
    },
    pickChoice:i=>answer(current().choices[Number(i)]),
    answer, retrySend:()=>answer(current().prompt), next,
    finish, advance:repeatRound, again:()=>repeatRound(),readPassage:()=>say($('.verse p').textContent)
  });
})();
