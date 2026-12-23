'use strict';
(() => {
  const challenge = window.dictionaryChallenge;
  const advancedStart = 5;
  let pages = window.dictionaryPages;
  const lessons = [
    ['First letters', 'Which word comes first?'],
    ['Matching letters', 'Look past the letters that match.'],
    ['Word order', 'Put three words in ABC order.'],
    ['Guide words', 'Choose the right page.'],
    ['Find a word', 'Turn the pages and tap the word.'],
    ['Almost twins', 'Sort four words that start alike.'],
    ['Page puzzles', 'Check both edges of a page.'],
    ['Close calls', 'Hunt through a trickier book.'],
    ['Which meaning?', 'Read the sentence and pick a meaning.']
  ];
  const count = 3;
  const art = '<img src="dictionary-book.svg" width="84" height="84" alt="">';
  const first = i => pages[i][0][0];
  const last = i => pages[i][pages[i].length-1][0];
  const pick = list => list[Math.floor(Math.random()*list.length)];
  const complete = record => record.done === count;
  let lesson, step, cards, game, replay;

  function link() {
    if (kid !== 'fox' || !profile.dictionary) return '';
    const next = profile.dictionary.findIndex(r => !complete(r));
    const subtitle = next<0 ? 'Find more words' : next===0 ? 'Learn to look up a word'
      : next>=advancedStart ? 'Extra challenges' : lessons[next][0];
    return btn('dictOpen', `${art}<span><b>Dictionary hunt</b>
      <small>${subtitle}</small></span>
      <strong>${profile.dictionary.filter(complete).length}/${lessons.length}</strong>${icon('arrowRight',19)}`, 'dict-link');
  }
  function parent(k) {
    if (!k.dictionary) return '';
    const total = k.dictionary.reduce((n,r) => n+r.done, 0);
    return `<article class="p-box dict-report"><h2>Dictionary hunt</h2>
      <p>${total} of ${count*lessons.length} challenges finished · 2 points per new challenge, 1 per replay.</p>
      ${total ? `<p>“Independent” counts challenges finished without a hint or a wrong tap. Only the first completion counts.</p>
        <table><thead><tr><th>Skill</th><th>Finished</th><th>Independent</th></tr></thead><tbody>
        ${k.dictionary.map((r,i) => `<tr><td>${lessons[i][0]}</td><td data-col="Finished">${r.done} of ${count}</td>
          <td data-col="Independent">${r.done ? `${r.independent} of ${r.done}` : '—'}</td></tr>`).join('')}</tbody></table>` : ''}
      </article>`;
  }

  function menu() {
    if (kid !== 'fox') return;
    if (profile.active?.seconds) return resumePrompt();
    const next = profile.dictionary.findIndex(r => !complete(r));
    const items = lessons.map(([title, subtitle],i) => {
      const r = profile.dictionary[i];
      return btn('dictLesson:'+i,`<i>${complete(r) ? icon('check',22) : i+1}</i>
        <span><b>${title}</b><small>${subtitle}</small></span>
        <strong>${complete(r) ? 'Replay' : r.done ? `${r.done}/${count}` : i===next ? 'Start' : ''}</strong>${icon('arrowRight',18)}`,
        complete(r) ? 'done' : i===next ? 'current' : '');
    });
    const basics = `<h2>First steps</h2>${items.slice(0,advancedStart).join('')}`;
    const harder = `<h2>Extra challenges</h2>${items.slice(advancedStart).join('')}`;
    const ready = profile.dictionary.slice(0,advancedStart).every(complete);
    page('Dictionary hunt', `<div class="dict-lead">${art}<p>Find words from A to Z.<br><small>2 points per new challenge · 1 per replay</small></p></div>
      <div class="dict-menu">${ready ? harder+basics : basics+harder}</div>`, 'dict');
  }

  // All headwords use unaccented lowercase letters, so ordinary string order
  // matches the printed book, including shorter words before their extensions.
  function compare(a,b) {
    let i = 0;
    while (i < a.length && a[i] === b[i]) i++;
    const prefix = a.slice(0,i);
    const mark = word => prefix + (word[i] ? `<mark>${word[i]}</mark>${word.slice(i+1)}` : '');
    const [early,late] = [a,b].sort();
    const letters = [early[i],late[i]].filter(Boolean);
    const why = letters.length === 1
      ? `All of “${early}” matches. It ends first, so it comes before “${late}”.`
      : `${prefix ? `Both start with “${prefix.toUpperCase()}”. ` : ''}${early[i].toUpperCase()} comes before ${late[i].toUpperCase()}, so “${early}” comes first.`;
    return {mark, letters, why};
  }
  function alphabet(letters=[]) {
    return `<div class="dict-abc" aria-label="Alphabet">${[...'abcdefghijklmnopqrstuvwxyz'].map(c=>
      `<span class="${letters.includes(c) ? 'lit' : ''}">${c}</span>`).join('')}</div>`;
  }
  function example(a,b) {
    const c = compare(a,b);
    return `<div class="dict-example"><div class="dict-pair"><span>${c.mark(a)}</span>${icon('arrowRight')}<span>${c.mark(b)}</span></div>
      <p>${c.why}</p></div>`;
  }

  function guide(i, mark = word => word) {
    return `<span class="dict-guide"><b>${mark(first(i))}</b><small>Page ${i+1}</small><b>${mark(last(i))}</b></span>`;
  }
  function sheet(i, target, playable) {
    return `<div class="dict-sheet">${guide(i,playable ? highlight : undefined)}<div class="dict-entries">${pages[i].map(([word,meaning],j) => {
      const entry = `<b>${word}</b><span>${esc(meaning)}</span>`;
      return playable ? btn('dictEntry:'+j, entry,'dict-entry')
        : `<div class="dict-entry${target===word?' found':''}">${entry}</div>`;
    }).join('')}</div></div>`;
  }

  function intro(n) {
    lesson = Number(n);
    pages = lesson >= advancedStart ? challenge.pages : window.dictionaryPages;
    const record = profile.dictionary[lesson];
    replay = complete(record);
    step = replay ? 0 : record.done;
    let show;
    if (lesson === 0) {
      show = `<p>Dictionary words go from A to Z. Look at the <b>first letter</b> of each word.</p>
        ${alphabet(['b','d'])}${example('bear','duck')}`;
    } else if (lesson === 1) {
      show = `<p>Read from left to right. Stop at the <b>first different letter</b>.</p>
        ${alphabet(['a','e'])}${example('star','step')}${example('sun','sunset')}`;
    } else if (lesson === 2) {
      show = `<p>Find the word that comes first. Then compare the words that are left.</p>
        ${alphabet(['b','c','p','t'])}
        <div class="dict-example"><div class="dict-pair"><span><mark>b</mark>ee</span>${icon('arrowRight',17)}
        <span>ca<mark>p</mark></span>${icon('arrowRight',17)}<span>ca<mark>t</mark></span></div>
        <p>B comes before C, so “bee” goes first. Both words left start with “ca”. P comes before T, so “cap” goes next.</p></div>`;
    } else if (lesson === 3) {
      show = `<p>The two <b>guide words</b> at the top are the first and last words on the page. Both count!</p>
        ${sheet(5,'cat',false)}
        <p>“Cat” comes after “car” and before “catch”. It belongs on this page.</p>`;
    } else if (lesson === 4) {
      show = `<p>Looking for <b>fish</b>? Check the guide words first.</p>
        <div class="dict-example">${guide(15)}<p>F comes before L in “lake”. Turn <b>back</b> to an earlier page.</p></div>
        <p>For a word after “lion”, turn <b>forward</b>. Each turn jumps partway through the pages left to search.</p>
        <p>When your word fits, scan down the page and tap it to read its meaning.</p>`;
    } else if (lesson === 5) {
      show = `<p>Cover the matching part with your finger. Look at the <b>next letter</b>.</p>
        ${example('rainbow','raincoat')}
        <p>If one word ends right there, put it first.</p>${example('rain','rainbow')}`;
    } else if (lesson === 6) {
      show = `<p>Four pages start with the same letters. Which page holds <b>careful</b>?</p>
        <div class="dict-example">${guide(0)}<p>This page ends at “care”. A longer word starting with all of “care” comes later.</p></div>
        <div class="dict-example">${guide(1)}<p>Here it is! The first and last words belong on the page too.</p></div>`;
    } else if (lesson === 7) {
      show = `<p>Find <b>flour</b> in the challenge book. Try a page in the middle.</p>
        <div class="dict-example">${guide(7)}<p>Compare “flo<mark>u</mark>r” to “flo<mark>w</mark>”. U comes before W. Turn <b>earlier</b>.</p></div>
        <p>For a word after the last guide word, turn <b>later</b>. Each turn cuts down the pages left.</p>
        <p>Try the last hunt without the alphabet. Tap <b>Hint</b> if you need it back.</p>`;
    } else {
      show = `<p>One word can have several meanings. Use the rest of the sentence to choose one.</p>
        <div class="dict-example"><p>“We sat on the <b>bank</b> to watch fish swim.”</p>
          <p>A bank can be a place to save money or the land beside a river.</p>
          <p>The words “<mark>fish swim</mark>” point to the river meaning.</p></div>
        <p>First find the right page. Then choose the meaning that fits.</p>`;
    }
    page(lessons[lesson][0], `<div class="dict-show">${show}
      <small>${replay ? 'Replay · 1 point' : '2 points'} for each challenge you finish, even with a hint.</small></div>
      <div class="actions">${listen()}${btn('dictStart',(step ? 'Keep going' : 'Let me try') + icon('arrowRight',19),'primary')}</div>`,
      'dict','dictOpen');
  }
  function shuffle(list) {
    const copy = list.slice();
    for(let i=copy.length-1; i>0; i--) {
      const j = Math.floor(Math.random()*(i+1));
      [copy[i],copy[j]] = [copy[j],copy[i]];
    }
    return copy;
  }

  function advancedDeck() {
    if (lesson === 5) {
      return [
        ['crane crash craft crawl', 'slide slim slip slice', 'bead beam beach bear'],
        ['book bookcase bookmark bookshelf', 'snow snowman snowfall snowball', 'play player playful playground'],
        ['paint painting painter painted', 'light lighter lighthouse lighting', 'star start starfish starry']
      ].map(group => shuffle(pick(group).split(' ')));
    }
    // Every group has four consecutive pages with the same two initials.
    // Visit three different groups each time.
    return shuffle([0,4,8,12]).slice(0,count).map((base,i) => {
      const options = [base,base+1,base+2,base+3];
      if (lesson === 6) {
        const index = pick(options);
        const j = i === 1 ? pick([0,4]) : pick([1,2,3]);
        return {options, target:pages[index][j][0]};
      }
      if (lesson === 7) {
        // Start with four pages, widen to eight, then search the whole book.
        const low = [base,base < 8 ? 0 : 8,0][i];
        const high = low+[3,7,15][i];
        const start = Math.floor((low+high)/2);
        const targetPage = pick(options.filter(p => p !== start));
        return {start,low,high,target:pick(pages[targetPage])[0]};
      }
      const [target,...meanings] = pick(options.flatMap(p => pages[p]).filter(row => row.length>2));
      const [sentence,answer,clue] = pick(challenge.contexts[target]);
      return {options, target, sentence, clue, answer:meanings[answer], choices:shuffle(meanings)};
    });
  }

  function deck() {
    if (lesson >= advancedStart) return advancedDeck();
    // Move from distinct initials to ties and complete word prefixes.
    const sets = [
      [['apple fox','ant pencil','egg moon'], ['nest kite','hand boat','grape lemon'], ['wolf yak','tiger sun','river quilt']],
      [['clock cup','fish fox','leaf lion'], ['shoe ship','boat boot','car cat'], ['star starfish','ball balloon','rain rainbow','snow snowball']],
      [['key fish pear','hat ice dog','bear cat ant'], ['star shell snow','bag bee boat','milk map moon'], ['cat car carrot','snowman snowball snow','sun starfish star']]
    ];
    if (lesson < 3) return sets[lesson].map(group => shuffle(pick(group).split(' ')));
    if (lesson === 3) {
      // Start with different initials, then adjacent pages with the same
      // initial. The final card asks for a guide word itself.
      return [pick([7,12,15,26]),pick([1,4,22]),pick([18,23,28])].map((start,i) => {
        const options = [start,start+1,start+2];
        const index = pick(options);
        return {options, target:pages[index][pick(i===2 ? [0,3] : [1,2])][0]};
      });
    }
    // Replays draw from the entire book, including guide words.
    if (replay) {
      return shuffle(pages).slice(0,count).map(entries => ({target:pick(entries)[0], start:15}));
    }
    // Begin on the L page. Search in both directions, then distinguish
    // nearby words like rain and rainbow on neighboring pages.
    return [pick([0,2,5,8,10,12,14]), pick([17,19,24,27,30,31]), pick([21,23,25])].map((index,i) =>
      ({target:pages[index][i===2 ? 0 : pick([1,2])][0], start:i===2 ? index-1 : 15}));
  }

  const listen = () => btn('dictListen',icon('sound',18)+' Listen','inline-link');
  function startCard() {
    const card = cards[step];
    game = {card, order:[], low:card.low ?? 0, high:card.high ?? pages.length-1, index:card.start, note:'', pair:null, helped:false};
    draw();
  }
  function highlight(word) {
    const pair = game.pair;
    return pair?.includes(word) ? compare(...pair).mark(word) : word;
  }
  function words() {
    const remaining = game.card.length-game.order.length;
    const prompt = lesson < 2 ? 'Which word comes first?' : !game.order.length ?
      'Tap the first word.' : remaining === 1 ? 'Tap the last word.' : 'Which word comes next?';
    const slots = lesson < 2 ? '' : `<div class="dict-order">${game.card.map((w,i) =>
      `<span>${game.order[i] || i+1}</span>`).join('')}</div>`;
    const choices = game.card.map((word,i) => {
      const used = game.order.includes(word);
      const label = highlight(word);
      return btn('dictPick:'+i, used ? icon('check') : `<span>${label}</span>`, 'dict-word', used ? 'disabled aria-label="Already placed"' : '');
    }).join('');
    return `<div class="${lesson===5?'dict-twins':''}"><p class="dict-prompt">${prompt}</p>${slots}<div class="dict-choices">${choices}</div></div>`;
  }
  function sentence(card) {
    return `<p class="dict-sentence">“${esc(card.sentence).replace(card.target,`<b>${card.target}</b>`)}”</p>`;
  }
  function lookup() {
    const {card, index} = game;
    if (card.sentence && index !== undefined) {
      return `${sentence(card)}<p class="dict-prompt">What does “${card.target}” mean here?</p>
        <div class="dict-sheet">${guide(index)}${card.choices.map((definition,i) =>
          btn('dictDefine:'+i,`<strong>${i+1}</strong> ${esc(definition)}`,'dict-entry')).join('')}</div>`;
    }
    const prompt = `<p class="dict-prompt">Find <b>${highlight(card.target)}</b></p>`;
    if (card.options) return `${card.sentence ? sentence(card) : ''}${prompt}<p>Which page has this word?</p>
      <div class="dict-ranges">${card.options.map(i => btn('dictRange:'+i, guide(i,highlight),'')).join('')}</div>`;
    const range = game.low===game.high ? 'One page left.' : `Pages ${game.low+1} to ${game.high+1}.`;
    if (lesson === 7) return `${prompt}<p>${range} Turn or tap the word.</p>${turnPage()}`;
    return `${prompt}<p>Turn the page or tap your word.</p>${turnPage()}`;
  }
  function turnPage() {
    return `${sheet(game.index,game.card.target,true)}
      <div class="dict-turn">${btn('dictTurn:back',icon('arrowLeft',18)+' Earlier')}
        ${btn('dictTurn:ahead','Later '+icon('arrowRight',18))}</div>`;
  }
  function draw() {
    const pair = game.pair;
    const letters = pair ? compare(...pair).letters : [];
    const meanings = game.card.sentence && game.index !== undefined;
    const hideABC = lesson === 7 && step === count-1 || lesson === 8;
    const showABC = !meanings && (!hideABC || game.helped);
    const info = `<div class="dict-note ${game.note?'active':''}" role="status">${game.note}</div>`;
    page(lessons[lesson][0], `<div class="dict-bar"><span>${step+1} of ${count}</span>${listen()}
        ${btn('dictHint',icon('bulb',18)+' Hint','inline-link')}</div>
      ${showABC ? alphabet(letters) : ''}<div class="dict-task">${Array.isArray(game.card) ? words() : lookup()}</div>${info}`,
      'dict dict-play','dictOpen');
    if (game.note) $('.dict-note').scrollIntoView({block:'nearest'});
  }

  function guideHint(i,target) {
    if (first(i) <= target && target <= last(i)) {
      return target === first(i) || target === last(i)
        ? `“${target}” is a guide word. It’s on this page too!`
        : `“${target}” fits between “${first(i)}” and “${last(i)}”.`;
    }
    const before = target < first(i);
    const edge = before ? first(i) : last(i);
    game.pair = [edge,target];
    const why = compare(edge,target).why;
    return `${why} ${before ? 'Try an earlier page.' : 'Try a later page.'}`;
  }
  function help(choice) {
    game.helped = true;
    const {card,order,index} = game;
    if (Array.isArray(card)) {
      const left = card.filter(word => !order.includes(word)).sort();
      if (left.length === 1) game.note = 'Just one word left. Tap it to finish the row.';
      else {
        game.pair = [left[0],choice || left[1]];
        game.note = compare(...game.pair).why;
      }
    } else if (card.sentence && index !== undefined) {
      game.note = card.clue;
    } else if (card.options) {
      game.note = choice === undefined
        ? `Look for “${card.target}” at the top. If it’s not a guide word, it goes between two guide words. Compare one letter at a time.`
        : `Page ${choice+1} ${card.target < first(choice) ? `starts at “${first(choice)}”` : `ends at “${last(choice)}”`}. ${guideHint(choice,card.target)}`;
    } else {
      game.note = guideHint(index,card.target);
      if (first(index) <= card.target && card.target <= last(index)) game.note += ' Tap the word in the list.';
    }
    draw();
  }

  function pickWord(n) {
    const {card,order} = game;
    const word = card[n];
    const left = card.filter(w => !order.includes(w)).sort();
    if (word !== left[0]) return help(word);
    if (lesson < 2) return solved(compare(...left).why);
    if (left.length === 1) return solved(`You put all ${card.length === 4 ? 'four' : 'three'} words in dictionary order!`);
    order.push(word);
    game.pair = null;
    game.note = '';
    draw();
  }
  function turn(direction) {
    const {card,index} = game;
    if (direction === 'back' && card.target < first(index)) game.high = index-1;
    else if (direction === 'ahead' && card.target > last(index)) game.low = index+1;
    else return help();
    game.index = Math.floor((game.low+game.high)/2);
    game.pair = null;
    game.note = '';
    draw();
  }

  function solved(why, index) {
    game.solution = {why,index};
    game.request = {kid,lesson,step,independent:!game.helped,replay,ticket:coach.ticket()};
    return save();
  }
  async function save() {
    let saved;
    try {
      saved = await api('/api/dictionary', game.request);
    } catch(error) {
      return coach.retry(error,'dictSave','dictOpen');
    }
    profile.dictionary = saved.dictionary;
    applyReward(saved);
    const {why,index} = game.solution;
    const {card} = game;
    let result;
    if (lesson === 5) {
      const sorted = card.slice().sort();
      let shared = 0;
      while (shared < sorted[0].length && sorted.every(w=>w[shared]===sorted[0][shared])) shared++;
      result = `<ol class="dict-sorted">${sorted.map(word=>`<li>${word.slice(0,shared)}<b>${word.slice(shared)}</b></li>`).join('')}</ol>`;
    } else if (Array.isArray(card)) {
      result = `<div class="dict-pair">${card.slice().sort().map(w=>`<span>${w}</span>`).join(icon('arrowRight',16))}</div>`;
    } else if (card.sentence) {
      result = `<div class="dict-example">${sentence(card)}<p>${esc(card.answer)}</p></div>`;
    } else {
      result = sheet(index,card.target,false);
    }
    const final = step === count-1;
    const done = final && lesson === lessons.length-1;
    const next = !final ? btn('dictNext','Next'+icon('arrowRight',18),'primary')
      : done ? btn('dictOpen','All lessons','primary')
      : btn('dictLesson:'+(lesson+1),lessons[lesson+1][0]+icon('arrowRight',18),'primary');
    bell([659,784,988]);
    const title = Array.isArray(card) ? 'In ABC order!' : card.sentence ? 'That meaning fits!' : `You found “${card.target}”!`;
    page(title,
      `${coach.award(saved.points)}<div class="dict-show">${result}<p>${why}</p>
      ${final && (lesson===4 || done) ? `<div class="dict-example"><h2>Try a paper dictionary</h2>
        <p>${done ? 'Look up “bat”. Can you find a meaning for a baseball game and another for a cave?' :
          'Look up “winter”. Say the two guide words, then read the meaning out loud.'}</p></div>` : ''}
      </div><div class="actions">${listen()}${next}</div>
      ${final ? btn('dictLesson:'+lesson,icon('refresh',16)+' Try another set','inline-link') : ''}`,
      'dict','dictOpen');
  }
  Object.assign(actions,{
    dictOpen:menu, dictLesson:intro, dictSave:save,
    dictStart:()=>{cards=deck(); startCard();},
    dictNext:()=>{step++; startCard();},
    dictListen:()=>say(Array.from(root.querySelectorAll('.dict h1, .dict-show p, .dict-prompt, .dict-task>p, .dict-note, .dict-entry.found span, [data-go^="dictDefine"]'), el=>el.textContent).join(' ')),
    dictHint:()=>help(), dictPick:pickWord, dictTurn:turn,
    dictRange:n=>{
      const i = Number(n), word = game.card.target;
      if (word<first(i) || word>last(i)) return help(i);
      if (game.card.sentence) {
        game.index = i;
        game.pair = null;
        game.note = '';
        return draw();
      }
      return solved(`“${first(i)}” is the first word and “${last(i)}” is the last. Both count.`,i);
    },
    dictDefine:n=>game.card.choices[n] === game.card.answer
      ? solved('You found the page and chose the meaning that fits the sentence.') : help(),
    dictEntry:n=>{
      const word = game.card.target;
      return pages[game.index][n][0]===word
        ? solved(`You used the guide words to find page ${game.index+1}.`,game.index) : help();
    }
  });
  window.dictionaryHunt = {link,parent};
})();
