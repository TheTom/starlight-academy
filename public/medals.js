'use strict';
(() => {
  const ink = '#132d55', cream = '#fff9df', gold = '#ffcf42';
  const metal = [
    ['#ffaf69', '#a55330', '#ffdfaf', '#ca433c', '#fd7e4c'],
    ['#d8edfa', '#7797b8', '#ffffff', '#2450ab', '#55b6ff'],
    ['#ffce42', '#d97713', '#fff8af', '#ad2055', '#ff5374']
  ];
  const enamel = [
    '#177dad', '#078877', '#6740ac', '#3e63c7', '#b93f64',
    '#414cb3', '#137889', '#a03e6b', '#2262a3', '#6533ab',
    '#294fb6', '#6b2797', '#10695d', '#253879', '#9d1954',
    '#086858', '#60378c', '#193d78'
  ];
  // Flat facets keep each medal self-contained when a design appears twice.
  const path = (d, fill, w=0, stroke=ink) =>
    `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${w}"/>`;
  const line = (d, color, w) => path(d, 'none', w, color);
  const dot = (x,y,r,fill,w=0) =>
    `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${ink}" stroke-width="${w}"/>`;
  const star = (x,y,s) => `<g transform="translate(${x} ${y}) scale(${s})">` +
    path('M0-10 3-3 10-3 5 2 6 9 0 6-6 9-5 2-10-3-3-3Z',gold,2.5) +
    path('M0-8 0 0-7-2-2-2Z',cream) + '</g>';
  const spark = (x,y,s) => `<g transform="translate(${x} ${y}) scale(${s/10})">` +
    path('M0-10 3-3 10 0 3 3 0 10-3 3-10 0-3-3Z', '#fff') + '</g>';
  const repeat = (n, draw) => Array.from({length:n}, (_,i)=>draw(i)).join('');
  const designs = [
    () => repeat(6,i => `<g transform="rotate(${60*i})">` +
      line('M0 0V-21M-6-17 0-11 6-17','#defcff',4.2)+'</g>') +
      path('M0-8 7-4 7 4 0 8-7 4-7-4Z','#37dbff',2.4)+dot(0,0,3,cream),
    () => dot(-2,2,19,'#ff5365',2.5)+dot(-2,2,14,cream)+dot(-2,2,9,'#f74c5e')+
      dot(-2,2,4,cream)+line('M-2 2 14-14',ink,5)+line('M-2 2 14-14',cream,2.2)+
      path('M9-9V-16L17-23V-16H24L16-9Z',gold,2.3),
    () => path('M-19-14H19Q23-14 23-10V11Q23 15 19 15H-19Q-23 15-23 11V-10Q-23-14-19-14Z','#b2efff',2.8)+
      path('M-21-9Q-21-12-18-12H18Q21-12 21-9V8Q21 11 18 11H-18Q-21 11-21 8Z',cream)+
      repeat(2,j=>repeat(5,i=>line(`M${i*8-17} ${j*7-7}h2`,i===3&&!j?'#ed5843':ink,4)))+
      line('M-10 7H10',ink,3.8),
    () => path('M-23 9Q-21-13-12-14Q-8-15-5-12H5Q9-15 13-14Q21-13 23 9C24 20 17 21 10 10H-10C-17 21-24 20-23 9Z',cream,2.7)+
      line('M-16-2H-6M-11-7V3',ink,4.4)+dot(9,1,3.5,'#ff5952',1.6)+dot(15,-5,3.5,gold,1.6)+line('M-3 5H3','#5786ab',2),
    () => path('M-13 15Q-13 8-6 2L-1-5-12 0-18-4-8-16-8-23-1-19Q16-19 15 14Z',cream,2.7)+
      path('M1-16Q13-15 13 12H5Q11-6 1-16Z','#89c2dd')+dot(-6,-11,2.4,ink)+
      path('M-15 13H16L19 19H-18Z',gold,2.5),
    () => path('M-18-15H18V14Q18 18 14 18H-14Q-18 18-18 14Z',cream,2.5)+
      path('M-18-15H18V-5H-18Z','#ff5263',2.5)+line('M-10-19V-11M10-19V-11',ink,4)+
      line('M-9 5-3 11 10-1','#028864',5),
    () => path('M-7 10C-41-10-17-25-7-12C3-25 26-10-7 10Z','#ffbe4e',2.7)+
      path('M7 18C-26-3-3-17 7-5C17-17 40-3 7 18Z','#ff5268',2.7)+
      line('M-4 0Q-4-4 0-4',cream,3),
    () => path('M-21-12Q-10-14 0-9Q10-14 21-12V15Q11 13 0 18Q-11 13-21 15Z',gold,2.5)+
      path('M-18-16Q-7-17 0-11Q7-17 18-16V9Q7 9 0 14Q-7 9-18 9Z',cream,2.2)+
      line('M0-10V13',ink,2)+line('M-13-8-5-6M-13-1-5 1M5-6 13-8M5 1 13-1','#4284a5',2.8),
    () => dot(12,-10,7,gold)+path('M-24 13-6-20 3-3 10-10 24 13Z','#32d9d0',2.5)+
      path('M-14-2-6-17 1-3-5-6-8-1-10-5Z',cream)+path('M-5 12 10-8 22 12Z','#078c9d',2)+
      path('M4 2 10-6 16 3 11 1 9 5 8 1Z',cream),
    () => line('M-15 16 9-8',ink,9)+line('M-15 16 9-8','#84ebff',4)+star(9,-8,1.24)+
      spark(-12,-10,7)+spark(12,12,6),
    () => path('M0-21H16L5-5H17L-9 21-4 5H-16Z',gold,2.7)+path('M1-19H10L-1 0H-11Z',cream)+spark(-15,-12,5),
    () => path('M-22-5-12-16H12L22-5 0 19Z','#54faff',2.8)+
      path('M-21-5H-8L0 17ZM21-5H8L0 17Z','#1a8edd')+
      path('M-8-5 0-15 8-5Z',cream)+line('M-21-5H21M-12-15-8-5 0 17 8-5 12-15','#2373b3',2)+spark(-10,-11,6),
    () => path('M0-21Q9-15 18-15Q19 10 0 21Q-19 10-18-15Q-9-15 0-21Z',gold,2.5)+
      path('M0-15Q6-11 13-10Q13 6 0 15Q-13 6-13-10Q-6-11 0-15Z','#3673bd',1.7)+
      line('M-7-1-2 5 8-6',cream,4.7),
    () => line('M-18 5-8-12 4 0 17-11M4 0 9 15-8 13-18 5','#a4dcff',2.8)+
      dot(-18,5,3,cream)+dot(-8,-12,4,cream)+dot(9,15,3,cream)+dot(-8,13,2.5,cream)+star(4,0,.88)+star(17,-11,.62),
    () => path('M-15 13-21-10-9-2 0-17 9-2 21-10 15 13Z',gold,2.7)+
      path('M-18-6-10 0-6 7H-14ZM0-14V5L-6-3Z',cream)+
      path('M-16 8H16V15H-16Z','#ffac33',2.6)+
      dot(-20,-10,3.4,cream,1.8)+dot(0,-17,3.5,cream,1.8)+dot(20,-10,3.4,cream,1.8)+
      path('M0-5 5 1 0 7-5 1Z','#ff4276',2),
    // Daily quests each have their own rank.
    () => path('M-4-21H4V21H-4Z','#e89b60',2.6)+
      path('M-16-16H14L22-10 14-4H-16Z',gold,2.6)+line('M-12-13H11',cream,2)+
      path('M16-1H-14L-22 5-14 11H16Z','#6ae8da',2.6)+line('M-11 2H12',cream,2)+
      dot(0,-9,1.9,ink)+dot(0,6,1.9,ink)+path('M-13 21Q0 12 13 21Z',cream,2),
    () => path('M-20-2Q-20-15-11-15H11Q20-15 20-2V15H-20Z',gold,2.7)+
      path('M-12-2V-12H12V-2ZM-12 0H12V12H-12Z','#ee5b48',2)+
      line('M-8-9H8','#ffb380',2.4)+line('M-20-1H20',ink,3)+
      path('M-6-5H6V6L0 9-6 6Z',gold,2.1)+dot(0,0,2,ink)+line('M0 0V4',ink,2.4)+spark(11,-17,6),
    () => line('M-6-16A6 6 0 0 1 6-16',cream,3)+
      line('M-22 2H-17M17 2H22M-20-9-16-6M20-9 16-6M-20 12-16 9M20 12 16 9',gold,3)+
      path('M-10-10H10L13 14H-13Z',gold,2.8)+
      path('M-7-8H7L9 11H-9Z',cream)+path('M-6 12Q-10 6 1-4Q0 2 5 3Q9 8 6 12Z','#ff9a18')+
      spark(0,6,5)+path('M-14-9-7-16H7L14-9ZM-11 13H11L14 19H-14Z','#ff525e',2.5)
  ];

  window.winterMedal = (id, size=80) => {
    const tier = id>=15 ? id-15 : Math.floor(id/5);
    const [edge, shade, shine, ribbon, trim] = metal[tier];
    const tails = repeat(2,i => `<g transform="scale(${i?-1:1} 1)">` +
      path('M-25 18-39 52-23 47-15 58 1 24Z',ribbon,3.2)+
      line('M-24 24-34 48M-6 28-16 52',trim,3)+'</g>');
    const frame = dot(0,1,37,shade,3.3)+dot(0,-1,35,edge)+
      path('M-35-1A35 35 0 0 1 35-1Q-1 22-35-1Z',shine)+
      path('M-24-26-12-34 24 25 12 32ZM-35-3-31-17 0 34-10 32Z',edge)+
      line('M-26-20Q-17-33-3-33','#fff',2.6)+
      dot(0,-1,29,shade)+dot(0,0,27.5,enamel[id],2.4)+
      path('M-25-6A26 26 0 0 1 22-14Q0 6-25-6Z','#ffffff22');
    const rank = tier===2 ? star(-15,30,.69)+star(15,30,.69)+star(0,34,.97) : '';
    return `<svg class="winter-medal" aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 100 100" stroke-linejoin="round" stroke-linecap="round">
      <g transform="translate(50 40)">${tails}${frame}${designs[id]()}${rank}${spark(23,-24,7)}${spark(-30,11,4)}</g>
    </svg>`;
  };
})();
