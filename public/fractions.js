'use strict';
window.fractions = (() => {
  const repeat = (n, draw) => Array.from({length: n}, (_, i) => draw(i)).join('');
  const units = ['', 'whole', 'half', 'third', 'fourth', 'fifth', 'sixth', 'seventh',
    'eighth', 'ninth', 'tenth', 'eleventh', 'twelfth'];
  const signs = {'<': 'less than', '=': 'equal to', '>': 'greater than'};
  function spoken(text) {
    return String(text).replace(/\b(\d+) (\d+\/\d+)\b/g, '$1 and $2').replace(/\b(\d+)\/(\d+)\b/g, (_, n, d) => {
      if (!units[d]) return n + ' over ' + d;
      return n + ' ' + (n === '1' ? units[d] : d === '2' ? 'halves' : units[d] + 's');
    }).replace(/\bL\b/g, 'litre').replace(/□/g, 'box').replace(/−/g, ' minus ').replace(/[<=>]/g, sign => ' ' + signs[sign] + ' ');
  }
  function format(text) {
    // Keep the slash in textContent for voice playback and answer matching.
    return esc(text).replace(/\b(\d+ \d+\/\d+)\b/g, '<span class="fr-mixed">$1</span>').replace(/\b(\d+)\/(\d+)\b/g, (part, n, d) =>
      `<span class="fr-number" role="img" aria-label="${spoken(part)}"><span>${n}<i hidden>/</i></span><span>${d}</span></span>`);
  }
  const fraction = ([n, d]) => n + '/' + d;
  const difference = ([a,b], [c,d]) => a*d - c*b;
  const percent = (n, d) => 100 * n / d + '%';
  const attr = (action, name) => `data-fr="${esc(action)}" aria-label="${esc(spoken(name))}"`;
  const tool = (action, label, name, css = '') =>
    `<button type="button" class="${css}" ${attr(action, name)}>${label}</button>`;

  // The same drawing functions serve guided exploration and scored items.
  // Only lessons supply an interactive piece or a guide mark.
  function pie(n, d, piece) {
    const point = i => {
      const angle = i * Math.PI * 2 / d;
      return (60 + 53 * Math.sin(angle)) + ' ' + (60 - 53 * Math.cos(angle));
    };
    const slices = repeat(d, i => {
      const part = piece?.(i);
      const attrs = part?.action ? `role="button" tabindex="0" ${attr(part.action, part.name)} aria-pressed="${part.pressed}"` : '';
      const style = part?.style ?? (i < n ? 'fr-filled' : '');
      if (d === 1) return `<circle cx="60" cy="60" r="53" class="${style}"/>`;
      return `<path d="M60 60L${point(i)}A53 53 0 0 1 ${point(i+1)}Z" class="${style}" ${attrs}/>`;
    });
    return `<svg viewBox="0 0 120 120" class="fr-pie" ${piece ? '' : 'aria-hidden="true"'}>
      <circle cx="60" cy="60" r="59" fill="#ffdc98" stroke="#bd753a"/>
      <g fill="#fffcf0" stroke="#815437" stroke-width="1.2" stroke-linejoin="round">${slices}</g></svg>`;
  }

  function bottle(n, d) {
    // Capacity runs from the flat base to the full mark below the shoulders.
    const y = 160 - 112 * n / d;
    const ticks = repeat(d - 1, i => {
      const at = 160 - 112 * (i + 1) / d;
      return `<path d="M21 ${at}H79" stroke="#163e63" stroke-opacity=".45" stroke-dasharray="3 2"/>
        <path d="M21 ${at}H31" stroke="#163e63" stroke-width="1.8"/>`;
    });
    return `<svg class="fr-bottle" viewBox="0 0 100 178" aria-hidden="true">
      <path d="M35 12H65V23Q83 29 83 46V160Q83 167 76 167H24Q17 167 17 160V46Q17 29 35 23Z"
        stroke="#315674" stroke-width="2.4" fill="#eef9ff"/>
      <rect x="21" y="${y}" width="58" height="${160-y}" class="fr-filled"/>
      <path d="M21 48H79M21 160H79" stroke="#315674" stroke-width="2"/>
      <path d="M28 42V153" stroke="white" stroke-width="5" opacity=".55" stroke-linecap="round"/>
      ${ticks}
      <rect x="31" y="5" width="38" height="13" rx="4" class="fr-filled" stroke="#315674" stroke-width="2"/>
      <path d="M40 8V15M46 8V15M52 8V15M58 8V15" stroke="#fff" opacity=".75" stroke-width="2"/>
    </svg>`;
  }

  function bar(n, d, wholes = 1, piece) {
    return `<div class="fr-bar" style="--parts:${d}">${repeat(wholes, w =>
      '<div>' + repeat(d, i => {
        const index = w * d + i;
        const part = piece?.(index);
        const style = part?.style ?? (index < n ? 'fr-filled' : '');
        return part?.action
          ? `<button type="button" class="${style}" ${attr(part.action, part.name)} aria-pressed="${part.pressed}"></button>`
          : `<i class="${style}"></i>`;
      }) + '</div>')}</div>`;
  }

  function line(n, d, wholes, marks = []) {
    const steps = d * wholes;
    const ticks = repeat(steps + 1, i => {
      const whole = i % d === 0;
      return `<i class="${whole ? 'fr-major' : ''}" style="left:${percent(i, steps)}">${whole ? '<b>' + i / d + '</b>' : ''}</i>`;
    });
    return `<div class="fr-axis">${ticks}
      ${marks.map(i => `<span class="fr-pin" style="left:${percent(i, steps)}"></span>`).join('')}
      <span class="fr-dot" style="left:${percent(n, steps)}"></span></div>`;
  }

  function diagram({model, parts, labels}, pick, done = false) {
    const wholes = Math.max(1, ...parts.map(([n,d]) => Math.ceil(n / d)));
    const drawings = {bar, wall: bar, line, pie: (n,d) => pie(n,d), bottle};
    const cards = parts.map(([n,d], i) => {
      const shape = drawings[model](n, d, wholes);
      const label = labels[i];
      const caption = label ? `<b class="fr-label">${format(label)}</b>` : '';
      const content = caption + `<div class="fr-model">${shape}</div>`;
      const description = model === 'line'
        ? `Line from 0 to ${wholes}. ${d} steps per whole. Dot at step ${n}.`
        : `${model === 'wall' ? 'strip' : model}. ${n} parts shaded. ${d} parts in each whole.`;
      const name = label ? label + '. ' + description : description;
      if (!pick) return `<div class="fr-card" role="img" aria-label="${esc(spoken(name))}">${content}</div>`;
      const rank = pick.indexOf(i);
      return `<button type="button" class="fr-card" ${attr('pick-' + i, name)} ${done || rank >= 0 ? 'disabled' : ''}>
        ${content}${rank >= 0 ? '<span class="fr-rank">' + (rank + 1) + '</span>' : ''}</button>`;
    });
    return `<div class="fr-diagram fr-${model === 'pie' ? 'pies' : model + 's'}">${cards.join('')}</div>`;
  }

  function practice(q) {
    const list = q.choices.some(value => value.includes(','));
    const split = q.prompt.match(/^(.+\?)\s+(.+?)\s+□\s+(.+)$/);
    const prompt = split ? `${format(split[1])}<span class="fr-comparison">
      ${format(split[2])}<i role="img" aria-label="box"><span hidden>□</span></i>${format(split[3])}</span>` : format(q.prompt);
    // Let the child sketch an answer on the empty strip. Only the separate
    // choice buttons submit work, and no correct quantity is needed here.
    const picture = q.level === 3 && q.visual.model === 'bar'
      ? `<div class="fr-paint">${bar(0,q.visual.parts[0][1],1,i => ({
          action:'paint-' + i, name:'Paint part ' + (i+1), pressed:false
        }))}<small>Tap a part to paint it. Tap again to clear it.</small></div>`
      : diagram(q.visual);
    const buttons = q.choices.map((value, i) => btn('pickChoice:' + i, format(value), 'soft',
      `aria-label="${esc(spoken(value))}"`)).join('');
    return `<div class="fr-practice">
      <h1 class="story">${prompt}</h1>
      ${picture}
      <div class="choices fr-choices${list ? ' fr-order' : ''}">${buttons}</div>
      <div class="help">${btn('hint', icon('bulb',19) + ' Hint', 'inline-link')}
        ${btn('say', icon('sound',19) + ' Listen', 'inline-link')}</div>
      <div class="clue" hidden>${format(q.hint)}</div>
    </div>`;
  }

  function init(q) {
    root.querySelectorAll('.fr-paint button').forEach(piece => {
      piece.onclick = () => {
        piece.setAttribute('aria-pressed', String(piece.classList.toggle('fr-filled')));
        bell([523], .025);
      };
    });
    const rows = root.querySelectorAll('.fr-practice .fr-card');
    if (q.visual.parts.length < 2 || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    // Guide the eye in reading order without delaying any controls.
    rows.forEach((row, i) => row.animate?.([{opacity: .45}, {opacity: 1}], {duration: 220, delay: i * 120, fill: 'backwards'}));
  }

  const start = level => ({
    count: ({1:1, 5:0, 7:4, 10:7, 15:2})[level] ?? 0,
    parts: new Set(), order: [], pick: null, sign: '', alternate: false
  });
  const example = (model, parts, labels = parts.map(fraction)) => ({model, parts, labels});
  const swapExample = () => tool('swap', icon('mix',18) + ' Switch example', 'Switch example', 'inline-link');
  function stepper(n, min, max, label) {
    const step = (action, mark, name, stop) => `<button type="button" class="soft"
      ${attr(action, name)} ${stop ? 'disabled' : ''}>${mark}</button>`;
    return `<div class="fr-steps">${step('down', '−', 'One less', n <= min)}
      <b>${esc(label)}</b>${step('up', '+', 'One more', n >= max)}</div>`;
  }

  // Move from a physical action, through aligned models, to the number sentence.
  function build(level, s) {
    const n = s.count;
    if (level === 1) return [
      'Four friends share one pie. Use + to give each friend one equal slice.',
      pie(1,n) + stepper(n,1,8,plural(n,'slice')),
      n === 1 ? 'One whole pie' : 'One slice = 1/' + n,
      n === 4 ? 'Four equal pieces make a whole. Each friend gets one fourth.' :
        n < 4 ? 'We need one slice for each of the four friends.' : 'Some slices would be left over. Try fewer pieces.',
      n === 4
    ];
    if (level === 10) return [
      'Each bottle holds 1 litre. Add tenths to the second bottle until the amounts match.',
      diagram(example('bottle', [[1,1],[n,10]], ['1 L', n + '/10 L'])) + stepper(n,0,10,plural(n,'tenth')),
      '1 L ' + (n === 10 ? '=' : '>') + ' ' + n + '/10 L',
      n === 10 ? 'Ten tenths fill the bottle. Both hold one litre.' : 'Each step adds one tenth of a litre. Look at the two paint levels.',
      n === 10
    ];
    const beyond = level === 7;
    const middle = level === 15;
    const swap = swapExample();
    if (middle && s.alternate) {
      const parts = n + 2;
      return [
        'Change the number of equal parts on the middle line. Move its dot between the other two.',
        diagram(example('line', [[2,6],[2,parts],[2,4]])) + stepper(n,1,6,parts + ' parts') + swap,
        '2/6 < ' + (parts === 5 ? '2/5' : '?') + ' < 2/4',
        'All three dots are two hops from zero. More parts make shorter hops.', parts === 5
      ];
    }
    const d = middle ? 8 : 5;
    const goal = beyond ? 7 : 3;
    const mark = n + '/' + d;
    const task = beyond ? 'A bar holds five equal parts. Add fifths until you have 7/5.' :
      middle ? 'Move the dot to the eighth between the two gold marks.' :
      'Start at zero. Hop to 3/5 with the + button.';
    const body = (beyond ? bar(n,d,2) : '') + line(n,d,beyond ? 2 : 1,middle ? [2,4] : []) +
      stepper(n,0,beyond ? 10 : d,plural(n,beyond ? 'fifth' : 'hop'));
    const equation = middle ? '2/8 < ' + (n === goal ? mark : '?') + ' < 4/8' :
      beyond && n >= 5 ? '5/5 + ' + (n-5) + '/5 = ' + mark : 'You are at ' + mark;
    const help = beyond ? 'Every five fifths make one whole. The next parts belong to the second bar.' :
      middle ? 'Each gap is one eighth. Stop between the two marks.' : 'Count the spaces you cross. Zero is the start.';
    return [task, body + (middle ? swap : ''), equation, n === goal ? ({
      5:'Three hops of one fifth take you to three fifths.',
      7:'Seven fifths make one whole and two more fifths.',
      15:'Three eighths is larger than two eighths and smaller than four eighths.'
    })[level] : help, n === goal];
  }

  function shade(level, s) {
    const [task, total, goal, success] = ({
      2: ['Tap three slices to share with your friends. Tap a slice again to put it back.', 6, 3,
        'Three of six equal pieces are shaded. That is three sixths.'],
      3: ['Paint 3/5 of the strip. Tap a part to paint it or wipe it clean.', 5, 3,
        'The bottom number tells us there are five equal parts. The top tells us to paint three.'],
      6: ['You finished 2/3 of your homework. Tap what is left to finish the whole.', 3, 1,
        'One third was left. Two thirds and one third make a whole.'],
      16: ['You have 7/8 of a ribbon. Tap three colored pieces to cut off 3/8.', 8, 3,
        'Seven eighths minus three eighths leaves four eighths. The piece size stays the same.']
    })[level];
    function piece(i) {
      if (level === 6 && i < 2) return {style: 'fr-filled'};
      if (level === 16 && i === 7) return {style: 'fr-empty'};
      const pressed = s.parts.has(i);
      const style = level === 16 ? (pressed ? 'fr-cut' : 'fr-filled') :
        pressed ? (level === 6 ? 'fr-added' : 'fr-filled') : '';
      return {action:'part-' + i, name:'Piece ' + (i+1) + ' of ' + total, pressed, style};
    }
    const n = s.parts.size;
    const model = level === 2 ? pie(0,total,piece) : bar(0,total,1,piece);
    const equation = level === 6 ? '2/3 + ' + (n ? '1/3' : '?') + ' = 1' :
      level === 16 ? '7/8 − ' + n + '/8 = ' + (7-n) + '/8' : n + ' out of ' + total + ' = ' + n + '/' + total;
    const help = n > goal ? 'Tap a piece again to undo it.' :
      level === 16 ? 'The pale end was never part of your ribbon. Count only the blue pieces.' :
      level === 6 ? 'The blue pieces are done. How much is still blank?' :
      'All the pieces are equal. Count how many you have colored.';
    return [task, model, equation, n === goal ? success : help, n === goal];
  }

  function terms(_, s) {
    const name = s.pick === 0 ? 'numerator' : 'denominator';
    const number = `<div class="fr-terms">${tool('pick-0','3','3, top number', s.pick===0 ? 'chosen' : '')}
      ${tool('pick-1','5','5, bottom number', s.pick===1 ? 'chosen' : '')}</div>`;
    return ['Tap the top and bottom numbers to see what each one counts.',
      number + bar(3,5), s.pick === null ? 'Three fifths' : 'The ' + name,
      s.pick === null ? 'A fraction describes equal parts of one whole.' : s.pick === 0 ?
        'The numerator counts the shaded parts. There are three.' :
        'The denominator counts all the equal parts in a whole. There are five.', s.pick !== null];
  }

  // Each smaller denominator divides the largest in these examples. Recut
  // the strips in place, keeping their order and any ranks already chosen.
  function recut(parts, s, done) {
    const base = Math.max(...parts.map(pair => pair[1]));
    const visible = s.refined ? parts.map(([n,d]) => [n * base / d, base]) : parts;
    const label = s.refined ? 'Show original pieces' : 'Show all in ' + units[base] + 's';
    return diagram(example('bar',visible), done === undefined ? null : s.order, done) +
      tool('refine', label, label, 'inline-link');
  }

  function compare(level, s) {
    const [task, model, parts, help] = level === 8 ? [
      'Use the painted strips to compare the amounts. Pick the sign that fits.',
      'bar', s.alternate ? [[4,5],[7,5]] : [[1,5],[2,5]],
      'The pieces are the same size. More fifths means more paint.'
    ] : level === 12 ? [
      'Both dots are two hops from zero. Choose the sign that compares their positions.',
      'line', [[2,3],[2,5]], 'Thirds are bigger than fifths. Two thirds land farther to the right.'
    ] : level === 21 ? [
      'Which sign fits? Try cutting the strips into matching pieces.',
      'bar', s.alternate ? [[3,4],[5,8]] : [[2,3],[5,6]],
      s.alternate ? 'Each fourth splits into two eighths. Three fourths cover six eighths.' :
        'Each third splits into two sixths. Two thirds cover four sixths.'
    ] : [
      'Compare the blue amount to the green amount. Choose the sign.',
      'bar', s.alternate ? [[9,8],[8,8]] : [[5,8],[4,8]],
      s.alternate ? 'Eight eighths make a whole. Nine eighths go one part past it.' :
        'Four eighths are exactly half. Five eighths are one piece more.'
    ];
    const labels = parts.map(fraction);
    if (level === 14) labels[1] = s.alternate ? '1' : '1/2';
    const diff = difference(...parts);
    const correct = diff < 0 ? '<' : diff > 0 ? '>' : '=';
    const buttons = Object.keys(signs).map(sign =>
      tool('sign-' + sign, esc(sign), signs[sign], s.sign === sign ? 'soft chosen' : 'soft')).join('');
    const controls = '<div class="fr-signs">' + buttons + '</div>' +
      (level === 12 ? '' : swapExample());
    const body = level === 21 ? recut(parts,s) : diagram(example(model,parts,labels));
    return [task, body + controls,
      labels[0] + ' ' + (s.sign === correct ? correct : '?') + ' ' + labels[1], s.sign && s.sign !== correct ?
        'Try again. The open side of the sign points to the larger amount.' : help, s.sign === correct];
  }

  function order(level, s) {
    const [model, parts, help] = ({
      9: ['bar', [[3,6],[5,6],[1,6]], 'Each strip is split into sixths. Compare the number of shaded pieces.'],
      11: ['bottle', [[3,5],[3,10],[3,8]], 'Each bottle holds three parts. Fifths are bigger than eighths or tenths.'],
      13: ['pie', [[2,4],[2,6],[2,3]], 'Each pie shows two slices. More cuts make each slice smaller.'],
      22: ['bar', s.alternate ? [[5,6],[1,2],[2,3]] : [[3,4],[1,2],[5,8]],
        s.alternate ? 'How many sixths make a half? How many make two thirds?' :
          'Use eighths to count the pieces. Start with the shortest shaded length.']
    })[level];
    const bottles = level === 11;
    const sorted = parts.map((_,i) => i).sort((a,b) => difference(parts[a], parts[b]));
    const rank = bottles ? [sorted[2]] : sorted;
    const labels = parts.map(fraction);
    const done = s.order.length === rank.length;
    const wrong = s.pick !== null && !s.order.includes(s.pick);
    const equation = done ? sorted.map(i => labels[i]).join(' < ') :
      bottles ? 'Which holds the most?' : sorted.map((i, k) => k < s.order.length ? labels[i] : '?').join(' < ');
    return [bottles ? 'These bottles are the same size. Tap the one with the most paint.' :
      'Tap the ' + (model === 'bar' ? 'strips' : 'pies') + ' in order from least to greatest.',
      level === 22 ? recut(parts,s,done) + swapExample() : diagram(example(model,parts), s.order, done), equation,
      done && level === 22 ? 'The pieces changed size, but the shaded lengths stayed in the same order.' :
        wrong && !done ? 'Look again. ' + help : help, done, rank];
  }

  // Every wall row spans exactly one whole. Detect matching boundaries using
  // integers so a visual alignment can never be a rounded near miss.
  function wall(level, s) {
    const [n,d] = level === 17 ? (s.alternate ? [1,4] : [1,2]) : (s.alternate ? [1,3] : [2,3]);
    const target = fraction([n,d]);
    const matches = k => (n*k) % d === 0;
    const equivalent = k => fraction([n*k/d,k]);
    const rows = repeat(12, i => {
      const k = i + 1;
      const active = k === d || (s.parts.has(k) && matches(k));
      const label = active ? format(equivalent(k)) : k === 1 ? '1' : format('1/' + k);
      const name = k === 1 ? 'One whole' : k + ' equal pieces';
      return `<button type="button" ${attr('row-' + k, name)} aria-pressed="${active}">
        <b>${label}</b>${bar(active ? n*k/d : 0,k)}</button>`;
    });
    const model = `<div class="fr-wall" style="--target:${percent(n,d)}">${rows}</div>` +
      tool('swap',icon('mix',18)+' Switch fraction','Switch fraction','inline-link');
    const found = [...s.parts].filter(k => k !== d && matches(k)).sort((a,b) => a-b);
    const success = s.pick !== null && matches(s.pick) && s.pick !== d;
    const tip = s.pick === null ? 'Each row is one whole. Look for an edge right on the gold line.' :
      !matches(s.pick) ? 'The line cuts through a piece here. Try a different row.' :
      s.pick === d ? 'That is the starting row. Find another row that matches it.' :
      'Same amount, different pieces! ' + target + ' and ' + equivalent(s.pick) + ' cover the same length.';
    return ['Find fractions equal to ' + target + '. Tap a row where a piece ends at the gold line.',
      model, [target, ...found.map(equivalent)].join(' = '), tip, success];
  }

  function tenths(_, s) {
    const n = s.alternate ? 4 : 3;
    const goal = 2 * n;
    const lower = bar(s.count,10,1,i => ({
      action:'fill-' + (i+1), name:'Fill through ' + (i+1) + '/10', pressed:i < s.count
    }));
    return ['Match ' + n + '/5. Tap where the paint should stop on the bottom strip.',
      bar(n,5) + lower + stepper(s.count,0,10,plural(s.count,'tenth')) + swapExample(),
      n + '/5 ' + (s.count === goal ? '=' : s.count < goal ? '>' : '<') + ' ' + s.count + '/10',
      s.count === goal ? 'The ends match! Splitting each fifth in two doubled both numbers.' :
        'Two tenths fit inside each fifth. ' + (s.count < goal ? 'Go a little farther.' : 'Move back to the left.'),
      s.count === goal];
  }

  function simplify(_, s) {
    const [n,d,group] = s.alternate ? [6,9,3] : [8,12,4];
    const fits = s.pick && n % s.pick === 0 && d % s.pick === 0;
    const done = s.pick === group;
    const rows = [[n,d]];
    if (fits) rows.push([n/s.pick,d/s.pick]);
    const buttons = [2,3,4].map(k =>
      tool('pick-' + k,k,'Groups of ' + k,'soft' + (s.pick === k ? ' chosen' : ''))).join('');
    return ['Group the pieces of ' + fraction(rows[0]) + '. What is the biggest group size that fits both numbers?',
      diagram(example('bar',rows)) + '<div class="fr-signs">' + buttons + '</div>' + swapExample(),
      rows.map(fraction).join(' = '),
      done ? 'Divide both numbers by ' + group + '. Two of the three groups are shaded.' :
        fits ? 'That works! Can you make even bigger groups?' :
        s.pick ? 'Some pieces are left over. Try a size that divides both ' + n + ' and ' + d + '.' :
        'Count the painted pieces, then all the pieces. Both counts need to divide evenly.', done];
  }

  function mixed(level, s) {
    const [r,d] = level === 26 ? (s.alternate ? [3,8] : [2,5]) : (s.alternate ? [1,6] : [3,4]);
    const improper = (d+r) + '/' + d;
    const amount = '1 ' + r + '/' + d;
    const unit = units[d];
    if (level === 26) {
      const done = s.count === r;
      const second = bar(d,d,2,i => i < d ? null : {
        action:'fill-' + (i-d+1), name:'Add ' + plural(i-d+1,unit) + ' to one whole',
        style:i < d+s.count ? 'fr-added' : '', pressed:i < d+s.count
      });
      return ['Make ' + improper + ' in the bottom row. One whole is ready. Tap where the extra pieces end.',
        bar(d+r,d,2) + second + stepper(s.count,0,d,plural(s.count,unit)) + swapExample(),
        done ? improper + ' = ' + amount : '1 whole + ' + s.count + '/' + d,
        done ? 'A mixed number puts the whole first, then the fraction left over.' :
          d + '/' + d + ' fills the first strip. Match just the extra ' + unit + 's on the right.', done];
    }
    const count = s.parts.size;
    const done = count === d+r;
    const model = bar(d+r,d,2,i => i >= d+r ? null : {
      action:'part-' + i, name:'Count piece ' + (i+1), pressed:s.parts.has(i),
      style:s.parts.has(i) ? 'fr-added' : 'fr-filled'
    });
    return ['Write ' + amount + ' as one fraction. Tap each blue piece to count it.',
      model + swapExample(), done ? amount + ' = ' + improper : 'Counted ' + count + '/' + d,
      'One whole has ' + plural(d,unit) + '. ' + (done ? 'Add ' + r + ' more for a total of ' + (d+r) + '.' :
        'Count the extra pieces in the second strip, too.'), done];
  }

  function combine(level, s) {
    const [left,right,take] = ({
      23: s.alternate ? [[1,6],[4,6]] : [[2,8],[3,8]],
      24: s.alternate ? [[1,3],[4,6]] : [[1,4],[6,8]],
      25: s.alternate ? [[3,4],[2,4]] : [[4,5],[3,5]],
      28: s.alternate ? [[2,3],[1,6]] : [[1,2],[1,4]],
      29: s.alternate ? [[3,4],[1,8],true] : [[5,6],[1,3],true],
      30: s.alternate ? [[3,4],[1,8],true] : [[1,4],[3,8]]
    })[level];
    const a = fraction(left), b = fraction(right);
    const d = Math.max(left[1],right[1]);
    const first = left[0] * d / left[1], goal = right[0] * d / right[1];
    const unit = units[d] + 's';
    const op = take ? ' − ' : ' + ';
    const instruction = (left[1] !== d ? 'On the bottom strip, tap ' : 'Tap ') +
      (take ? 'blue pieces to take them away.' : 'empty pieces to add them.');
    const task = level === 24 ? 'Start with ' + a + '. How many ' + unit + ' will fill the bottom strip?' :
      level !== 30 ? 'Build ' + a + op + b + '. ' + instruction : take ?
        'You have 3/4 L of juice. You pour out 1/8 L. How much is left?' :
        'You mix 1/4 L of juice with 3/8 L of water. How much is there in all?';
    if (level === 30 && s.operation !== (take ? 'take' : 'add')) {
      const buttons = tool('operation-add','Add','Add','soft') + tool('operation-take','Take away','Take away','soft');
      return [task, diagram(example('bar',[left,right])) + '<div class="fr-options">' + buttons + '</div>' + swapExample(),
        'Which operation?', !s.operation ? 'Will the amount grow or shrink?' :
          take ? 'Pouring some out leaves less in the jug.' : 'Mixing both drinks gives you more.', false];
    }
    const wholes = level === 25 ? 2 : 1;
    const count = s.parts.size;
    const total = take ? first-count : first+count;
    const done = count === goal;
    const model = bar(first,d,wholes,i => {
      if (take ? i >= first : i < first) return null;
      const marked = s.parts.has(i);
      return {action:'part-' + i, name:(marked ? 'Undo' : take ? 'Remove' : 'Add') + ' piece ' + (i+1),
        pressed:marked, style:marked ? (take ? 'fr-cut' : 'fr-added') : (take ? 'fr-filled' : '')};
    });
    const changed = left[1] !== d ? a + ' = ' + first + '/' + d + '. ' :
      right[1] !== d ? b + ' = ' + goal + '/' + d + '. ' : '';
    const help = count > goal ? 'A few too many. Tap a marked piece again to undo it.' :
      done ? level === 25 ? 'You have enough for one whole, plus ' + (total-d) + '/' + d + ' more.' :
        level === 24 ? 'The blue and gold pieces together make one whole.' :
        'The size of each piece stays the same. Only the count changes.' :
      level === 24 ? 'Tap every empty piece.' : level === 30 ? instruction : take ? 'Cross out ' + goal + ' of the blue pieces.' :
        'Add ' + plural(goal, units[d]) + ' in gold. Blue shows what you started with.';
    return [task, (left[1] !== d ? bar(...left) : '') + model + swapExample(),
      first + '/' + d + op + count + '/' + d + ' = ' + total + '/' + d + (level === 30 ? ' L' : ''),
      changed + help, done];
  }

  function teach(level) {
    const lesson = [null,build,shade,shade,terms,build,shade,build,compare,order,
      build,order,compare,order,compare,build,shade,wall,wall,tenths,
      simplify,compare,order,combine,combine,combine,mixed,mixed,combine,combine,combine][level];
    let state = start(level);
    page(esc(profile.fractions.levels[level-1].title), `
      <div class="fr-lab"></div>
      <div class="actions">${btn('fractionBack', icon('arrowLeft',18) + ' Back','soft')}
        ${btn('start', icon('play',17) + ' Start round','primary')}</div>`, 'fr-page', 'fractionBack');
    const panel = $('.fr-lab');
    function draw(focus) {
      const [task, body, equation, help, solved] = lesson(level, state);
      panel.innerHTML = `<p class="fr-task">${format(task)}</p>
        <div class="fr-work">${body}</div>
        <div class="fr-note${solved ? ' solved' : ''}" aria-live="polite">
          <div>${solved ? icon('check') : ''}${format(equation)}</div><p>${format(help)}</p>
        </div><div class="fr-options">
          ${tool('reset',icon('refresh',17) + ' Reset','Reset','inline-link')}
          ${tool('listen',icon('sound',18) + ' Listen','Listen','inline-link')}
        </div>`;
      if (focus) panel.querySelector(`[data-fr="${focus}"]`)?.focus({preventScroll:true});
    }
    function change(action) {
      const [what, item] = action.split('-');
      const i = Number(item);
      if (what === 'listen') {
        const [task,,,help] = lesson(level,state);
        return say(spoken(task + ' ' + help));
      }
      if (what === 'reset') state = start(level);
      if (what === 'swap') state = {...start(level), alternate: !state.alternate};
      if (what === 'up') state.count++;
      if (what === 'down') state.count--;
      if (what === 'fill') state.count = i;
      if (what === 'refine') state.refined = !state.refined;
      if (what === 'operation') state.operation = item;
      if (what === 'sign') state.sign = item;
      if (what === 'part') state.parts.has(i) ? state.parts.delete(i) : state.parts.add(i);
      if (what === 'row') {state.pick = i; state.parts.add(i);}
      if (what === 'pick') {
        const rank = lesson(level,state)[5];
        state.pick = i;
        if (rank && rank[state.order.length] === i) state.order.push(i);
      }
      draw(action);
      bell([523], .025);
    }
    panel.onclick = event => {
      const control = event.target.closest('[data-fr]');
      if (control && !control.disabled) change(control.dataset.fr);
    };
    panel.onkeydown = event => {
      if (event.target.matches('path[data-fr]') && ['Enter',' '].includes(event.key)) {
        event.preventDefault();
        change(event.target.dataset.fr);
      }
    };
    draw();
  }

  return {teach, practice, init, format, spoken};
})();
