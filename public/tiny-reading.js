'use strict';
(() => {
  // Each answer is a short, exact piece of its clue line. A shared text
  // source keeps highlighting, read-aloud and the answer tiles in sync.
  const lessons = {
    who: {
      title: 'Who?', tip: 'Look for the one doing it.',
      demo: ['A cat sits.', 'Who sits?', 'cat', 'dog'],
      cards: [
        ['A dog runs.', 'Who runs?', 'dog', 'cat'],
        ['A pig naps.', 'Who naps?', 'pig', 'frog'],
        ['A frog hops.', 'Who hops?', 'frog', 'pig'],
        ['A cat eats.', 'Who eats?', 'cat', 'dog'],
        ['A dog digs.', 'Who digs?', 'dog', 'pig']
      ]
    },
    what: {
      title: 'What?', tip: 'Look for a thing.',
      demo: ['Ben has a cup.', 'What does Ben have?', 'cup', 'hat'],
      cards: [
        ['Sam has a hat.', 'What does Sam have?', 'hat', 'cup'],
        ['Kim has a bag.', 'What does Kim have?', 'bag', 'pen'],
        ['Dan has a pen.', 'What does Dan have?', 'pen', 'bag'],
        ['Liz has a cup.', 'What does Liz have?', 'cup', 'hat'],
        ['Sam has a red car.', 'What does Sam have?', 'car', 'pen']
      ]
    },
    color: {
      title: 'What color?', tip: 'Look for a color word.',
      demo: ['The hat is red.', 'What color is the hat?', 'red', 'blue'],
      cards: [
        ['The bag is pink.', 'What color is the bag?', 'pink', 'red'],
        ['The cup is blue.', 'What color is the cup?', 'blue', 'green'],
        ['The pen is red.', 'What color is the pen?', 'red', 'blue'],
        ['The van is green.', 'What color is the van?', 'green', 'pink'],
        ['The cat is black.', 'What color is the cat?', 'black', 'red']
      ]
    },
    where: {
      title: 'Where?', tip: 'Look for a place. Try “in” or “on.”',
      demo: ['A cat is on a mat.', 'Where is the cat?', 'on a mat', 'in a box'],
      cards: [
        ['A pig is in a tub.', 'Where is the pig?', 'in a tub', 'on a mat'],
        ['A frog is on a log.', 'Where is the frog?', 'on a log', 'in a tub'],
        ['A dog is in a box.', 'Where is the dog?', 'in a box', 'on a log'],
        ['A hat is on a mat.', 'Where is the hat?', 'on a mat', 'in a box'],
        ['A pen is in a bag.', 'Where is the pen?', 'in a bag', 'in a cup']
      ]
    },
    clues: {
      title: 'Find the line', tip: 'Find the line with the color.',
      demo: [['Dan has a hat.', 'The hat is blue.'], 'What color is the hat?', 'blue', 'red', 1],
      cards: [
        [['A cat runs.', 'It hops on a log.'], 'Who runs?', 'cat', 'dog', 0],
        [['A dog digs.', 'It gets a pen.'], 'What does the dog get?', 'pen', 'bag', 1],
        [['The bag is red.', 'It is big.'], 'What color is the bag?', 'red', 'pink', 0],
        [['Kim has a box.', 'A frog is in it.'], 'Who is in the box?', 'frog', 'cat', 1],
        [['A pig sits in a tub.', 'It gets wet.'], 'Where is the pig?', 'in a tub', 'in a box', 0]
      ]
    },
    mix: {
      title: 'Read two lines', tip: 'Find “dog.” Read that line.',
      demo: [['A pig has a cup.', 'A dog has a hat.'], 'What does the dog have?', 'hat', 'cup', 1],
      cards: [
        [['A cat is on a mat.', 'A pig is in a tub.'], 'Where is the cat?', 'on a mat', 'in a tub', 0],
        [['The pen is red.', 'The cup is blue.'], 'What color is the cup?', 'blue', 'red', 1],
        [['A frog sits.', 'A dog runs.'], 'Who sits?', 'frog', 'dog', 0],
        [['Meg has a hat.', 'Ben has a bag.'], 'What does Ben have?', 'bag', 'hat', 1],
        [['A pig naps.', 'A cat digs.'], 'Who digs?', 'cat', 'pig', 1],
        [['The hat is pink.', 'The bag is red.'], 'What color is the hat?', 'pink', 'red', 0]
      ]
    }
  };
  const ids = Object.keys(lessons);
  const titles = Object.fromEntries(ids.map(id => [id,lessons[id].title]));
  const swatches = {red:'#ea4747',blue:'#267bdf',green:'#199563',black:'#242c3a',pink:'#ff96cd'};
  const eyes = '<g fill="#233350" stroke="none"><circle cx="14" cy="20" r="2"/><circle cx="26" cy="20" r="2"/></g>';
  const nose = '<path fill="#233350" d="M17 24h6l-3 3Z"/><path d="M15 28q3 3 5-1 2 4 5 1"/>';
  const drawings = {
    cat:`<path fill="#ffc05f" d="M5 18V5l10 6q5-2 10 0L35 5v13c5 22-35 22-30 0Z"/>
      <path d="M10 25 2 23m8 5-7 1m27-4 8-2m-8 5 7 1M20 10v5m-4-4v2m8-2v2"/>${eyes}${nose}`,
    dog:`<rect x="6" y="7" width="28" height="28" rx="12" fill="#ffe9ba"/>
      <path fill="#b86a3a" d="M11 8C3 6-1 18 4 23q4 1 7-15ZM29 8c8-2 12 10 7 15q-4 1-7-15Z"/>${eyes}${nose}`,
    pig:`<path fill="#f092a8" d="M16 9Q0 0 5 19h30Q40 0 24 9Z"/>
      <rect fill="#ffc4ca" x="5" y="8" width="30" height="27" rx="13"/>${eyes}
      <ellipse fill="#ef8598" cx="20" cy="26" rx="7" ry="5"/><path d="M18 25v2m4-2v2"/>`,
    hat:`<path fill="#ee6574" d="M5 27c0-24 30-24 30 0Z"/><circle cx="20" cy="7" r="4" fill="#ffdd73"/>
      <rect x="3" y="24" width="34" height="9" rx="3" fill="#ffc84d"/><path d="M12 18q8-10 16 0"/>`,
    cup:`<path d="M26 13q18-1 6 11l-6 2" fill="#c5f3e9"/><path d="M5 10h24v16q0 6-6 6H11q-6 0-6-6Z" fill="#61caba"/>
      <path d="M6 16h22M6 21h22"/>`,
    bag:`<path d="M13 14V9c0-9 14-9 14 0v5"/><rect x="6" y="10" width="28" height="26" rx="7" fill="#739ef6"/>
      <rect x="11" y="21" width="18" height="11" rx="3" fill="#f9c361"/><path d="M11 25h18M23 25v3"/>`,
    pen:`<path d="m5 35 3-10L29 4q7-2 7 6L15 31Z" fill="#8caaff"/><path d="m5 35 3-10 7 6Z" fill="#ffe3aa"/>
      <path d="m18 15 7 6m-3-10 7 6M15 13l11-11"/>`,
    box:`<path d="M5 13h30v18L20 36 5 31Z" fill="#dc995c"/><path d="m5 13 15 5 15-5-15-4Z" fill="#9a623b"/>
      <path fill="#fbd58d" d="M5 13 1 19l15 5 4-6 4 6 15-5-4-6-15 5Z"/><path d="M20 18v18"/>`,
    tub:`<path d="M11 30v5m18-5v5M6 21V8q1-6 7-2"/><path d="M4 18q2 15 8 15h16q6 0 8-15Z" fill="#7ed7ef"/>
      <rect x="2" y="15" width="36" height="6" rx="3" fill="#e5f9ff"/><circle cx="24" cy="8" r="3" fill="#cceaff"/>`,
    mat:`<path d="M8 10h30l-6 20H2Z" fill="#ee8699"/><path d="M6 15h30M4 25h30M12 7v3m7-3v3m7-3v3m7-3v3M7 31v3m7-3v3m7-3v3m7-3v3"/>`,
    log:`<path d="M8 10h23c9 0 9 20 0 20H8Z" fill="#b67748"/><ellipse cx="9" cy="20" rx="7" ry="10" fill="#ffda99"/>
      <ellipse cx="9" cy="20" rx="3" ry="5"/><path d="M22 15h9m-12 5h5m1 5h9"/>`
  };
  function picture(answer) {
    const word = answer.split(' ').pop();
    if (swatches[word]) return `<i class="tiny-color" style="background:${swatches[word]}" aria-hidden="true"></i>`;
    if (!drawings[word]) return pictureIcon(word);
    return `<svg class="pic-icon" viewBox="0 0 40 40" aria-hidden="true" fill="none" stroke="#283b5a" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${drawings[word]}</svg>`;
  }
  let lesson, deck, step, card, clean, narration;
  const listen = () => btn('tinyListen',icon('sound',18)+' Listen','inline-link');
  function read(text,auto=true) {
    narration = text;
    if (auto && sound && window.speechSynthesis?.getVoices().some(v => v.localService && /^en[-_]/i.test(v.lang))) say(text);
  }
  function menu() {
    if (kid !== 'bear') return;
    if (profile.active?.seconds) return resumePrompt();
    const progress = profile.coach.stories;
    const next = ids.find(id => !progress[id]?.runs);
    const rows = ids.map(id => {
      const item = lessons[id];
      const done = progress[id]?.runs;
      return btn('tinyLesson:'+id,`${picture(item.demo[2])}<b>${item.title}</b>
        ${done ? icon('check') : id===next ? '<small>Start</small>' : ''}${icon('arrowRight',18)}`,
        'tiny-row'+(next===id ? ' tiny-ready' : ''), done ? `aria-label="${item.title} Replay"` : '');
    }).join('');
    page('Tiny stories',`<p>Pick one. Read three tiny stories.</p>
      <div class="tiny-lessons">${rows}</div><small>Practice · No points</small>`,'tiny');
    read(next ? `Let’s read. Start with ${titles[next]}` : 'Pick a story to read again.');
  }

  function prepare([story,question,answer,other,line=0]) {
    const lines = Array.isArray(story) ? story : [story];
    const choices = Math.random()<.5 ? [answer,other] : [other,answer];
    card = {lines,question,answer,line,choices};
  }
  function story(stage) {
    return `<div class="tiny-book">${card.lines.map((line,i) => {
      if (stage==='line') return btn('tinyLine:'+i,esc(line),'tiny-line');
      const selected = i===card.line;
      let content = esc(line);
      if (selected && ['demo','help','won'].includes(stage)) {
        const start = line.toLowerCase().indexOf(card.answer);
        const end = start+card.answer.length;
        const word = esc(line.slice(start,end));
        const highlight = stage==='help' ? btn('tinyFound',word,'tiny-word') : `<mark>${word}</mark>`;
        content = esc(line.slice(0,start))+highlight+esc(line.slice(end));
      }
      return `<p class="tiny-line ${selected && card.lines.length>1 ? 'tiny-selected' : ''}">${content}</p>`;
    }).join('')}</div>`;
  }
  function frame(stage,body,speech) {
    const position = stage==='demo' ? 'Try it with me' : `Story ${step+1} of ${deck.length}`;
    const question = `<h2>${esc(card.question)}</h2>`;
    page(titles[lesson], `<div class="tiny-bar">${position}${listen()}</div>
      ${stage==='line' ? question+story(stage) : story(stage)+question}
      ${body}`,'tiny','tinyOpen');
    // Let the learner try the final lesson independently. Listen
    // remains available and help still talks him through the clue.
    const tryAlone = lesson==='mix' && (stage==='line' || stage==='answer');
    read(speech,!tryAlone);
  }
  const reveal = () => `<div class="tiny-answer">${picture(card.answer)}${card.answer}</div>`;
  function intro(id) {
    lesson = id;
    step = 0;
    clean = true;
    const current = lessons[id];
    deck = current.cards.slice();
    for (let i=deck.length-1;i>0;i--) {
      const j = Math.floor(Math.random()*(i+1));
      [deck[i],deck[j]] = [deck[j],deck[i]];
    }
    deck = deck.slice(0,3);
    prepare(current.demo);
    frame('demo', `${reveal()}<p class="tiny-tip">${current.tip}</p>
      ${btn('tinyStart','My turn '+icon('play',17),'primary')}`,
      `${card.lines.join(' ')} ${card.question} ${current.tip} ${card.lines[card.line]} The answer is ${card.answer}.`);
  }
  function ask() {
    prepare(deck[step]);
    if (card.lines.length===1) return answer();
    frame('line',`<p class="tiny-tip">Tap the line that tells you.</p>${hint()}`,
      `${card.lines.join(' ')} ${card.question} Tap the line that tells you.`);
  }
  function hint() {
    return btn('tinyHelp',icon('bulb',18)+' Show me','inline-link');
  }
  function answer() {
    // Drop the pictures on the final lesson. Restore the picture with
    // the answer while checking the answer.
    const buttons = card.choices.map((label,i) =>
      btn('tinyPick:'+i, (lesson==='mix' ? '' : picture(label))+label,'soft')).join('');
    frame('answer',`<div class="tiny-pair">${buttons}</div>${hint()}`,
      `${card.lines[card.line]} ${card.question} ${card.choices.join(' or ')}?`);
  }
  function help() {
    clean = false;
    frame('help', `<p class="tiny-tip">Tap the yellow clue.</p>`,
      `Let’s read it again. ${card.lines[card.line]} Tap the yellow clue. ${card.answer}.`);
  }
  async function correct() {
    const final = step+1===deck.length;
    const next = ids[ids.indexOf(lesson)+1];
    if (final) {
      try {
        await coach.save('stories',lesson,clean,card.ticket ||= coach.ticket());
      } catch(error) {
        frame('won',`${reveal()}${btn('tinySave','Try saving again','primary')}`,
          'You got it! Tap to try saving again.');
        throw error;
      }
    }
    const action = final ? (next ? 'tinyLesson:'+next : 'tinyOpen') : 'tinyNext';
    const label = final ? (next ? 'Next lesson' : 'All stories') : 'Next story';
    bell([659,880]);
    frame('won',`${reveal()}<p class="tiny-tip" role="status">${final ? 'Three stories done!' : 'You found it!'}</p>
      ${btn(action,label+icon('arrowRight',18),'primary')}
      ${final && next ? btn('tinyOpen','All stories','inline-link') : ''}`,
      `Yes! ${card.lines[card.line]} ${final ? 'You read three stories!' : ''}`);
  }
  Object.assign(actions,{
    tinyOpen:menu, tinyLesson:intro, tinyStart:ask, tinyListen:()=>say(narration),
    tinyLine:i=>Number(i)===card.line ? answer() : help(),
    tinyPick:i=>card.choices[i]===card.answer ? correct() : help(),
    tinyHelp:help, tinyFound:answer, tinySave:correct,
    tinyNext:()=>{step++; ask();}
  });
  window.tinyReading = {titles};
})();
