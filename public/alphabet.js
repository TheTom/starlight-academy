'use strict';
(() => {
  // One path per pencil stroke. The top, middle and writing lines are at
  // 16, 58 and 100. Descenders have room below the writing line.
  const bowl = 'M85 79C85 51 43 51 43 79S85 107 85 79';
  const loops = 'M43 79C43 51 85 51 85 79S43 107 43 79';
  const strokes = {
    A: ['M64 16L27 100', 'M64 16L101 100', 'M41 68H87'],
    a: [bowl, 'M85 58V100'],
    B: ['M34 16V100', 'M34 16H66C102 16 102 56 66 56H34', 'M34 56H69C109 56 109 100 69 100H34'],
    b: ['M43 16V100', loops],
    C: ['M96 29C75 3 26 16 26 58S75 113 96 87'],
    c: ['M82 64C69 51 43 58 43 79S69 107 82 94'],
    D: ['M32 16V100', 'M32 16H55C113 16 113 100 55 100H32'],
    d: [bowl, 'M85 16V100'],
    E: ['M36 16V100', 'M36 16H94', 'M36 57H84', 'M36 100H94'],
    e: ['M43 78H85C85 51 43 51 43 79C43 101 68 106 82 94'],
    F: ['M36 16V100', 'M36 16H94', 'M36 57H84'],
    f: ['M83 20C74 11 55 15 55 33V100', 'M38 58H78'],
    G: ['M97 29C76 3 26 16 26 58C26 100 73 113 99 86V60H71'],
    g: [bowl, 'M85 58V111C85 134 60 138 46 126'],
    H: ['M32 16V100', 'M96 16V100', 'M32 58H96'],
    h: ['M44 16V100', 'M44 77C44 53 84 48 84 76V100'],
    I: ['M64 16V100', 'M37 16H91', 'M37 100H91'],
    i: ['M64 58V100', 'M64 32V33'],
    J: ['M86 16V73C86 109 33 109 33 77', 'M58 16H108'],
    j: ['M74 58V112C74 129 61 137 48 129', 'M74 32V33'],
    K: ['M33 16V100', 'M95 16L33 64', 'M57 46L99 100'],
    k: ['M45 16V100', 'M82 58L45 85', 'M61 73L85 100'],
    L: ['M38 16V100H94'],
    l: ['M64 16V100'],
    M: ['M23 16V100', 'M23 16L64 78L105 16V100'],
    m: ['M30 58V100', 'M30 76C30 53 64 51 64 75V100', 'M64 76C64 53 98 51 98 75V100'],
    N: ['M31 16V100', 'M31 16L97 100', 'M97 16V100'],
    n: ['M44 58V100', 'M44 77C44 53 84 48 84 76V100'],
    O: ['M64 16C13 16 13 100 64 100S115 16 64 16'],
    o: [bowl],
    P: ['M36 16V100', 'M36 16H68C107 16 107 61 68 61H36'],
    p: ['M43 58V132', loops],
    Q: ['M64 16C13 16 13 100 64 100S115 16 64 16', 'M75 76L105 107'],
    q: [bowl, 'M85 58V132L98 120'],
    R: ['M36 16V100', 'M36 16H68C107 16 107 60 68 60H36', 'M62 60L99 100'],
    r: ['M50 58V100', 'M50 78Q55 55 80 59'],
    S: ['M93 28C78 8 35 13 35 37C35 63 94 50 94 78C94 103 49 108 30 88'],
    s: ['M79 63C69 55 48 56 48 68C48 81 81 75 81 89C81 102 57 104 46 94'],
    T: ['M64 16V100', 'M28 16H100'],
    t: ['M60 31V87Q60 104 79 98', 'M42 58H80'],
    U: ['M31 16V68C31 111 97 111 97 68V16'],
    u: ['M44 58V82C44 109 84 104 84 81', 'M84 58V100'],
    V: ['M27 16L64 100L101 16'],
    v: ['M43 58L64 100L85 58'],
    W: ['M14 16L39 100L64 33L89 100L114 16'],
    w: ['M30 58L47 100L64 66L81 100L98 58'],
    X: ['M31 16L97 100', 'M97 16L31 100'],
    x: ['M45 58L83 100', 'M83 58L45 100'],
    Y: ['M28 16L64 60', 'M100 16L64 60V100'],
    y: ['M42 58L64 100', 'M86 58L48 132'],
    Z: ['M32 16H96L32 100H96'],
    z: ['M46 58H82L46 100H82'],
    0: ['M64 16C26 16 26 100 64 100S102 16 64 16'],
    1: ['M47 33L67 16V100'],
    2: ['M35 39C37 7 91 8 91 38C91 59 54 78 34 100H96'],
    3: ['M37 29C53 7 91 14 91 36Q91 55 62 56C107 56 102 100 64 100Q45 100 34 85'],
    4: ['M63 16L29 74H99', 'M82 30V100'],
    5: ['M41 16L37 54C64 39 95 49 95 73C95 101 54 110 34 88', 'M41 16H90'],
    6: ['M83 16C54 30 34 56 35 76C36 109 93 108 93 75S39 43 35 73'],
    7: ['M34 16H96L49 100'],
    8: ['M64 56C29 44 31 16 64 16C97 16 99 44 64 56C22 70 27 100 64 100C101 100 106 70 64 56'],
    9: ['M91 41C91 8 37 8 37 41S91 74 91 41', 'M91 41Q93 75 55 100']
  };
  const letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
  const digits = '0123456789';
  const words = 'apple bear cat duck egg fish goat hat igloo jam kite leaf moon nest owl pig quilt rabbit sun tree up van web fox yarn zebra'.split(' ');
  const numbers = 'zero one two three four five six seven eight nine'.split(' ');
  const hints = {
    A: 'Big A has a bar across the middle. Little a has a round belly.',
    B: 'Little b has a tall line on the left. Its belly is on the right.',
    C: 'Both open to the right. Leave a gap for the cat to peek out.',
    D: 'Little d has a round belly on the left and a tall line on the right.',
    E: 'Big E has three bars. Little e starts across the middle.',
    F: 'Big F has two bars. Little f bends at the top.',
    G: 'Little g goes below the line and curls to the left.',
    H: 'Big H has a bridge. Little h has one hump.',
    I: 'Big I has a bar on top and one below. Little i gets a dot.',
    J: 'Both curl to the left. Give little j a dot.',
    K: 'Look for two slanted lines that meet. Little k has shorter arms.',
    L: 'Big L has a foot. Little l is one tall line.',
    M: 'Little m has two humps. Count them as you trace.',
    N: 'Little n has just one hump. Little m has two.',
    O: 'Go all the way around. Close the circle.',
    P: 'Little p has a long line on the left. Its belly is on the right.',
    Q: 'Big Q has a tiny tail. Little q has a long tail on the right.',
    R: 'Big R has a slanted leg. Little r has a short arm.',
    S: 'Curve one way, then back the other way like a snake.',
    T: 'Big T has a bar on top. Cross little t a bit lower.',
    U: 'Curve around at the bottom. Little u has a short line on the right.',
    V: 'Down to a point, then back up. Both have one point.',
    W: 'Go down and up twice. Find the two points at the bottom.',
    X: 'Two slanted lines cross. Look for x at the end of fox.',
    Y: 'Big Y has two arms. Little y has a tail below the line.',
    Z: 'Go across, slide down to the left, then go across again.',
    0: 'Make one long loop. Zero means there are no stars.',
    1: 'Slant up a little, then go straight down.',
    2: 'Curve around the top. Slide down to the left, then go across.',
    3: 'Two bumps face the right. Leave the left side open.',
    4: 'Slide down, go across, then add a tall line.',
    5: 'Go down and curl around. Put a hat on top.',
    6: 'Start high and make a loop at the bottom.',
    7: 'Go across the top, then slide down to the left.',
    8: 'Start in the middle. Make a loop above and a loop below.',
    9: 'Make a loop at the top. Bring the tail down.'
  };
  const curves = ch => strokes[ch].map(d => `<path d="${d}"/>`).join('');
  const pen = 'fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"';

  // The same shapes appear in the recognition games. Their enclosing controls
  // supply the accessible name. No guides, animation, or IDs travel with them.
  window.letterShape = ch => {
    if (!Object.hasOwn(strokes, ch)) return '';
    return `<svg class="letter-shape" xmlns="http://www.w3.org/2000/svg" viewBox="0 6 128 134"
      width="1em" height="1em" aria-hidden="true" focusable="false" ${pen} stroke-width="10">${curves(ch)}</svg>`;
  };

  function pad(ch, label, style) {
    return `<div class="ab-card ${style}"><h2>${label}</h2>
      <svg class="ab-pad" data-shape="${ch}" viewBox="0 0 138 148" role="img" aria-label="Trace ${label.toLowerCase()} ${ch}">
        <path class="ab-rule" d="M0 16H138M0 100H138"/>
        <path class="ab-rule" stroke-dasharray="4 3" d="M0 58H138"/>
        <g transform="translate(5)" ${pen} stroke-width="9">
          <g class="ab-guide">${curves(ch)}</g><g class="ab-strokes">${curves(ch)}</g>
          <g class="ab-marks"></g>
        </g>
        <g class="ab-ink" ${pen} stroke-width="5"></g>
      </svg></div>`;
  }

  function count(ch) {
    const stars = Array.from({length: 10}, (_, i) => i < Number(ch)
      ? '<i>' + icon('star', 26) + '</i>' : '<i></i>').join('');
    return `<div class="ab-card ab-count"><h2>Count</h2>
      <div role="img" aria-label="${ch} ${ch === '1' ? 'star' : 'stars'}">
        <div class="ab-stars">${stars}</div><b>${numbers[ch]}</b>
      </div></div>`;
  }

  function picker(chars, current) {
    return `<div class="ab-pick" role="group" aria-label="${chars === digits ? 'Numbers' : 'Letters'}">${Array.from(chars, ch =>
      btn('alphabet:' + ch, letterShape(ch) + (chars === letters ? letterShape(ch.toLowerCase()) : ''), '',
        `aria-label="${chars === digits ? 'Number' : 'Letter'} ${ch}" aria-pressed="${ch === current}"`)).join('')}</div>`;
  }

  // Use the path itself for direction, so curved and diagonal arrows follow
  // the same handwriting as the replay. A dot on i or j needs no arrow.
  function markers(svg, lines) {
    const point = lines[0].path.getPointAtLength(0);
    // Keep arrowheads away from sharp bends, crossings and the start dot.
    const offsets = {
      a: [null, 37], g: [null, 42], q: [null, 42], k: [null, 14, 21],
      I: [null, 17], J: [null, 17], T: [null, 20], t: [16, 29],
      x: [16, 16], 1: [17]
    };
    const arrows = lines.map(({path, length}, i) => {
      if (length < 10) return '';
      const offset = offsets[svg.dataset.shape]?.[i] || Math.min(25, length * .37);
      const a = path.getPointAtLength(offset - 2);
      const b = path.getPointAtLength(offset + 2);
      const angle = Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI;
      return `<path transform="translate(${b.x} ${b.y}) rotate(${angle})" d="M-5 -3L0 0L-5 3"/>`;
    }).join('');
    svg.querySelector('.ab-marks').innerHTML = `<g stroke="white" stroke-width="1.9">${arrows}</g>
      <circle cx="${point.x}" cy="${point.y}" r="5" fill="#ffbf34" stroke="#6c420b" stroke-width="1.1"/>`;
  }

  function study(panel) {
    const pads = Array.from(panel.querySelectorAll('.ab-pad'));
    const lines = pads.flatMap(svg => {
      const group = Array.from(svg.querySelectorAll('.ab-strokes path'), path => {
        const length = path.getTotalLength();
        return {path, length, duration: Math.max(340, length * 7)};
      });
      markers(svg, group);
      return group;
    });
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
    const pause = panel.querySelector('.ab-pause');
    const clear = panel.querySelector('.ab-clear');
    let frame, index, elapsed, last;

    function finish() {
      cancelAnimationFrame(frame);
      panel.classList.remove('ab-playing');
      pause.hidden = true;
      for (const {path} of lines) {
        path.style.visibility = '';
        path.style.strokeDasharray = '';
      }
    }
    function tick(now) {
      if (!panel.isConnected) return;
      const {path, length, duration} = lines[index];
      elapsed += last ? now - last : 0;
      last = now;
      path.style.visibility = 'visible';
      const progress = reduced.matches ? 1 : Math.min(1, elapsed / duration);
      path.style.strokeDasharray = `${length * progress} ${length + 1}`;
      if (elapsed >= duration + 230) {
        if (++index === lines.length) return finish();
        elapsed = 0;
      }
      frame = requestAnimationFrame(tick);
    }
    function play() {
      last = 0;
      pause.hidden = false;
      pause.textContent = 'Pause';
      frame = requestAnimationFrame(tick);
    }
    function replay() {
      finish();
      panel.classList.add('ab-playing');
      lines.forEach(({path}) => { path.style.visibility = 'hidden'; });
      index = elapsed = 0;
      play();
    }
    pause.onclick = () => {
      if (pause.textContent === 'Play') return play();
      cancelAnimationFrame(frame);
      pause.textContent = 'Play';
    };
    panel.querySelector('.ab-replay').onclick = replay;
    clear.onclick = () => {
      finish();
      pads.forEach(svg => {
        svg.querySelector('.ab-ink').replaceChildren();
        svg.classList.remove('ab-drawn');
      });
      clear.disabled = true;
    };
    pads.forEach(svg => trace(svg, () => {
      finish();
      clear.disabled = false;
    }));
    if (!reduced.matches) replay();
  }

  // Keep freehand marks in the same SVG coordinates as the guide. Rotation
  // or resizing then scales them together. No drawing leaves this page.
  function trace(svg, begin) {
    let pointer, line;
    function add(event) {
      const p = new DOMPoint(event.clientX, event.clientY).matrixTransform(svg.getScreenCTM().inverse());
      const xy = p.x.toFixed(1) + ' ' + p.y.toFixed(1);
      const path = line.getAttribute('d');
      line.setAttribute('d', path ? path + 'L' + xy : 'M' + xy + 'v.01');
    }
    svg.onpointerdown = event => {
      if (!event.isPrimary || event.button !== 0 || pointer != null) return;
      begin();
      pointer = event.pointerId;
      svg.setPointerCapture(pointer);
      svg.classList.add('ab-drawn');
      line = document.createElementNS(svg.namespaceURI, 'path');
      svg.querySelector('.ab-ink').append(line);
      add(event);
    };
    svg.onpointermove = event => {
      if (event.pointerId === pointer) add(event);
    };
    svg.onpointerup = svg.onpointercancel = svg.onlostpointercapture = event => {
      if (event.pointerId === pointer) pointer = line = null;
    };
  }

  actions.alphabet = (character = 'A') => {
    const ch = /^[a-z0-9]$/i.test(character) ? String(character).toUpperCase() : 'A';
    const number = digits.includes(ch);
    const deck = number ? digits : letters;
    const at = deck.indexOf(ch);
    const title = number ? 'Number ' + ch : ch === 'X' ? 'X in fox' : ch + ' is for ' + words[at];
    const front = pad(ch, number ? 'Number' : 'Uppercase', 'ab-upper');
    const back = number ? count(ch) : pad(ch.toLowerCase(), 'Lowercase', 'ab-lower');
    const move = direction => {
      const next = deck[(at + direction + deck.length) % deck.length];
      const name = (direction < 0 ? 'Previous' : 'Next') + (number ? ' number' : ' letter');
      return btn('alphabet:' + next, icon(direction < 0 ? 'arrowLeft' : 'arrowRight'), 'soft ab-arrow',
        `aria-label="${name}, ${next}"`);
    };
    page(`<button class="ab-listen" type="button" aria-label="Listen to ${title}">${icon('sound')}${title}</button>`, `
      <div class="ab-nav">${move(-1)}${move(1)}</div>
      <p class="ab-hint">${hints[ch]}</p>
      <div class="ab-pair">${front}${back}</div>
      <p class="ab-tip">Start at the gold dot. Trace with your finger or mouse.</p>
      <div class="ab-tools">
        <button class="ab-replay soft" type="button">${icon('refresh', 18)}Replay</button>
        <button class="ab-pause inline-link" type="button" hidden>Pause</button>
        <button class="ab-clear soft" type="button" disabled>${icon('trash', 18)}Clear</button>
      </div>
      ${picker(letters, ch)}${picker(digits, ch)}
    `, 'ab-page', 'letters');
    const panel = $('.ab-page');
    panel.querySelector('.ab-listen').onclick = () => say(
      (number ? title : 'The letter ' + ch + '. ' + title) + '. ' + hints[ch]);
    study(panel);
  };
})();
