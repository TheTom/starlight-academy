'use strict';

// Built-in rounds and data-only packs have separate progress. Opening a pack
// never replaces a saved lesson. The server checks answers and awards points.
function libraryLink() {
  if (!packCounts[kid] || profile.active?.seconds) return '';
  return btn('library', icon('book', 24) +
    '<span>Lesson packs<small>' + grades[kid] + ' · ' + plural(packCounts[kid], 'pack') +
    '</small></span>' + icon('arrowRight', 19), 'practice-link library-link');
}

(() => {
  let packs, pack, lesson, queue, index, points;
  const count = item => item.cards.filter(card => card.done).length;
  const listen = () => btn('packListen', icon('sound', 18) + ' Listen', 'inline-link');

  async function library() {
    packs = await api('/api/packs?kid=' + kid);
    const groups = packs.map((item, group) => {
      const rows = item.lessons.map((entry, row) => {
        const n = count(entry);
        const label = n === entry.cards.length ? 'Replay' : n ? 'Continue' : 'Start';
        return btn('packStart:' + group + ':' + row,
          '<i>' + (n === entry.cards.length ? icon('check', 20) : row + 1) + '</i>' +
          '<span>' + esc(entry.title) + '<small>' + n + ' of ' + entry.cards.length +
          ' cards solved</small></span><strong>' + label + '</strong>' + icon('arrowRight', 17), 'pack-item');
      }).join('');
      return '<section><h2>' + esc(item.title) + '</h2>' + rows + '</section>';
    }).join('');
    page('Lesson packs', '<p class="desc">Earn 2 points the first time you solve each card. Take your time!</p>' +
      groups, 'pack-library');
  }

  function begin(group, row) {
    pack = packs[group];
    lesson = pack.lessons[row];
    const pending = lesson.cards.filter(card => !card.done);
    queue = pending.length ? pending : lesson.cards;
    index = 0;
    points = 0;
    page(esc(lesson.title), '<div class="pre-icon">' + icon('book', 36) + '</div>' +
      '<p class="pack-text">' + esc(lesson.intro) + '</p><p class="rule">' +
      (pending.length ? plural(pending.length, 'card') + ' left' : 'Practice again · Already earned') +
      '</p><div class="actions">' + listen() + btn('packDraw', 'Let’s play', 'primary') + '</div>',
      'pack-card', 'library');
  }

  function draw() {
    const card = queue[index];
    const options = card.choices.map((choice, i) =>
      btn('packPick:' + i, esc(choice), 'soft')).join('');
    page(esc(lesson.title), '<p class="tag">Card ' + (index + 1) + ' of ' + queue.length + '</p>' +
      meter(index / queue.length) + '<p class="pack-text">' + esc(card.prompt) + '</p>' +
      '<div class="pack-choices">' + options + '</div><div class="pack-feedback" role="status"></div>' +
      listen(), 'pack-card', 'library');
  }

  async function pick(i) {
    const card = queue[index];
    const result = await api('/api/packs/answer', {
      kid, pack: pack.id, lesson: lesson.id, card: card.id, answer: card.choices[i]
    });
    applyReward(result);
    if (!result.correct) {
      $('.pack-feedback').textContent = 'Try again. ' + result.explain;
      return;
    }
    card.done = true;
    points += result.points;
    bell([523, 659, 784]);
    const last = index === queue.length - 1;
    page(last ? 'Lesson complete!' : 'You got it!', coach.award(result.points) +
      '<p class="pack-text">' + esc(result.explain) + '</p>' +
      (last ? '<p class="rule">' + pointText(points) + ' earned this time</p>' : '') +
      '<div class="actions">' + listen() +
      (last ? btn('library', 'More lessons', 'primary') : btn('packNext', 'Next card', 'primary')) +
      '</div>', 'pack-card', 'library');
  }

  Object.assign(actions, {
    library, packStart: begin, packDraw: draw, packPick: pick,
    packNext: () => { index++; draw(); },
    packListen: () => say(Array.from(root.querySelectorAll('.pack-text, .pack-choices button, .pack-feedback'),
                                    node => node.textContent).join('. '))
  });
})();
