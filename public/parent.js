/* The dashboard keeps its data only for the life of the current parent session. */
'use strict';
window.showParent = function ({root, api, esc, icon, home, retryTime}) {
  root.innerHTML = '<section class="parent" aria-label="Parents"></section>';
  const panel = root.firstElementChild;
  const $ = selector => panel.querySelector(selector);
  const nameOf = kid => names[kid];
  const subjectOf = id => id[0].toUpperCase() + id.slice(1);
  const percent = n => n == null ? '—' : Math.round(n) + '%';
  const speed = n => n == null ? '—' : Number(n.toFixed(1)) + ' wpm';
  const plural = (n, noun) => n + ' ' + noun + (n === 1 ? '' : 's');
  const modeNames = {review: 'Review', timed: 'Timed', mix: 'Mixed'};
  const duration = n => n >= 3600 ? Math.floor(n/3600) + 'h ' + Math.floor(n%3600/60) + 'm'
    : n >= 60 ? Math.floor(n/60) + 'm ' + Math.floor(n%60) + 's' : Math.floor(n) + 's';
  const date = (seconds, time) => new Date(seconds * 1000).toLocaleString('en-US', time
    ? {month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit'} : {month: 'short', day: 'numeric'});
  const student = () => data.kids.find(k => k.kid === kid);
  let data = null, kid = 'fox', page = 'progress', action = null, timer, busy = false;
  let showAllSkills = false, showAllRounds = false;

  function button(key, text, symbol, style = '', extra = '') {
    return `<button type="button" data-act="${key}" class="${style}" ${extra}>${symbol ? icon(symbol, 18) : ''}${text}</button>`;
  }

  function pinInput(label, name, isNew = false) {
    return `<label>${label}<input required type="password" name="${name}" inputmode="numeric" pattern="[0-9]{6}"
      maxlength="6" title="Enter six digits" autocomplete="${isNew ? 'new' : 'current'}-password"></label>`;
  }

  function feedback(message) {
    return `<p role="alert" class="p-error" tabindex="-1"></p><p role="status" class="p-ok">${esc(message)}</p>`;
  }

  function login(message) {
    return `<div class="p-box p-login">
      <div class="p-medal">${icon('lock', 32)}</div><h1>Parents</h1>
      <form data-kind="login">
        ${pinInput('Enter your 6-digit PIN', 'pin')}
        ${feedback(message)}
        <button class="p-primary" type="submit">Open dashboard ${icon('arrowRight', 18)}</button>
      </form>
      ${button('leave', 'Back to players', 'arrowLeft', 'p-link')}
    </div>`;
  }

  function header() {
    const tab = (id, label, symbol) => button(id, label, symbol, '', `aria-pressed="${page === id}"`);
    return `<div class="p-head">
      <h1>Parent dashboard</h1>
      <div class="p-tools">
        ${button('refresh', 'Refresh', 'refresh')}
        ${button('pin', 'Change PIN', 'pin')}
        ${button('leave', 'Lock &amp; exit', 'lock', 'p-exit')}
      </div>
    </div>
    ${page === 'pin' ? '' : `<nav aria-label="Dashboard" class="p-nav">
      ${tab('progress', 'Progress', 'chart')}${tab('rewards', 'Rewards', 'gift')}
    </nav>`}`;
  }

  function players() {
    return `<div class="p-players">${data.kids.map(k => `
      <button type="button" data-act="${k.kid}" aria-pressed="${k.kid === kid}">
        <img src="art/${k.kid}.webp" alt=""><span>${nameOf(k.kid)}</span>
        <small>${icon('star', 18)} ${plural(k.points, 'point')}</small>
      </button>`).join('')}
    </div>`;
  }

  function familyGoal() {
    const goal = data.family;
    const title = esc(goal.name);
    if (goal.redeemed) {
      return `<article class="p-box p-family">
        <h2>${icon('heart', 22)} ${title}</h2>
        <p>Redeemed ${date(goal.redeemed)}. ${names.fox} and ${names.bear} each earned ${plural(goal.target, 'practice day')}!</p>
      </article>`;
    }
    return `<article class="p-box p-family">
      <h2>${icon('heart', 22)} ${title}</h2>
      <p>${names.fox} and ${names.bear} unlock this together with ${plural(goal.target, 'practice day')} each. A day counts when they finish a math round and a typing round with at least 5 answers and 80% accuracy in each. Fraction rounds count as math.</p>
      <div class="p-pair">${data.kids.map(({kid}) => {
        const count = goal.days[kid], today = goal.today[kid];
        return `<div>
          <div class="p-row"><h3>${nameOf(kid)}</h3><b>${count >= goal.target ?
            plural(count, 'day') + ' · Goal met' : count + ' of ' + plural(goal.target, 'day')}</b></div>
          <progress aria-label="${nameOf(kid)} practice days" value="${Math.min(goal.target, count)}" max="${goal.target}"></progress>
          <div class="p-today">Today ${['math','typing'].map(id => `<span class="${today[id] ? 'p-green' : 'p-open'}">
            ${today[id] ? icon('check', 15) : ''}${subjectOf(id)} ${today[id] ? 'done' : 'to go'}
          </span>`).join('')}</div>
        </div>`;
      }).join('')}</div>
      ${goal.ready ? '<p><strong>They did it together! The family reward is ready.</strong></p>' : ''}
      ${page === 'rewards' ? `<div class="p-actions">
        ${button('goal', 'Edit goal', 'edit', 'p-soft')}
        ${goal.ready ? button('claim', 'Redeem family reward', 'gift', 'p-primary') : ''}
      </div>` : ''}
    </article>`;
  }

  function familyAction() {
    const goal = data.family;
    const edit = action === 'goal';
    return `<article class="p-box p-family">
      <h2>${edit ? 'Edit family goal' : 'Redeem the family reward?'}</h2>
      <form data-kind="${action}">
        ${edit ? `<div class="p-fields">
          <label>Family reward<input name="name" required maxlength="60" value="${esc(goal.name)}"></label>
          <label>Days each<input name="target" type="number" required min="1" max="365" value="${goal.target}"></label>
        </div><p>Both children keep the practice days they’ve earned.</p>` : `
          <p><strong>${esc(goal.name)}</strong> &middot; ${plural(goal.target, 'practice day')} each</p>
          <p>This marks the family reward as redeemed permanently. Both children keep their points.</p>`}
        <div class="p-actions">
          ${button('cancel', 'Cancel', '', 'p-soft')}
          <button class="p-primary" type="submit">${edit ? 'Save goal' : 'Mark redeemed'}</button>
        </div>
      </form>
    </article>`;
  }

  function changePIN() {
    return `<div class="p-box p-change"><h2>Change parent PIN</h2>
      <form data-kind="pin">
        ${pinInput('Current PIN', 'current')}
        ${pinInput('New 6-digit PIN', 'pin', true)}
        ${pinInput('Confirm new PIN', 'confirm', true)}
        <div class="p-row">${button('cancel', 'Cancel', '', 'p-soft')}<button class="p-primary" type="submit">Save PIN</button></div>
      </form>
    </div>`;
  }

  const quizDay = day => new Date(day + 'T12:00:00').toLocaleDateString('en-US', {month:'short', day:'numeric'});
  const prizeFor = q => q.minutes === 60 ? '1 hour of game time' : q.minutes + ' minutes of game time';

  function passButton(q) {
    return `<div class="p-actions">${button('popUse', 'Mark used', 'check', 'p-primary',
      `data-date="${esc(q.date)}" aria-label="Mark ${quizDay(q.date)} game time pass used"`)}</div>`;
  }

  function previousPasses(k) {
    return (k.popPasses || []).filter(p => p.date !== k.popQuiz?.date).map(p => {
      const state = p.usedAt ? 'Used' : 'Ready to use';
      return `<article class="p-box p-pop">
        <div class="p-row"><h2>${icon('gamepad', 22)} ${nameOf(k.kid)}’s ${quizDay(p.date)} pop quiz</h2>
          <strong class="${p.usedAt ? 'p-pop-state' : 'p-green'}">${state}</strong></div>
        <p>${prizeFor(p)} · Earned ${date(p.earnedAt, true)}${p.usedAt ? ' · Used ' + date(p.usedAt, true) : ''}</p>
        ${p.usedAt ? '' : passButton(p)}
      </article>`;
    }).join('');
  }

  function confirmPass(k, pass) {
    const name = nameOf(k.kid);
    return `<article class="p-box p-pop">
      <h2>Mark ${name}’s game time as used?</h2>
      <form data-kind="popUse" data-date="${esc(pass.date)}">
        <p>This records ${prizeFor(pass)} from the ${quizDay(pass.date)} pop quiz as used. ${name} keeps all points.</p>
        <div class="p-actions">${button('cancel', 'Cancel', '', 'p-soft')}
          <button type="submit" class="p-primary">Mark used</button>
        </div>
      </form>
    </article>`;
  }

  function popQuiz(k) {
    const q = k.popQuiz;
    if (!q) return '';
    const day = 'Week of ' + quizDay(q.date);
    const when = q.usedAt || q.earnedAt;
    const unlimited = q.maxAttempts === null;
    const target = 'Pass with ' + q.pass + ' of ' + q.count + (q.minPercent ? ' (' + q.minPercent + '% minimum)' : '');
    const state = q.available < q.count ? q.available + ' of ' + q.count + ' questions ready' :
      q.state === 'cooldown' ? 'Wait ends ' + retryTime(q) :
      {open:'Try '+(q.attempts+1)+' open', practice:'Practice required',
        earned:'Ready to use', used:'Used', closed:q.attempts===q.maxAttempts?'All tries used':'Closed'}[q.state];
    const score = q.best == null ? '' : 'Best ' + q.best + ' of ' + q.count + ' · ' +
      (unlimited ? plural(q.attempts, 'attempt') : q.attempts + ' of ' + q.maxAttempts + ' tries used');
    let practice = '';
    if (['open','cooldown','practice'].includes(q.state)) {
      if (q.available < q.count) practice = 'Earn stars in math, typing or ' + (k.kid === 'bear' ? 'reading' : 'fractions') + ' to unlock more questions. Practice opens at ' + q.practiceCount + '.';
      else if (unlimited) practice = 'Retry right away until you pass. Practice is optional.';
      else if (q.attempts) practice = q.practiceCount+' practice questions '+(q.practiceRequired?'required':'completed')+' for try '+(q.attempts+1)+'.';
      else practice = 'Up to '+q.maxAttempts+' tries. Each retry requires one hour and a completed practice round.';
    }
    const name = nameOf(k.kid);
    const prize = prizeFor(q);
    if (page === 'progress') {
      return `<div class="p-pop-summary"><h3>${day} pop quiz · ${state}</h3>
        <p>${prize} · ${target}</p>${score?`<p>${score}</p>`:''}${practice?`<p>${practice}</p>`:''}</div>`;
    }
    return `<article class="p-box p-pop">
      <div class="p-row"><h2>${icon('gamepad', 22)} ${name}’s ${day} pop quiz</h2>
        <strong class="${q.state === 'earned' ? 'p-green' : 'p-pop-state'}">${state}</strong></div>
      <p>${prize} · ${target} · No points needed</p>
      ${practice ? `<p>${practice} Practice earns no points.</p>` : ''}
      ${score ? `<p>${score}${when ? ' · ' + (q.usedAt ? 'Used ' : 'Earned ') + date(when, true) : ''}</p>` : ''}
      ${q.state === 'earned' ? passButton(q) : ''}
    </article>`;
  }

  function week(k) {
    const sum = field => k.daily.reduce((n, day) => n + day[field], 0);
    const max = Math.max(1, ...k.daily.map(day => day.seconds));
    const labels = {round:'Rounds', times:'Times tables', fingers:'Finger coach',
      dictionary:'Dictionary hunt', chest:'Daily chests', pack:'Lesson packs'};
    const sources = Object.keys(labels).filter(key => k.weeklyCredits?.[key]);
    return `<article class="p-box p-week">
      <h2>Last 7 days</h2>
      <p>${duration(sum('seconds'))} &middot; ${plural(sum('rounds'), 'round')} &middot; +${plural(sum('points'), 'point')}</p>
      ${sources.some(key => key !== 'round') ? `<details><summary>Points by activity</summary>
        ${sources.map(key => `<p>${labels[key]} · +${plural(k.weeklyCredits[key], 'point')}</p>`).join('')}
        </details>` : ''}
      <div class="p-bars">${k.daily.map(day => {
        const d = new Date(day.date + 'T12:00:00');
        const details = `${day.date}, ${duration(day.seconds)}, ${plural(day.rounds, 'round')}, ${day.correct} of ${day.total} correct, ${plural(day.points, 'point')}`;
        const h = day.seconds ? Math.max(3, Math.round(68 * day.seconds / max)) : 0;
        return `<div title="${details}" role="img" aria-label="${details}">
          <b>${day.seconds ? duration(day.seconds).split(' ')[0] : '–'}</b>
          <svg aria-hidden="true" width="30" height="68" viewBox="0 0 30 68">
            <rect width="30" height="68" rx="6" fill="#e6edf6" />
            <rect y="${68-h}" width="30" height="${h}" rx="6" fill="currentColor" />
          </svg>
          <span>${d.toLocaleDateString('en-US', {weekday:'short'})}</span>
        </div>`;
      }).join('')}</div>
      ${popQuiz(k)}
    </article>`;
  }

  function progress(k) {
    return `<div class="p-overview">
      ${week(k)}
      <article class="p-box">
        <h2>${nameOf(k.kid)}’s practice</h2>
        <p>${duration(k.seconds)} &middot; ${plural(k.rounds, 'round')} &middot; ${plural(k.earned, 'point')} earned</p>
        ${k.checkpoint ? `<p>${plural(k.checkpoint.sessions,'full session')} · ${k.checkpoint.pending ? plural(k.checkpoint.pending,'checkpoint')+' ready' : 'Next checkpoint at '+k.checkpoint.nextAt}</p>` : ''}
        ${['math', 'typing', k.kid==='bear'?'reading':'fractions', 'chess'].map(id => {
          const s = k[id];
          const description = id === 'typing' ? 'key accuracy' : 'correct';
          return `<div class="p-subject">
            <div class="p-row"><h3>${icon(({reading:'book',typing:'keyboard'})[id] || id, 20)}${subjectOf(id)}</h3>
            <span>${s.completed} of ${s.levels} levels</span></div>
            <progress aria-label="${subjectOf(id)} levels completed" value="${s.completed}" max="${s.levels}"></progress>
            ${s.firstMoves ? firstMoves.report(s.firstMoves) : ''}
            ${s.finishing ? `<p><b>Finishing review</b> · ${s.finishing.solved} of ${s.finishing.total} solved · ${s.finishing.done?'Complete':'Required before the next match'}</p>` : ''}
            <p>${s.firstMoves ? 'Quiz results · ' : ''}${s.total ? percent(s.accuracy) + ' ' + description + (id === 'typing' ? ' · ' + speed(k.wpm) : '') : 'No answers yet'}</p>
            ${id === 'typing' ? '<p>' + plural(s.plan.days, 'practice day') + ' · ' + plural(s.plan.rounds, 'full round') + ' today</p>' : ''}
            ${id==='reading' && s.stories ? `<p>Story questions · ${s.storyCorrect} of ${s.storyTotal} correct<br>Supporting sentences · ${s.evidenceCorrect} of ${s.evidenceTotal} correct</p>` : ''}
            ${s.focus.length ? '<p>Practice again · '+s.focus.map(esc).join(' · ')+'</p>' : ''}
          </div>`;
        }).join('')}
      </article>
    </div>
    ${coach.parent(k)}
    ${dictionaryHunt.parent(k)}
    ${dailyQuests.parent(k)}
    ${winter.parent(k)}
    ${familyGoal()}
    ${typingKeys(k)}
    ${skills(k)}
    ${recent(k)}`;
  }

  function typingKeys(k) {
    const scores = k.typing.keys || {};
    const keys = Object.keys(scores).map(key => {
      const {hits, misses} = scores[key];
      return {key, misses, tries: hits + misses, accuracy: hits / (hits + misses)};
    }).filter(s => s.tries > 0).sort((a, b) => a.accuracy - b.accuracy || b.misses - a.misses);
    if (!keys.length) return '';

    function keyRow(rows) {
      return `<ul class="p-keys">${rows.map(s => `<li>
        <kbd>${s.key === ' ' ? 'Space' : esc(s.key)}</kbd>
        <div><b>${percent(s.accuracy * 100)}</b>
        <p>${s.misses} of ${s.tries} missed</p></div>
      </li>`).join('')}</ul>`;
    }

    return `<article class="p-box"><h2>Typing by key</h2>
      <p>Lowest accuracy first. Capital and lowercase letters are tracked separately.</p>
      ${keyRow(keys.slice(0, 4))}
      ${keys.length > 4 ? `<details><summary>More keys (${keys.length - 4})</summary>${keyRow(keys.slice(4))}</details>` : ''}
    </article>`;
  }

  function table(headings, rows) {
    return `<table><thead><tr>${headings.map(s => `<th scope="col">${s}</th>`).join('')}</tr></thead>
      <tbody>${rows.map(row => `<tr>${row.map((cell, i) => `<td data-col="${headings[i]}">${cell}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
  }

  function skills(k) {
    const sorted = k.skills.slice().sort((a,b) => a.accuracy - b.accuracy || b.total - a.total);
    return `<article class="p-box"><h2>Skills</h2>${!sorted.length
      ? '<p>After practice, the skills that need the most review will appear first.</p>'
      : `<p>Lowest accuracy first. Typing counts keystrokes. Other subjects count answers.</p>
         ${table(['Skill', 'Subject', 'Prompts', 'Accuracy', 'Speed', 'Last tried'],
          sorted.slice(0, showAllSkills ? sorted.length : 5).map(s => [
            esc(s.skill), subjectOf(s.subject), s.total,
            `<strong class="${s.accuracy < 80 ? 'p-amber' : 'p-green'}">${percent(s.accuracy)}</strong>`,
            speed(s.wpm), date(s.last)
          ]))}
         ${sorted.length > 5 ? button('skills', showAllSkills ? 'Show fewer' : 'All ' + sorted.length + ' skills', 'arrowDown', 'p-link') : ''}`}
    </article>`;
  }

  function recent(k) {
    function roundName(r) {
      if (r.mode === 'pop') return 'game time pop quiz';
      if (r.mode === 'prep') return 'Quiz practice';
      if (r.mode === 'checkpoint') return 'Checkpoint ' + r.level;
      if (r.mode === 'flash') return r.level === 13 ? 'Mixed tables quiz' : '× ' + r.level + ' quiz';
      if (r.mode === 'drill') {
        const drill = (k[r.subject].drills || []).find(d => d.id === r.level);
        const title = drill ? esc(drill.title) : 'Drill ' + r.level;
        const sheet = r.subject === 'math' && r.level <= 2 && (r.count === 64 || r.total > 5);
        return sheet ? title + ' · 64 facts' : title;
      }
      return modeNames[r.mode] || 'Level ' + r.level + (r.replay ? ' replay' : '');
    }
    return `<article class="p-box"><h2>Recent rounds</h2>${!k.recent.length
      ? '<p>Finished rounds will appear here, newest first.</p>'
      : table(['When', 'Subject', 'Round', 'Score', 'Time', 'Speed', 'Points'],
          k.recent.slice(0, showAllRounds ? 30 : 5).map(r => [
            date(r.at, true), subjectOf(r.subject), roundName(r),
            r.mode === 'checkpoint' ? percent(r.accuracy) : r.subject === 'typing' ? percent(r.accuracy) + ' keys' : r.correct + ' / ' + r.total + (r.evidenceTotal ? ' · Clues ' + r.evidenceCorrect + ' / ' + r.evidenceTotal : ''),
            duration(r.seconds), speed(r.wpm), '+' + r.points
          ]))}
      ${k.recent.length > 5 ? button('rounds', showAllRounds ? 'Show fewer' : 'Last ' + k.recent.length + ' rounds', 'arrowDown', 'p-link') : ''}
    </article>`;
  }

  function rewardAction(k, r) {
    const edit = action === 'edit' || action === 'add';
    const redeem = action === 'redeem';
    const title = {add: 'New reward', edit: 'Edit reward', redeem: 'Redeem for ' + nameOf(k.kid) + '?', remove: 'Remove reward?'}[action];
    const label = edit ? 'Save reward' : redeem ? 'Redeem for ' + plural(r.cost, 'point') : 'Remove for both';
    return `<form class="p-reward-form" data-kind="${action}" data-id="${r.id || ''}">
      <h3>${title}</h3>
      ${edit ? `<div class="p-fields">
        <label>Reward for both players<input name="name" required maxlength="60" value="${esc(r.name)}" placeholder="Pick a family game"></label>
        <label>Points<input type="number" name="cost" min="1" max="9999" required value="${r.cost}"></label>
      </div>` : `<p><strong>${esc(r.name)}</strong> &middot; ${plural(r.cost, 'point')}</p>
      <p>${redeem ? nameOf(k.kid) + ' will have ' + plural(k.points - r.cost, 'point') + ' left.' : 'This removes it from both lists. Past redemptions will stay in the history.'}</p>`}
      <div class="p-row">${button('cancel', 'Cancel', '', 'p-soft')}
        <button type="submit" class="${action === 'remove' ? 'p-danger' : 'p-primary'}">${label}</button>
      </div>
    </form>`;
  }

  function sportsmanship(k, amount) {
    const name = nameOf(k.kid);
    const title = `<h2>${icon('chess', 22)} Chess sportsmanship</h2>`;
    if (action === 'deduct' || action === 'confirmDeduction') {
      const confirm = action === 'confirmDeduction';
      return `<article class="p-box p-sport">${title}
        <form data-kind="${action}" data-amount="${amount || ''}">
          ${confirm ? `<div><h3>Remove ${plural(amount, 'point')} from ${name}?</h3>
            <p>${name}’s balance will go from ${k.points} to <strong>${plural(k.points - amount, 'point')}</strong>. The chess score stays the same.</p></div>` :
            `<label>Points to remove from ${name} (up to ${k.points})
              <input type="number" name="amount" inputmode="numeric" min="1" max="${k.points}" required>
            </label>`}
          <div class="p-actions">
            ${button('cancel', 'Cancel', '', 'p-soft')}
            <button type="submit" class="${confirm ? 'p-danger' : 'p-primary'}">${confirm ? 'Remove ' + plural(amount, 'point') : 'Review deduction'}</button>
          </div>
        </form>
      </article>`;
    }
    return `<article class="p-box p-sport">
      <div class="p-row">
        <div>${title}<p>Game results never cost points. Only a parent can remove points for conduct.</p></div>
        ${button('deduct', 'Remove points from ' + name, '', 'p-soft', k.points ? '' : 'disabled')}
      </div>
      ${k.deductions.length ? `<details><summary>Recent deductions for ${name}</summary>
        ${k.deductions.map(d => `<p class="p-row"><span>${date(d.at, true)}</span><b>−${plural(d.cost, 'point')}</b></p>`).join('')}
      </details>` : ''}
    </article>`;
  }

  function rewards(k) {
    const past = data.redemptions.filter(entry => entry.kid === k.kid);
    return `<article class="p-box">
      <div class="p-row"><h2>Rewards for ${nameOf(k.kid)}</h2>${button('add', 'Add reward', 'plus', 'p-primary')}</div>
      <p>Both players share the list. Redeeming spends only ${nameOf(k.kid)}’s points.</p>
      ${data.rewards.length ? data.rewards.map(r => {
        const id = `data-id="${r.id}"`;
        const short = r.cost - k.points;
        return `<div class="p-item">
          <div><h3>${esc(r.name)}</h3><p>${plural(r.cost, 'point')}</p></div>
          <div class="p-row">
            ${button('edit', '', 'edit', 'p-soft', id + ' aria-label="Edit ' + esc(r.name) + '" title="Edit reward"')}
            ${button('remove', '', 'trash', 'p-soft', id + ' aria-label="Remove ' + esc(r.name) + '" title="Remove reward"')}
            ${button('redeem', short > 0 ? short + ' more needed' : 'Redeem', '', 'p-primary',
              id + (short > 0 ? ' disabled' : ' aria-label="Redeem ' + esc(r.name) + ' for ' + nameOf(k.kid) + '"'))}
          </div>
        </div>`;
      }).join('') : '<p>Add a reward above to give both players a way to spend points.</p>'}
    </article>
    <article class="p-box"><h2>Recent redemptions</h2>
      ${past.length ? table(['Reward', 'When', 'Points'], past.map(r => [esc(r.name), date(r.at, true), '−' + r.cost]))
        : `<p>No recent redemptions for ${nameOf(k.kid)}.</p>`}
    </article>`;
  }

  function render(message = '', reward = null) {
    if (!data) {
      panel.innerHTML = login(message);
    } else {
      const k = student();
      let content;
      if (page === 'pin') content = changePIN();
      else if (action === 'goal' || action === 'claim') content = familyAction();
      else if (action === 'popUse') content = confirmPass(k, reward);
      else if (action === 'deduct' || action === 'confirmDeduction') content = sportsmanship(k, reward);
      else if (action) content = players() + `<div class="p-box">${rewardAction(k, reward)}</div>`;
      else if (page === 'rewards') content = familyGoal() + players() + popQuiz(k) + previousPasses(k) + sportsmanship(k) + rewards(k);
      else content = players() + progress(k);
      panel.innerHTML = header() + feedback(message) + content;
    }
    if (message) window.scrollTo(0, 0);
    if (!data || page === 'pin' || action) {
      const first = $('input') || $('form button');
      first.focus();
    }
  }

  function fail(message) {
    const error = $('.p-error');
    $('.p-ok').textContent = '';
    error.textContent = message;
    error.focus();
  }

  function lock(message) {
    clearTimeout(timer);
    data = action = null;
    page = 'progress';
    showAllSkills = showAllRounds = false;
    render(message);
  }

  // Mirror the server's inactivity timeout. Local clicks do not renew its cookie.
  async function send(path, body, success) {
    if (busy) return;
    busy = true;
    const enabled = Array.from(panel.querySelectorAll('button:enabled'));
    enabled.forEach(b => { b.disabled = true; });
    try {
      const result = await api('/api/parent' + path, body);
      if (!panel.isConnected || (path !== '/login' && !data)) return;
      if (path === '/logout') {
        clearTimeout(timer);
        data = null;
        home();
        return;
      }
      if (path !== '/pin') data = result;
      action = null;
      if (page === 'pin') page = 'progress';
      clearTimeout(timer);
      timer = setTimeout(() => lock('Dashboard locked. Enter your PIN to return.'), 15 * 60 * 1000);
      render(success);
    } catch (err) {
      if (path === '/logout') {
        lock('Dashboard locked on this screen.');
        home();
      } else if (err.status === 401 && data) {
        lock('Session expired. Enter your PIN to return.');
      } else {
        panel.querySelectorAll('input[type="password"]').forEach(input => { input.value = ''; });
        fail(err.message);
        const input = $('input[type="password"]');
        if (input) input.focus();
      }
    } finally {
      enabled.forEach(b => { b.disabled = false; });
      busy = false;
    }
  }

  panel.addEventListener('click', event => {
    const b = event.target.closest('button[data-act]');
    if (!b || busy) return;
    const key = b.dataset.act;
    if (key === 'leave') return data ? send('/logout', {}) : home();
    if (key === 'refresh') return send('', undefined, 'Progress updated.');
    if (key === 'skills' || key === 'rounds') {
      if (key === 'skills') showAllSkills = !showAllSkills;
      else showAllRounds = !showAllRounds;
      render();
      return $(`[data-act="${key}"]`).focus({preventScroll: true});
    }
    action = null;
    if (key === 'fox' || key === 'bear') {
      kid = key;
      showAllSkills = showAllRounds = false;
    } else if (key === 'cancel') {
      if (page === 'pin') page = 'progress';
    } else if (key === 'popUse') {
      const k = student();
      const pass = (k.popPasses || [k.popQuiz]).find(p => p.date === b.dataset.date && !p.usedAt);
      if (!pass) return fail('Refresh the dashboard to see available game time passes.');
      action = key;
      return render('', pass);
    } else if (key === 'goal' || key === 'claim' || key === 'deduct') {
      action = key;
    } else if (['add','edit','redeem','remove'].includes(key)) {
      action = key;
      render('', key === 'add' ? {name: '', cost: 50} : data.rewards.find(r => r.id === Number(b.dataset.id)));
      return;
    } else {
      page = key;
    }
    render();
    if (['progress', 'rewards', 'fox', 'bear'].includes(key)) {
      $(`[data-act="${key}"]`).focus({preventScroll: true});
    }
  });

  panel.addEventListener('submit', event => {
    event.preventDefault();
    if (busy) return;
    const form = event.target;
    const values = new FormData(form);
    const pin = values.get('pin');
    const kind = form.dataset.kind;
    if (kind === 'login') return send('/login', {pin});
    if (kind === 'pin') {
      if (pin !== values.get('confirm')) return fail('New PINs must match.');
      return send('/pin', {current: values.get('current'), pin}, 'Parent PIN changed.');
    }
    if (kind === 'goal') {
      const name = values.get('name').trim();
      if (!name) return fail('Enter a family reward name.');
      return send('/family', {name, target: Number(values.get('target'))}, 'Family goal saved.');
    }
    if (kind === 'claim') {
      const {name, target} = data.family;
      return send('/family/redeem', {name, target}, 'Family reward redeemed.');
    }
    if (kind === 'popUse') {
      return send('/pop-quiz/use', {kid, date: form.dataset.date},
        nameOf(kid) + '’s ' + quizDay(form.dataset.date) + ' game time pass marked used. Points unchanged.');
    }
    if (kind === 'deduct') {
      action = 'confirmDeduction';
      return render('', Number(values.get('amount')));
    }
    if (kind === 'confirmDeduction') {
      const {points, walletVersion} = student();
      const amount = Number(form.dataset.amount);
      return send('/sportsmanship', {kid, points, walletVersion, amount},
        'Removed ' + plural(amount, 'point') + ' from ' + nameOf(kid) + ' for chess sportsmanship.');
    }
    const id = Number(form.dataset.id);
    if (kind === 'remove') return send('/remove', {id}, 'Reward removed.');
    if (kind === 'redeem') {
      const {name, cost} = data.rewards.find(r => r.id === id);
      return send('/redeem', {kid, id, cost, name, points: student().points}, name + ' redeemed for ' + nameOf(kid) + '.');
    }
    const reward = {name: values.get('name').trim(), cost: Number(values.get('cost'))};
    if (!reward.name) return fail('Enter a reward name.');
    if (kind === 'edit') reward.id = id;
    return send('/reward', reward, 'Reward saved.');
  });

  panel.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !busy) ($('[data-act="cancel"]') || $('[data-act="leave"]')).click();
  });
  render();
};
