'use strict';
window.workedSteps = (function () {
  const places = ['one', 'ten', 'hundred', 'thousand'];
  const digits = n => String(n).split('').reverse().map(Number);
  const units = (n, index) => n + ' ' + places[index] + (n === 1 ? '' : 's');

  // Only validated integers and fixed text enter the markup. No question,
  // submitted answer, hint, or other free-form text is interpolated.
  function equation(q) {
    const view = q.visual || {};
    if (view.type === 'division') return [view.a, '÷', view.b];
    if (Array.isArray(q.factors)) return [q.factors[0], '×', q.factors[1]];
    if (view.type === 'bar') {
      if (view.whole === null) return [view.left, '+', view.right];
      if (view.right === null) return [view.whole, '−', view.left];
    }
    const parts = /^(\d{1,4})\s*([+−×÷-])\s*(\d{1,4})$/.exec(q.prompt);
    return parts ? [Number(parts[1]), parts[2] === '-' ? '−' : parts[2], Number(parts[3])] : [];
  }

  function solution(rows, notes, footer) {
    return `<section class="worked"><details>
      <summary>Show steps<span class="wk-counter"></span></summary>
      <div class="wk-controls" role="group" aria-label="Worked example">
        <button type="button" data-walk="back" aria-label="Previous step">Back</button>
        <button type="button" data-walk="play">Pause</button>
        <button type="button" data-walk="next">Next step</button>
        <button type="button" data-walk="replay">Replay</button>
      </div>
      <div class="wk-body">
        <table aria-hidden="true"><tbody>${rows.join('')}</tbody></table>
        <ol>${notes.map(note => '<li>' + note + '</li>').join('')}</ol>
      </div>
      <p class="wk-check" data-from="${notes.length - 1}">${footer}</p>
    </details></section>`;
  }

  // The same HTML can be inserted by a lesson or after a missed question.
  // Own playback per <details> so closing it or leaving the page stops it.
  const players = new WeakMap();
  const reduced = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function show(details, step, play) {
    const notes = details.querySelectorAll('li');
    const last = notes.length - 1;
    const previous = players.get(details);
    if (previous) clearTimeout(previous.timer);
    if (!details.open || !details.isConnected) return;
    const playing = play && step < last && !reduced();
    const state = {step, playing};
    players.set(details, state);
    const control = key => details.querySelector('[data-walk="' + key + '"]');
    details.querySelector('.wk-counter').textContent = ' · ' + (step + 1) + ' of ' + notes.length;
    control('back').disabled = step === 0;
    control('next').disabled = control('play').disabled = step === last;
    control('play').hidden = reduced();
    control('play').textContent = step === last ? 'Done' : playing ? 'Pause' : 'Play';
    notes.forEach((li, index) => {
      if (index === step) li.setAttribute('aria-current', 'step');
      else li.removeAttribute('aria-current');
    });
    details.querySelectorAll('[data-from], [data-lit], [data-cross]').forEach(el => {
      const d = el.dataset;
      el.classList.toggle('wk-future', step < Number(d.from));
      el.classList.toggle('wk-plain', step < Number(d.cross));
      const active = d.lit === 'all' || step === Number(d.lit) || (d.values && step === Number(d.from));
      el.classList.toggle('wk-lit', Boolean(active));
      if (d.values) el.textContent = d.values.split(',')[step] || '';
    });
    if (playing) {
      const words = notes[step].textContent.trim().split(/\s+/).length;
      state.timer = setTimeout(() => show(details, step + 1, true), Math.max(5000, words * 460));
    }
  }

  if (typeof document !== 'undefined') {
    document.addEventListener('toggle', e => {
      const details = e.target;
      if (!details.matches('.worked > details')) return;
      show(details, 0, true);
      if (details.open) details.scrollIntoView({block: 'nearest'});
    }, true);
    document.addEventListener('click', e => {
      const button = e.target.closest('.worked button[data-walk]');
      if (!button) return;
      const details = button.closest('details');
      const state = players.get(details);
      if (!state) return;
      switch (button.dataset.walk) {
        case 'back': show(details, state.step - 1, false); break;
        case 'next': show(details, state.step + 1, false); break;
        case 'play': show(details, state.step, !state.playing); break;
        case 'replay': show(details, 0, true); break;
      }
    });
    // Keep Enter on a playback control from also submitting the next exercise.
    document.addEventListener('keydown', e => {
      if (e.key === 'Enter' && e.target.closest('.worked')) e.stopPropagation();
    });
  }

  function stack(a, op, b, result) {
    const top = digits(a), bottom = digits(b);
    const size = Math.max(top.length, bottom.length);
    const width = Math.max(size, String(result).length);
    const working = Array.from({length: size}, (_, i) => top[i] || 0);
    const marks = [], changes = [], notes = [];
    function mark(column, step, value) {
      if (!changes[column]) changes[column] = [];
      changes[column][step] = value;
      marks[column] = value;
    }
    let carry = 0;

    for (let i = 0; i < size; i++) {
      const subtract = op === '−';
      const y = op === '×' ? b : bottom[i] || 0;
      const label = places[i][0].toUpperCase() + places[i].slice(1) + 's';
      let line = `<strong>${label}.</strong> `;
      if (subtract && working[i] < y) {
        // Cross a run of zeroes one exchange at a time (e.g. 500 − 27).
        let j = i + 1;
        while (j < size && working[j] === 0) j++;
        for (; j > i; j--) {
          line += 'Trade ' + units(1, j) + ' for ' + units(10, j - 1) + '. ';
          mark(j, i, --working[j]);
          working[j - 1] += 10;
          mark(j - 1, i, working[j - 1]);
        }
      }
      const x = working[i];
      const value = (subtract ? x - y : op === '×' ? x * y : x + y) + carry;
      line += `<span>${x} ${op} ${y}${carry ? ' + ' + carry : ''} = ${value}.</span>`;
      carry = Math.floor(value / 10);
      if (carry && i < size - 1) {
        mark(i + 1, i, carry);
        line += ' Write ' + (value % 10) + ' and carry ' + units(carry, i + 1) + '.';
      } else if (carry) {
        line += ' Write both digits.';
      }
      notes.push(line);
    }

    function row(sign, values, style) {
      let cells = '<td>' + sign + '</td>';
      for (let i = width - 1; i >= 0; i--) {
        const digit = values[i] == null ? '' : values[i];
        const crossed = values === top && op === '−' && marks[i] != null;
        const changed = changes[i] && changes[i].findIndex(v => v != null);
        const step = Math.min(i, size - 1);
        let attrs = '';
        if (digit !== '') {
          if (values === marks) {
            // A tens digit can change twice, first lending and then borrowing.
            let n = '';
            const stages = notes.map((_, s) => {
              if (changes[i][s] != null) n = changes[i][s];
              return n;
            });
            attrs = `data-from="${changed}" data-lit="${step}" data-values="${stages.join(',')}"`;
          } else if (style === 'wk-value') {
            attrs = `data-from="${step}" data-lit="${step}"`;
          } else {
            attrs = `data-lit="${op === '×' && values === bottom ? 'all' : step}"`;
            if (crossed) attrs += ` data-cross="${changed}"`;
          }
        }
        cells += '<td ' + attrs + '>' + (crossed ? '<s>' + digit + '</s>' : digit) + '</td>';
      }
      return `<tr class="${style}">${cells}</tr>`;
    }
    const rows = [];
    if (marks.length) rows.push(row('', marks, 'wk-marks'));
    rows.push(row('', top, ''), row(op, bottom, 'wk-line'), row('', digits(result), 'wk-value'));
    return solution(rows, notes, `${a} ${op} ${b} = ${result}`);
  }

  function division(a, b, quotient, remainder) {
    const source = String(a), width = source.length;
    const skip = width - String(quotient).length;
    function row(value, end, style, start, step) {
      const text = String(value);
      const first = end - text.length + 1;
      let cells = '';
      // Column -1 holds either the divisor or the leading subtraction sign.
      for (let i = -1; i < width; i++) {
        let digit = text[i - first] || '';
        let rule = '';
        if (style === 'dividend') {
          if (i === -1) digit = b;
          else rule = 'wk-roof';
        } else if (style === 'product') {
          if (i === first - 1) digit = '−';
          if (i >= start && i <= end) rule = 'wk-under';
        }
        const index = step == null ? Math.max(0, i - skip) : step;
        const from = style === 'dividend' ? '' : `data-from="${index}"`;
        const lit = digit ? `data-lit="${index}"` : '';
        cells += `<td class="${rule}" ${from} ${lit}>${digit}</td>`;
      }
      return `<tr class="${style === 'value' ? 'wk-value' : ''}">${cells}</tr>`;
    }

    const rows = [row(quotient, width - 1, 'value'), row(a, width - 1, 'dividend')];
    const notes = [];
    let part = 0;
    for (let i = 0; i < width; i++) {
      const next = Number(source[i]);
      part = part * 10 + next;
      if (!notes.length && part < b && i < width - 1) continue;
      const digit = Math.floor(part / b), product = digit * b, left = part - product;
      let line = '';
      if (notes.length) {
        rows.push(row(part, i, 'part', null, notes.length));
        line = 'Bring down ' + next + '. ';
      } else if (i > 0) {
        line = 'Start with ' + part + '. ';
      }
      if (digit === 0) {
        line += `${b} is bigger than ${part}. <strong>Write 0.</strong> `;
      } else {
        const times = digit === 1 ? 'once' : digit + ' times';
        line += `${b} fits into ${part} <strong>${times}</strong>. <span>${b} × ${digit} = ${product}.</span> `;
      }
      line += `<span>${part} − ${product} = ${left}.</span>`;
      notes.push(line);
      rows.push(row(product, i, 'product', i - String(part).length + 1, notes.length - 1));
      part = left;
    }
    rows.push(row(remainder, width - 1, 'value', null, notes.length));
    notes.push(`The answer is <strong>${quotient}</strong> with a remainder of <strong>${remainder}</strong>. ${remainder} is less than ${b}.`);
    return solution(rows, notes, `Check &nbsp; ${quotient} × ${b} + ${remainder} = ${a}`);
  }

  return function workedSteps(question, answer) {
    if (!question || (question.kind && question.kind !== 'math')) return '';
    let [a, op, b] = equation(question);
    if (![a, b].every(n => Number.isInteger(n) && n >= 0 && n <= 9999) || (a < 10 && b < 10)) return '';
    const expected = String(answer).toLowerCase().replace(/\s/g, '');
    if (op === '÷') {
      if (b === 0) return '';
      const quotient = Math.floor(a / b), remainder = a % b;
      if (expected !== quotient + 'r' + remainder && (remainder || expected !== String(quotient))) return '';
      return division(a, b, quotient, remainder);
    }
    if (op === '×' && a < 10) [a, b] = [b, a];
    if ((op === '×' && b > 9) || (op === '−' && a < b)) return '';
    const result = op === '×' ? a * b : op === '+' ? a + b : a - b;
    return expected === String(result) ? stack(a, op, b, result) : '';
  };
})();
