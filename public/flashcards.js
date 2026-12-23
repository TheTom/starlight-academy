'use strict';
(() => {
  // Study is an unscored, in-memory deck. The quiz button starts a separate round.
  const MIX = 13;
  const factors = Array.from({length: 13}, (_, i) => i);
  let table = MIX, cards = [], missed = [], index = 0, flipped = false, reviewing = false;
  let retrying = false;
  const eligible = () => kid === 'fox' && subject === 'math' && profile && !profile.active;
  const studying = () => eligible() && view === 'page' && root.querySelector('.fc-study');
  const title = () => table === MIX ? 'Mixed tables' : 'The ' + table + ' times table';
  const quiz = () => btn('flashQuiz:' + table, icon('star', 19) + ' Quiz me', 'soft');
  const focus = selector => root.querySelector(selector).focus({preventScroll: true});

  function shuffle(values) {
    const result = values.slice();
    for (let i = result.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [result[i], result[j]] = [result[j], result[i]];
    }
    return result;
  }

  function settings(selected) {
    if (kid !== 'fox' || subject !== 'math' || !profile) return;
    if (profile.active) return resumePrompt();
    if (Number.isInteger(Number(selected)) && selected >= 0 && selected <= MIX) table = Number(selected);
    const choices = factors.concat(MIX).map(n => btn('fcPick:' + n,
      n === MIX ? 'Mix' : String(n), 'fc-choice',
      `aria-label="${n === MIX ? 'Mixed tables' : n + ' times table'}" aria-pressed="${n === table}"`)).join('');
    page('Times table flashcards', `
      <div class="fc-pack" aria-hidden="true"><i>×</i><i>${icon('spark', 24)}</i><i>?</i></div>
      <p class="desc">Pick a table or mix them all.</p>
      <div class="fc-tables" role="group" aria-label="Times tables">${choices}</div>
      <p class="fc-name" aria-live="polite">${title()} · 13 shuffled cards</p>
      <div class="actions">
        ${btn('fcStart', icon('play', 17) + ' Study cards', 'primary')}${quiz()}
      </div>
      <p class="fc-note">Study at your own pace. Earn points in a 10-question quiz.</p>
    `, 'fc fc-settings');
    focus('.fc-choice[aria-pressed=true]');
  }

  function start(review) {
    if (!eligible()) return;
    reviewing = review;
    if (review) {
      if (!missed.length) return;
      cards = shuffle(missed);
    } else {
      const tables = table === MIX ? shuffle(factors) : factors.map(() => table);
      cards = shuffle(factors).map((rows, i) => ({rows, size: tables[i]}));
    }
    index = 0;
    missed = [];
    retrying = false;
    page(review ? 'One more try' : title(), '<div class="fc-study"></div>', 'fc fc-play', 'flashcards');
    showCard(false);
  }

  // The colors split the array into the two parts described in the hint.
  function grouping(rows, size) {
    const product = rows * size;
    if (!rows) return [0, 'There are no rows, so there are no dots.'];
    if (!size) return [rows, 'Each row is empty. All the rows together still have zero dots.'];
    if (rows === 1) return [1, `One row holds ${plural(size, 'dot')}. That’s the whole group!`];
    if (size === 1) return [rows, `One dot in each row. Count the rows to get ${rows}.`];
    if (rows === 2) return [1, `Double ${size}. Add ${size} + ${size} to get ${product}.`];
    if (rows === 4) return [2, `Two rows make ${size * 2}. Double that to get ${product}.`];
    if (rows === 5) return [5, `Five rows are half of ten rows. Half of ${size * 10} is ${product}.`];
    if (rows === 10) return [10, `Ten rows of ${size} make ${size} tens. That’s ${product}.`];
    const first = rows > 10 ? 10 : rows > 5 ? 5 : 2;
    const extra = rows - first;
    return [first, `${first} rows make ${first * size}. Add ${plural(extra, 'more row')} to get ${first * size} + ${extra * size} = ${product}.`];
  }

  function diagram(rows, size, split) {
    if (!rows) return '<div class="fc-zero">0 rows</div>';
    const dots = '<i></i>'.repeat(size);
    return Array.from({length: rows}, (_, i) => `
      <div class="fc-row ${i >= split ? 'fc-extra' : ''}" style="--order:${i}">
        <span class="${size === 0 ? 'fc-empty' : ''}">${dots}</span><b>${(i + 1) * size}</b>
      </div>`).join('');
  }

  function explanation(rows, size) {
    const [split, hint] = grouping(rows, size);
    return `<div class="fc-model">
      <div class="fc-array" role="img" aria-label="${plural(rows, 'row')} of ${plural(size, 'dot')}. ${plural(rows * size, 'dot')} in all.">
        ${diagram(rows, size, split)}
      </div>
      <div class="fc-hint">
        <b>${plural(rows, 'row')} of ${size}</b>
        <p>${hint}</p>
        ${btn('fcRows', icon('refresh', 17) + ' Replay rows', 'inline-link')}
      </div>
    </div>`;
  }

  function showCard(answer) {
    const panel = studying();
    if (!panel || !cards[index]) return;
    flipped = answer;
    const {rows, size} = cards[index];
    const nextLabel = !retrying ? 'I knew it' : index + 1 === cards.length ? 'Finish deck' : 'Next card';
    const label = answer ? `${rows} times ${size} equals ${rows * size}. Hide answer` : `${rows} times ${size}. Flip card`;
    panel.innerHTML = `
      <div class="fc-status">
        <span>Card ${index + 1} of ${cards.length}</span>
        <span>${index - missed.length} known · ${missed.length} to practice</span>
      </div>
      ${meter(index / cards.length)}
      <div class="fc-sheet ${answer ? 'fc-answer' : 'fc-question'}">
        ${btn('fcFlip', `
          <span class="fc-fact">${rows} × ${size} = <b>${answer ? rows * size : '?'}</b></span>
          <span class="fc-cue">${answer ? 'Hide answer' : 'Flip card'} <kbd>Space</kbd></span>
        `, 'fc-turn', 'aria-label="' + label + '" aria-keyshortcuts="Space"')}
        ${answer ? explanation(rows, size) : ''}
      </div>
      ${answer ? `<div class="actions fc-ratings">
        ${btn('fcMiss', icon('arrowLeft', 18) + ' Practice again', 'soft', 'aria-keyshortcuts="ArrowLeft"')}
        ${btn('fcKnow', nextLabel + ' ' + icon('arrowRight', 18), 'primary', 'aria-keyshortcuts="ArrowRight"')}
      </div>` : '<p class="desc">Say your answer out loud. Then flip the card!</p>'}`;
    focus('.fc-turn');
  }

  function retry() {
    if (!studying() || !flipped || !cards[index]) return;
    retrying = true;
    showCard(false);
  }

  function advance() {
    if (!studying() || !flipped || !cards[index]) return;
    flipped = false;
    // Count a card only when leaving it, no matter how many times it was retried.
    if (retrying) missed.push(cards[index]);
    retrying = false;
    if (++index < cards.length) return showCard(false);
    const again = missed.length > 0;
    const repeat = btn(again ? 'fcReview' : 'fcStart', icon('refresh', 18) +
      (again ? ' Practice ' + plural(missed.length, 'card') : ' Shuffle again'), 'primary');
    page(again ? 'Deck finished!' : 'You knew them all!', `
      <div class="fc-finish">${icon(again ? 'check' : 'star', 34)}</div>
      <p class="tag">${title()}${reviewing ? ' · Review' : ''}</p>
      <p class="fc-result">You knew ${cards.length - missed.length} of ${cards.length}${again ? ' on the first try' : ''}.</p>
      ${again ? `<p class="desc">Let’s try these again.</p>
        <div class="fc-facts">${missed.map(({rows, size}) => `<span>${rows} × ${size} = <b>${rows * size}</b></span>`).join('')}</div>`
        : '<p class="desc">Ready to earn points in a quiz?</p>'}
      <div class="actions">${repeat}${quiz()}</div>
      ${btn('flashcards', 'Choose a table', 'inline-link')}
    `, 'fc fc-summary', 'flashcards');
    focus('.fc-summary .primary');
  }

  Object.assign(actions, {
    flashcards: settings,
    fcPick: settings,
    fcStart: () => start(false),
    fcReview: () => start(true),
    fcFlip: () => showCard(!flipped),
    fcMiss: retry,
    fcKnow: advance,
    fcRows: () => {
      const panel = studying();
      if (!panel || !flipped) return;
      const {rows, size} = cards[index];
      panel.querySelector('.fc-array').innerHTML = diagram(rows, size, grouping(rows, size)[0]);
    }
  });

  document.addEventListener('keydown', event => {
    if (busy || event.defaultPrevented || event.repeat || event.isComposing ||
        event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    const panel = studying();
    if (!panel || (event.target !== document.body && !panel.contains(event.target))) return;
    // Space on a focused button already triggers its native click.
    const action = event.key === ' ' && event.target === document.body ? 'fcFlip'
      : flipped && event.key === 'ArrowLeft' ? 'fcMiss'
      : flipped && event.key === 'ArrowRight' ? 'fcKnow' : null;
    if (!action) return;
    event.preventDefault();
    panel.querySelector('[data-go="' + action + '"]').click();
  });
})();
