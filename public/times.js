'use strict';
(() => {
  // Build five houses. A fact that needed support returns for one later
  // unassisted try. Keep the main set short even when every fact is new.
  const tables = [6,7,8,9,10,11,12];
  const factors = [2,3,4,5,...tables];
  const id = (a,b) => `${a}x${b}`;
  const pair = (a,b) => id(Math.max(a,b),Math.min(a,b));
  let table=0, queue, current, built, answers;

  function deck(selected) {
    const {times,prior} = profile.coach;
    const cards = [];
    const seen = new Set();
    for (const a of selected ? [selected] : tables) {
      for (const b of factors) {
        const key=pair(a,b);
        if (seen.has(key)) continue;
        seen.add(key);
        const recent = [times[id(a,b)],times[id(b,a)]].filter(Boolean)
          .sort((x,y)=>y.latest-x.latest)[0];
        const past = prior[key] || [];
        // Prioritize recent supported facts, then recent misses, then new
        // combinations. Recycle known facts in oldest-first order.
        const score = recent ? (recent.latest===recent.missed ? 5 : 0)
          : past[0]===false ? 4 : past.slice(0,2).includes(false) ? 3 : past.length<2 ? 2 : 1;
        cards.push({a,b,key,score,at:recent?.latest||0,tie:Math.random()});
      }
    }
    cards.sort((x,y)=>y.score-x.score || x.at-y.at || x.tie-y.tie);
    const hard = cards.filter(c=>c.b>=6);
    const short = cards.filter(c=>c.b<6);
    // Three big products, one smaller partner and one rotating fact.
    const core = hard.slice(0,3).concat(short[0]);
    const pool = cards.filter(c=>!core.includes(c));
    const surprise = pool[Math.floor(Math.random()*pool.length)];
    return [core[0],core[3],core[1],surprise,core[2]];
  }

  // Draw the five cottages as a single landscape. Every solved fact lights one.
  function village(n) {
    const houses = ['#a24863','#337da1','#ad5940','#6c5ea5','#228682'];
    return `<div class="tm-village"><svg role="img" aria-label="${n} of 5 cottages lit" viewBox="0 0 510 109">
      <path fill="#295683" d="M0 80 63 18 101 52 132 30 183 73 245 19 314 72 358 36 386 56 444 11 510 61V109H0Z"/>
      <g fill="#ffeaa2">${[20,93,187,231,312,402,483].map((x,i)=>
        `<path transform="translate(${x} ${12+13*(i%2)})" d="M0-5 1-1 4 0 1 1 0 5-1 1-4 0-1-1Z"/>`).join('')}</g>
      <path d="M0 79Q90 66 210 82T510 77V109H0Z" fill="#c1e1fb"/>
      ${houses.map((color,i)=>`<g transform="translate(${19+99*i} ${28+4*(i%2)})">
        <rect x="45" y="3" width="10" height="22" rx="1" fill="${color}"/>
        <path d="M4 26 33 4 62 26V64H4Z" fill="${color}" stroke="#172d54" stroke-width="2"/>
        <path d="M-2 28 33 1 68 28" stroke="#f7fcff" stroke-width="8" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M26 64V45a7 7 0 0 1 14 0v19Z" fill="#192f56"/>
        <g class="${i<n?'tm-on':''}" fill="${i<n?'#fff48b':'#233b61'}">
          <circle cx="33" cy="24" r="6"/><rect x="9" y="37" width="12" height="15" rx="2"/>
          <rect x="45" y="37" width="12" height="15" rx="2"/></g>
        <path d="M8 44H22M15 36V53M44 44H58M51 36V53" stroke="#81503a" stroke-width="1.5"/>
        <path d="M-5 65Q25 61 71 65" fill="none" stroke="white" stroke-width="6" stroke-linecap="round"/>
      </g>`).join('')}
      <path d="M0 96Q126 104 253 98T510 99V110H0Z" fill="#f4fbff"/>
    </svg></div>`;
  }

  function menu() {
    if (kid!=='fox') return;
    if (profile.active?.seconds) return resumePrompt();
    table=0;
    page('Light the village',`${village(0)}
      <p class="tm-invite">Five cottages need lights. Solve one fact for each cottage.</p>
      ${btn('tmStart:0',icon('spark',20)+' Mix tables 6–12','primary tm-mix')}
      <p class="tm-caption">Practice tricky facts and meet new ones.</p>
      <h2>Or pick one table</h2>
      <div class="tm-tables">${tables.map(a=>btn('tmStart:'+a,'×'+a,'soft')).join('')}</div>
      <p class="tm-caption">No timer · Earn 1 point each time you solve a fact, even with a hint.</p>
      ${btn('tmDemo',icon('bulb',19)+' Show me how to split a fact','inline-link')}`, 'tm tm-menu');
  }

  function array(a,b,split) {
    return `<div class="tm-array" role="img" aria-label="${a} rows of ${b} lights, split into ${split} rows and ${a-split} rows">
      ${[split,a-split].map((r,i)=>`<div class="tm-group tm-g${i}"><div style="--cols:${b}">${'<i></i>'.repeat(r*b)}</div>
        <span>${r} × ${b}</span></div>`).join('')}</div>`;
  }

  function demo() {
    page('Split a big fact',`<p class="tm-invite">For <b>7 × 8</b>, make 7 rows of 8 lights.</p>
      <div class="tm-model">${array(7,8,5)}
        <div><p>Start with 5 rows.</p><b>5 × 8 = 40</b><p>Add 2 more rows.</p><b>2 × 8 = 16</b></div>
      </div>
      <p>Put the two groups together.</p><div class="tm-equation">40 + 16 = 56</div>
      <p>So 7 × 8 is 56. Try the same trick with a new fact.</p>
      <div class="actions">${btn('tmStart:0:teach','Let me try '+icon('arrowRight',18),'primary')}</div>`, 'tm','timesOpen');
  }
  function start(n,teach) {
    table = Number(n);
    built=0;
    answers=[];
    queue=deck(table);
    next(teach==='teach');
  }

  function next(teach=false) {
    const fact = queue.shift();
    if (!fact) return finish();
    const {a,b} = fact;
    const split = a>10 ? 10 : a===8 ? 4 : 5;
    current={...fact,split,stage:teach ? 0 : -1,clean:!teach,misses:0,ticket:coach.ticket()};
    draw();
  }

  function splitCard() {
    const {a,b,split,stage}=current;
    const parts=[split,a-split];
    const tip=a===8 ? 'Double four rows.' : a===10 ? 'Double five rows.' : `Start with ${split} rows and add ${a-split} more.`;
    return `<div class="tm-model">${array(a,b,split)}
      <div><p>${tip}</p>${parts.map((r,i)=>`<b class="${i===stage?'focus':''}">${r} × ${b} = ${stage>i?r*b:'?'}</b>`).join('')}</div></div>`;
  }
  function prompt() {
    const {a,b,split,stage}=current;
    if (stage===0) return `${split} × ${b}`;
    if (stage===1) return `${a-split} × ${b}`;
    if (stage===2) return `${split*b} + ${(a-split)*b}`;
    return `${a} × ${b}`;
  }
  function draw() {
    const {a,b,stage,again}=current;
    const helped=stage>=0;
    const lines=['First group','Second group','Add both groups'];
    page(again?'One more look':'Light the village',`<div class="tm-status">${built} of 5 lit · ${again?'Try this one again':table?'Table of '+table:'Mixed tables'}</div>
      ${helped?`<h2>${a} × ${b} lights</h2>${splitCard()}<p>${lines[stage]}</p>`:village(built)}
      <form class="tm-form" autocomplete="off">
        <label class="tm-equation" for="tm-value">${prompt()} =</label>
        <input id="tm-value" type="text" maxlength="3" inputmode="numeric" pattern="[0-9]{1,3}" aria-describedby="tm-note" required>
        <button class="primary" type="submit">Check ${icon('check',20)}</button>
      </form>
      <p id="tm-note" role="status"></p>
      <div class="tm-help">${btn('tmHear',icon('sound',17)+' Listen','inline-link')}
        ${btn('tmHint',icon('bulb',18)+(helped?' Step hint':' Split it up'),'inline-link')}</div>`,
      'tm tm-play','timesOpen');
    $('.tm-form').addEventListener('submit',e=>{
      e.preventDefault();
      const input=$('#tm-value');
      if (/^[0-9]{1,3}$/.test(input.value)) task(()=>check(Number(input.value)));
    });
    $('#tm-value').focus({preventScroll:true});
  }
  function hint() {
    const {a,b,split,stage}=current;
    current.clean=false;
    if (stage<0) {
      current.stage=0;
      current.misses=0;
      draw();
      return;
    }
    const rows=stage===0?split:a-split;
    let tip;
    if (stage===2) {
      const rest=(a-split)*b, tens=Math.floor(rest/10)*10;
      tip=tens && rest===tens ? `Start at ${split*b}. Count up by tens ${plural(tens/10,'time')}.`
        : tens ? `Add ${tens} to ${split*b} to get ${split*b+tens}. Now add ${rest-tens}.`
        : `Start at ${split*b}. Count up ${rest} more.`;
    } else if (rows===10) tip=`Think of ${b} tens. Write ${b} with a zero after it.`;
    else if (rows===5) tip=`Ten rows make ${10*b}. Five rows are half of that.`;
    else if (rows===1) tip=`One row has ${b} lights. Count across.`;
    else tip=`Count by ${b}s. ${Array.from({length:rows-1},(_,i)=>(i+1)*b).join(', ')} … add ${b} more.`;
    if (current.misses>=2) tip=stage===2
      ? `${prompt()} = ${a*b}. Say “${a} times ${b} is ${a*b}” and type the total.`
      : `${rows} × ${b} = ${rows*b}. Count the lights in that group, then type ${rows*b}.`;
    $('#tm-note').textContent=tip;
    $('#tm-value').focus({preventScroll:true});
    $('#tm-value').select();
  }
  function check(value) {
    const {a,b,split,stage}=current;
    const expected = stage===0?split*b:stage===1?(a-split)*b:a*b;
    if (value!==expected) {
      current.misses++;
      bell([258],.03);
      hint();
      if (stage<0) $('#tm-note').textContent=`Let’s build ${a} × ${b} in two parts. Start with the first group.`;
      return;
    }
    if (stage===0 || stage===1) {
      current.stage++;
      current.misses=0;
      bell([523,659],.04);
      draw();
      return;
    }
    return save();
  }
  async function save() {
    const {a,b,split,stage,clean,again,ticket}=current;
    let points;
    try {
      points=await coach.save('times',id(a,b),clean,ticket);
    } catch(error) {
      return coach.retry(error,'tmSave','timesOpen');
    }
    answers.push({a,b,clean,again,points});
    if (!again) {
      built++;
      if (!clean) queue.splice(2,0,{a,b,again:true});
    }
    bell([523,659,784]);
    const message=again?'You found it again!':built===5?'All five cottages are lit!':'Another cottage is glowing!';
    page(message,`${village(built)}${coach.award(points)}<div class="tm-equation">${a} × ${b} = ${a*b}</div>
      <p>${stage===2 ? `${split*b} + ${(a-split)*b} makes ${a*b}.` : `Turn it around. ${b} × ${a} is also ${a*b}.`}</p>
      <div class="actions">${btn('tmNext',(queue.length?'Keep going':'See my village')+icon('arrowRight',18),'primary')}</div>`,
      'tm','timesOpen');
    $('[data-go="tmNext"]').focus({preventScroll:true});
  }
  function finish() {
    const first=answers.filter(r=>!r.again);
    const revisits=answers.filter(r=>r.again && r.clean);
    page('Five lights on!',`${village(5)}
      ${coach.award(answers.reduce((sum,r)=>sum+r.points,0),true)}
      <p>${first.filter(r=>r.clean).length} of 5 on your first try.</p>
      ${revisits.length?`<p>You got ${revisits.length} more on your own the next time!</p>`:''}
      <div class="tm-facts">${first.map(({a,b})=>`<b>${a} × ${b} = ${a*b}</b>`).join('')}</div>
      ${btn('tmType',icon('keyboard',20)+' Type my answers','soft')}
      <small class="tm-caption">Optional · Earn 5 points using the number row on a keyboard</small>
      <div class="actions">${btn('timesOpen','Pick a table','inline-link')}${btn('tmStart:'+table,'Light another village','primary')}</div>`,
      'tm','hub');
  }
  Object.assign(actions,{
    timesOpen:menu,tmDemo:demo,tmStart:start,tmNext:()=>next(),tmHint:hint,tmSave:save,
    tmSummary:finish,tmType:()=>fingerCoach.typeProducts(answers.filter(r=>!r.again)),
    tmHear:()=>say([$('.tm-model')?.innerText,prompt(),$('#tm-note').textContent].filter(Boolean).join('. '))
  });
})();
