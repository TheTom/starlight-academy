'use strict';
(()=>{
  // The same US keyboard and hand positions in the coach and ordinary typing.
  const rows=['1234567890-=','qwertyuiop[]\\',"asdfghjkl;'",'zxcvbnm,./',' '];
  const groups=['1qaz','2wsx','3edc','45rtfgvb','67yuhjnm','8ik,','9ol.'];
  const homes='asdfjkl; ';
  const names=['Left pinky','Left ring','Left middle','Left index','Right index','Right middle','Right ring','Right pinky','Right thumb'];
  const label=k=>k===' '?'Space':k.toUpperCase();
  const spoken=k=>k===';'?'semicolon':label(k);
  function finger(k){
    if(k===' ')return 8;
    const n=groups.findIndex(g=>g.includes(k));
    return n<0?7:n;
  }

  // A pair of winter gloves, as seen from the typist's side of the keyboard.
  // Each tip carries its home key, even during a reach. Mirror the outline only.
  function glove(right,lit=[]){
    const flip=x=>right?160-x:x;
    const shape=right?'transform="translate(160 0) scale(-1 1)"':'';
    const active=n=>lit.includes(n)?' kb-lit':'';
    const digits=[36,15,5,16].map((y,i)=>{
      const x=flip(17+i*27), n=right?7-i:i;
      return `<g class="kb-tip kb-tip${i}${active(n)}" data-tip="${n}">
        <rect x="${x-12}" y="${y}" width="24" height="${85-y}" rx="12"/>
        <text x="${x}" y="${y+23}">${label(homes[n])}</text></g>`;
    }).join('');
    return `<svg viewBox="0 0 160 142" class="kb-glove" aria-hidden="true">
      <g ${shape}><path class="kb-palm" d="M5 68H110V90L132 71Q145 59 153 72Q159 81 147 94L121 120Q112 130 94 130H40Q5 130 5 93Z"/></g>
      ${digits}
      <g ${shape} class="kb-tip kb-thumb${right?active(8):''}" ${right?'data-tip="8"':''}><path d="M112 89L132 71Q145 59 153 72Q159 81 147 94L122 119Z"/></g>
      <g ${shape}><path class="kb-palm" d="M7 76H108L118 89L124 112Q113 129 93 129H39Q7 129 7 93Z" stroke="none"/>
        <rect x="22" y="123" width="88" height="15" rx="6" fill="#23618b"/></g>
      <text class="kb-side" x="${flip(63)}" y="109">${right?'Right':'Left'}</text></svg>`;
  }
  function hands(lit=[]){
    return `<div class="kb-hands">${glove(false,lit)}${glove(true,lit)}</div>`;
  }
  function keyCap(k){
    const shift=k.startsWith('Shift'), space=k===' ', pos=shift?(k==='ShiftL'?0:7):finger(k);
    return `<span data-key="${esc(k)}" class="key col${pos} ${shift?'shift':space?'space':['f','j'].includes(k)?'index':''}">${shift?'Shift':esc(label(k))}</span>`;
  }
  function keyboard(visible=true){
    return `<div id="keys" aria-hidden="true" ${visible?'':'hidden'}>${rows.map((row,i)=>`<div class="row r${i}">${i===3?keyCap('ShiftL'):''}${Array.from(row,keyCap).join('')}${i===3?keyCap('ShiftR'):''}</div>`).join('')}${hands()}</div>`;
  }
  function light(key,shift){
    const pos=key?finger(key):-1;
    const pinky=shift==='ShiftR'?7:shift==='ShiftL'?0:-1;
    root.querySelectorAll('#keys .key').forEach(el=>{
      const k=el.dataset.key;
      el.classList.toggle('lit',k===key||k===shift);
      el.classList.toggle('kb-seat',k!==key&&(k===homes[pos]||k===homes[pinky]));
    });
    root.querySelectorAll('#keys [data-tip]').forEach(el=>{
      const n=Number(el.dataset.tip);
      el.classList.toggle('kb-lit',n===pos||n===pinky);
    });
    return names[pos];
  }

  const titles={
    bumps:'Find the bumps',left:'Left hand',right:'Right hand',home:'Both hands',
    index:'Index reaches',middle:'Middle fingers',ring:'Ring fingers',pinky:'Pinkies',
    digits45:'Numbers 4 & 5',digits67:'Numbers 6 & 7',digits38:'Numbers 3 & 8',
    digits29:'Numbers 2 & 9',digits10:'Numbers 1 & 0',digits:'Number mix'
  };
  const tracks=[
    ['bumps','left','right','home'],
    ['index','middle','ring','pinky'],
    ['digits45','digits67','digits38','digits29','digits10','digits']
  ];
  const categories=['Home row','Letters','Numbers'];
  const ids=child=>child==='bear'?tracks[0]:tracks.flat();
  const subtitle={
    bumps:'F  J',left:'A  S  D  F',right:'J  K  L  ;',home:'F  J  D  K  S  L  A  ;  Space',
    index:'R  T  G  V  B  Y  U  H  N  M',middle:'E  C  I  and comma',
    ring:'W  X  O  and period',pinky:'Q  Z  P  and slash',digits:'All ten digits'
  };
  const descriptions={
    bumps:'Feel the bumps. Rest your left index finger on F and your right index finger on J.',
    left:'Keep your left index on F. Rest your middle on D, ring on S and pinky on A.',
    right:'Keep your right index on J. Rest your middle on K, ring on L and pinky on the semicolon.',
    home:'Rest all eight fingers on their home keys. Use your right thumb for Space.',
    index:'Start on the bumps. Reach with one index finger and come back to F or J.',
    middle:'Move only your middle fingers. Come back to D or K after each reach.',
    ring:'Reach with your ring fingers. Bring them home to S and L.',
    pinky:'Stretch one pinky at a time. Come back to A or the semicolon.',
    digits45:'Find 4 and 5 above the letters. Reach up from F with your left index finger. No Shift.',
    digits67:'Find 6 and 7 above the letters. Reach up from J with your right index finger. No Shift.',
    digits38:'Use your middle fingers. Reach from D to 3 on the left and K to 8 on the right.',
    digits29:'Use your ring fingers. Reach from S to 2 on the left and L to 9 on the right.',
    digits10:'Use your pinkies. Reach from A to 1 on the left and the semicolon to 0 on the right.',
    digits:'Try all ten numbers in a new order. Bring each finger back to its home key.'
  };
  const patterns={
    bumps:['f','j','fjfj'],left:['d','s','a','asdf'],right:['k','l',';','jkl;'],
    home:['fj','dk','sl','a;','f j'],
    index:['frftf','fgfvfbf','jyjuj','jhjnjmj'],middle:['ded','dcd','kik','k,k'],
    ring:['sws','sxs','lol','l.l'],pinky:['aqa','aza',';p;',';/;']
  };
  const reach=k=>homes[finger(k)]+k+homes[finger(k)];
  function sequence(id){
    if(patterns[id])return patterns[id];
    if(id!=='digits'){
      const [a,b]=[...id.slice(-2)].map(reach);
      return [a,b,b+a];
    }
    // Reach for every digit exactly once, in a fresh order.
    const keys=[...'1234567890'];
    const mix=[];
    while(keys.length)mix.push(keys.splice(Math.floor(Math.random()*keys.length),1)[0]);
    return mix.map(reach);
  }

  const report=id=>profile.coach.fingers[id];
  const finished=id=>report(id)?.runs>0;
  let category, lesson, steps, index, at, clean, checking, products, ticket;
  const listen=()=>btn('fingerListen',icon('sound',18)+' Listen','inline-link');
  function menu(group=0){
    if(profile.active?.seconds)return resumePrompt();
    category=kid==='bear'?0:Number(group);
    const lessons=tracks[category];
    const first=lessons.find(id=>!finished(id));
    const tabs=kid==='fox'?`<div class="kb-tabs">${categories.map((name,i)=>
      btn('fingerOpen:'+i,name,'',`aria-pressed="${i===category}"`)).join('')}</div>`:'';
    page('Finger coach',`${hands([3,4])}
      <p class="kb-lead">Feel the bumps on F and J.</p>
      <small>Use a real keyboard. Earn 5 points each time you finish a lesson.</small>${tabs}
      <div class="kb-menu">${lessons.map((id,i)=>{
        const sub=subtitle[id]||[...id.slice(-2)].map(k=>[...reach(k)].join(' → ').toUpperCase()).join('  ·  ');
        return btn('fingerLesson:'+id,`<i>${finished(id)?icon('check',18):i+1}</i>
          <span>${esc(titles[id])}<small>${esc(sub)}</small></span>${icon('arrowRight',18)}`,
          id===first?'kb-next':finished(id)?'kb-done':'');
      }).join('')}</div>
      <small>The keyboard tells me which key you pressed. You check which finger you used.</small>`,'kb kb-book');
  }
  function intro(id){
    if(profile.active?.seconds)return resumePrompt();
    if(!ids(kid).includes(id))return;
    lesson=id;
    category=tracks.findIndex(group=>group.includes(id));
    steps=sequence(id);index=0;at=0;clean=true;ticket=coach.ticket();
    const demo=({bumps:'fj',left:'fdsa',right:'jkl;',home:'f j'})[id]||
      (category===2&&id!=='digits'?steps[0]+steps[1]:steps[0]);
    page(esc(titles[id]),`<p class="kb-lead">${esc(descriptions[id])}</p>
      <div class="kb-tools">${listen()}${btn('fingerWatch',icon('play',16)+' Show me','inline-link')}
      ${btn('fingerAsk','My turn '+icon('arrowRight',16),'primary')}</div>
      <div class="kb-demo" data-demo="${esc(demo)}">${board(demo)}</div>`,
      'kb kb-drill','fingerOpen:'+category);
    update(demo,0);
  }

  function watch(){
    const preview=$('.kb-demo'), demo=preview.dataset.demo;
    const b=$('[data-go="fingerWatch"]');
    b.disabled=true;
    let i=0;
    function play(){
      if(!preview.isConnected)return;
      if(i===demo.length){b.disabled=false;return;}
      update(demo,i++);
      bell([500+50*i],.025);
      setTimeout(play,950);
    }
    play();
  }
  // Optional transfer exercise after the five cottages. Type the actual
  // products with the number row, then find the two bumps by touch.
  function typeProducts(facts) {
    if(kid!=='fox'||!facts.length)return;
    products=facts;
    lesson='products';
    steps=facts.map(({a,b})=>String(a*b)+'fj');
    category=2;index=0;at=0;clean=true;ticket=coach.ticket();
    productBoard();
  }
  function productBoard(){
    const {a,b}=products[index], keys=steps[index];
    at=0;
    page('Type my answers',`${progress()}
      <p class="kb-lead">Type <b>${a*b}</b> on the number row. Then tap F and J.</p>
      <h2>${a} × ${b} = ${a*b}</h2>
      <div class="kb-live">${board(keys)}</div>`,'kb kb-drill','tmSummary');
    update(keys,0);
  }
  function progress(){
    return `<div class="kb-progress"><b>${index+1} of ${steps.length}</b>${meter(index/steps.length)}${listen()}</div>`;
  }
  function ask(){
    const keys=steps[index];
    const target=category===0?keys[keys.includes(' ')?1:0]:keys[1];
    checking=finger(target);
    // Use the same hand as a distractor so side alone isn't enough.
    const pool=names.map((_,i)=>i).filter(n=>n!==checking&&n<8&&(n<4)===(checking<4));
    const options=[checking,pool[Math.floor(Math.random()*pool.length)]];
    if(kid==='fox')options.push(7-Math.min(checking,7));
    if(Math.random()<.5)options.reverse();
    if(options.length===3&&Math.random()<.33)options.unshift(options.pop());
    page(esc(titles[lesson]),`${progress()}
      <h2 class="kb-lead">Which finger presses <strong>${esc(spoken(target))}</strong>?</h2>
      <div class="kb-picks">${options.map(n=>btn('fingerPick:'+n,glove(n>=4,[n])+`<span>${names[n]}</span><kbd>${label(homes[n])}</kbd>`,'')).join('')}</div>
      <p role="status" class="kb-hint">Pick a glove or press the home key under it.</p>`,
      'kb kb-quiz','fingerOpen:'+category);
  }
  function choose(n){
    if(Number(n)!==checking){
      clean=false;
      $('.kb-hint').textContent=checking===8?'Try the thumb beside your right index finger.':
        `Try the ${names[checking].toLowerCase()} finger. It rests on ${spoken(homes[checking])}.`;
      return;
    }
    at=0;
    const keys=steps[index];
    page(esc(titles[lesson]),`${progress()}<p class="kb-lead">Now type on your keyboard.</p>
      <div class="kb-live">${board(keys)}</div>`,'kb kb-drill','fingerOpen:'+category);
    update(keys,at);
  }

  function board(keys){
    return `<div class="kb-line">${[...keys].map(k=>`<span>${esc(label(k))}</span>`).join('')}</div>
      <p class="kb-cue" aria-live="polite"></p>${keyboard()}`;
  }
  function update(keys,i,error=''){
    const key=keys[i], home=homes[finger(key)];
    const who=light(key);
    root.querySelectorAll('.kb-line span').forEach((el,n)=>{
      el.className=n<i?'kb-hit':n===i?'kb-aim':'';
    });
    const cue=$('.kb-cue');
    const move=key!==home?`Reach from ${spoken(home)} to ${spoken(key)}`:
      i>0&&keys[i-1]!==key&&finger(keys[i-1])===finger(key)?`Back to ${spoken(key)}`:`Tap ${spoken(key)}`;
    cue.textContent=`${error}${who} · ${move}`;
    cue.classList.toggle('kb-error',Boolean(error));
  }
  window.addEventListener('keydown',e=>{
    if(view!=='page'||busy||e.ctrlKey||e.metaKey||e.altKey||e.isComposing)return;
    // Num Lock off can report a keypad number as an arrow key.
    const keypad=/^Numpad[0-9]$/.test(e.code);
    if(e.key.length!==1&&!keypad)return;
    const quiz=$('.kb-quiz');
    if(!quiz&&!$('.kb-live'))return;
    if(e.key===' '&&e.target.closest('button'))return;
    e.preventDefault();
    if(e.repeat)return;
    if(quiz){
      const key=homes.indexOf(e.key.toLowerCase());
      if(key<0||!quiz.querySelector('[data-go="fingerPick:'+key+'"]')){
        $('.kb-hint').textContent='Try a key under one of the gloves.';
        clean=false;
        return;
      }
      return choose(key);
    }
    const keys=steps[index], expected=keys[at];
    const number=/[0-9]/.test(expected);
    if(e.key.toLowerCase()!==expected||(number&&e.code!=='Digit'+expected)){
      clean=false;
      update(keys,at,keypad?'Use the top row. ':'Try again. ');
      bell([220],.022);
      return;
    }
    if(++at<keys.length){update(keys,at);bell([550],.019);return;}
    bell([659,784],.032);
    if(++index<steps.length){
      if(lesson==='products')productBoard();
      else ask();
    }
    else reflect();
  });

  function reflect(){
    page('Check your hands',`${hands([3,4])}
      <p class="kb-lead">Did you use the fingers ${lesson==='products'?'on the glowing gloves':'you picked'}?</p>
      <p>Your index fingers should be back on F and J.</p>
      <div class="actions">${btn('fingerLesson:'+lesson,'Try again','soft')}
      ${btn('fingerSave','Yes, finish '+icon('check',18),'primary')}</div>${listen()}`,
      'kb kb-book',lesson==='products'?'tmSummary':'fingerOpen:'+category);
  }
  async function save(){
    let points;
    try {
      points=await coach.save('fingers',lesson,clean,ticket);
    } catch(error) {
      return coach.retry(error,'fingerSave',lesson==='products'?'tmSummary':'fingerOpen:'+category);
    }
    if(lesson==='products'){
      bell([659,784,988]);
      return page('Back on the bumps!',`${hands([3,4])}
        <h2>Five answers typed</h2>${coach.award(points)}
        <p>You practiced the number row and came home to F and J.</p>
        <div class="actions">${btn('fingerOpen:2','More numbers','soft')}${btn('tmSummary','My village','primary')}</div>`,
        'kb kb-book','hub');
    }
    const list=ids(kid), next=list[list.indexOf(lesson)+1];
    const move=next?btn('fingerLesson:'+next,esc(titles[next])+icon('arrowRight',17),'primary')
      :btn('fingerOpen:'+category,'All lessons','primary');
    page('Nice work!',`${hands([3,4])}
      <h2>${esc(titles[lesson])} complete</h2>${coach.award(points)}
      <p>${clean?'Every choice and key was right on the first try.':'You kept going and fixed the tricky bits.'}</p>
      <div class="actions">${btn('fingerLesson:'+lesson,icon('refresh',18)+' Again','soft')}${move}</div>`,
      'kb kb-book','fingerOpen:'+category);
    bell([659,784,988]);
  }
  Object.assign(actions,{
    fingerOpen:menu,fingerNumbers:()=>intro(tracks[2].find(id=>!finished(id))||'digits'),
    fingerLesson:id=>id==='products'?typeProducts(products):intro(id),
    fingerWatch:watch,fingerAsk:ask,fingerPick:choose,fingerSave:save,
    fingerListen:()=>{
      $('[data-go="fingerListen"]').blur();
      say(Array.from(root.querySelectorAll('.kb-lead,.kb-hint,.kb-cue,.kb-picks span'),el=>el.textContent).join('. '));
    }
  });
  window.fingerCoach={keyboard,light,finger,titles,ids,typeProducts};
})();
