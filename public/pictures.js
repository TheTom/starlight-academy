'use strict';

// Each picture is a self-contained counter, so any icon can repeat in a group.
window.pictureIcon = (() => {
  const dot = (x, y, r, color) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${color}" stroke="none"/>`;
  const eye = (x, y, r = 1.7) => dot(x,y,r,'#253452') + dot(x-.45,y-.55,r*.3,'white');
  const pair = shapes => shapes + `<g transform="translate(40 0) scale(-1 1)">${shapes}</g>`;
  const wheels = pair(`<circle cx="10" cy="29" r="5" fill="#38496a" stroke="#21304d"/>
    ${dot(10,29,2.35,'#c4e4fa')}${dot(10,29,.9,'#647e9e')}`);
  const pictures = {
    butterfly: `
      <path d="M19 15Q17 7 14 6M21 15Q23 7 26 6" stroke="#55326c"/>
      ${pair(`
        <path fill="#f883b5" stroke="#913479" d="M19 19C11 4 1 3 3 15Q3 21 9 23C0 34 15 39 19 26Z"/>
        <path fill="#ae77eb" stroke="#843482" d="M9 23Q14 22 19 25C15 40 0 33 9 23Z"/>
        <path fill="#ffdf9a" stroke="none" d="M15 20Q5 18 7 12Q11 10 15 20Z"/>
        ${dot(12,28,2.1,'#fff4d5')}${dot(14,6,1.6,'#55326c')}`)}
      <ellipse cx="20" cy="24" rx="2.8" ry="8.3" fill="#ffc24d" stroke="#653561"/>
      <circle cx="20" cy="15.5" r="4.4" fill="#ffdc83" stroke="#653561"/>
      ${eye(18.3,15.5,1.15)}${eye(21.7,15.5,1.15)}`,
    caterpillar: `
      <path d="M11 29v3m8-3v3m8-4v3m6-6v3M9 15 6 8m8 6 2-7" stroke="#335648" stroke-width="2.3"/>
      ${dot(6,8,2,'#f08a39')}${dot(16,7,2,'#f08a39')}
      <g stroke="#237258">
        <circle cx="33" cy="21" r="5" fill="#91d553"/>
        <circle cx="28" cy="24" r="6.2" fill="#4fcc8b"/>
        <circle cx="20" cy="24" r="7.1" fill="#91d553"/>
        <circle cx="11.5" cy="20" r="9.5" fill="#b5e86c"/>
      </g>
      ${eye(8,19)}${eye(15,19)}${dot(23,21,1.8,'#eaff9c')}${dot(30,21,1.6,'#b9ffac')}
      <path d="M9 23q2.5 3 5 0" stroke="#31594a"/>`,
    frog: `
      <g stroke="#217151">
        ${pair('<ellipse cx="9" cy="28" rx="6.8" ry="6.3" fill="#3eb775"/>')}
        <ellipse cx="20" cy="26.5" rx="11" ry="9" fill="#cbe982"/>
        <path fill="#74d65c" d="M7 14C5 4 16 2 19 10H21C24 2 35 4 33 14C42 25 -2 25 7 14Z"/>
        ${pair('<path fill="#74d65c" d="M10 25q3 1 4 5c-6 4-1 7 4 4l-1-8"/>')}
      </g>
      ${pair(dot(13,12,4.5,'#fcffee') + eye(13,12,2.6) + dot(9,18,1.9,'#ffa486'))}
      <path stroke="#21614c" d="M15 17q5 5 10 0"/>`,
    leaf: `
      <path fill="#14916b" stroke="#126455" d="M37 19v4c0 8-9 12-18 12S3 30 3 23v-4Z"/>
      <path fill="#64d279" stroke="#126455" d="M36 14 21 20l16 2c-1 7-10 10-18 10S3 28 3 20C3 7 28 2 36 14Z"/>
      <path stroke="#249961" stroke-width="1.45" d="m20 20-11 5m11-5-7-7m7 7 3-10m-3 10 6 8m-6-8-2 9"/>
      <path stroke="#b9f699" stroke-width="2.5" d="M8 17q2-4 7-5"/>`,
    egg: `
      <path fill="#ffdfad" stroke="#9b6538" d="M20 3C12 3 6.5 18 6.5 24a13.5 13 0 0 0 27 0C33.5 18 28 3 20 3Z"/>
      <path fill="#fff6d5" stroke="none" d="M19 4C12 5 8 19 8 24c0 11 19 13 20-3C28 13 24 4 19 4Z"/>
      <path d="M12 20q1-6 5-10" stroke="white" stroke-width="3.5"/>
      ${dot(23,15,1.7,'#e8b577')}${dot(20,25,2.2,'#e8b577')}${dot(26,22,1.3,'#e8b577')}`,
    chick: `
      <path d="M15 29v6h-4m14-6v6h4" stroke="#c75b29" stroke-width="2.5"/>
      ${pair('<path fill="#f5a828" stroke="#af6623" d="M10 19Q4 18 2 27q8 4 11-1Z"/>')}
      <path fill="#ffda4f" stroke="#ac6924" d="M17 8q-5-7 3-3q5-6 4 3C35 10 39 34 20 33S5 10 17 8Z"/>
      <ellipse cx="20" cy="27" rx="8" ry="4.7" fill="#fff49e" stroke="none"/>
      ${pair(eye(14,16,2) + dot(11,20,2.1,'#ff9872'))}
      <path fill="#ff8531" stroke="#af5620" d="m16 20 4-2 4 2-4 3Z"/>`,
    truck: `
      <path fill="#ffc64a" stroke="#985317" d="M2 8h21v19H2z"/>
      <path d="M6 12h13M6 16h13" stroke="#fff09b" stroke-width="2.4"/>
      <path fill="#ff6951" stroke="#963b37" d="M23 13h9l5 8v7H23Z"/>
      <path fill="#a8e9fd" stroke="#773948" d="M26 16h5l3 5h-8Z"/>
      <path fill="#546995" stroke="#293e61" d="M2 26h36v4H2Z"/>
      ${wheels}`,
    plane: `
      <path fill="#5f99f1" stroke="#244d90" d="M16 19 7 7l5-1 14 9Z"/>
      <path fill="#aadaff" stroke="#244d90" d="M8 21 3 14l4-1 7 5L28 11Q34 8 38 14q0 3-5 5L14 27q-8 3-11-2Z"/>
      <path fill="#5089df" stroke="#244d90" d="M17 23 14 35l5-2 9-15Z"/>
      <path d="m30 12 3 3 4-1" stroke="#244d90" stroke-width="2.5"/>
      ${dot(14,22,1.4,'#29508c')}${dot(19,20,1.4,'#29508c')}${dot(24,17.5,1.4,'#29508c')}`,
    car: `
      <path fill="#f65f5b" stroke="#913843" d="M3 20l5-2 5-8q2-3 5-3h6q3 0 5 4l3 6q6 1 6 7v5H2v-6Z"/>
      <path fill="#c5efff" stroke="#843349" d="m12 18 4-7h7q2 0 3 2l2 5ZM20 11v7"/>
      <path d="M4 23h4m24 0h4" stroke="#ffe081" stroke-width="3"/>
      ${wheels}`,
    crab: `
      ${pair(`<path d="m11 21-5-6m6 8-7 1-2 3m10 0-6 2-2 3m11-3-4 5" stroke="#aa4036" stroke-width="2.5"/>
        <path fill="#ff7859" stroke="#ab3638" d="M4 7q-6 11 5 11 8-3 2-11l-3 5Z"/>`)}
      <ellipse cx="20" cy="23" rx="12.5" ry="8.5" fill="#ff6954" stroke="#ab3638"/>
      ${pair('<circle cx="15" cy="15" r="4.6" fill="#fffceb" stroke="#ab3638"/>' + eye(15,15,2.4))}
      <path d="M16 23q4 5 8 0" stroke="#843345"/>`,
    bird: `
      <path d="M19 29v5h-3m9-5v5h3" stroke-width="2.3" stroke="#a75a26"/>
      <path fill="#faae3c" stroke="#ac6024" d="m31 12 7 4-7 3Z"/>
      <path fill="#52c9ed" stroke="#245682" d="M11 19C13 4 31 1 33 14Q35 30 21 31q-7 0-11-6L2 26l1-9Z"/>
      <path fill="#e7fbff" stroke="none" d="M15 26c4-5 9-7 17-7-1 10-10 15-17 7"/>
      <path fill="#3977cf" stroke="#245682" d="M23 18q-4 12-15 5l5-5q5-5 10 0Z"/>
      ${eye(27,13,2.2)}${dot(25,17.5,1.9,'#ffaf82')}`,
    snake: `
      <path d="m31 15 5 2 2-2m-2 2 1 2" stroke="#c64261"/>
      <path d="M4 27C10 39 40 32 31 27 25 24 9 28 12 21Q13 18 21 14" stroke="#225e4c" stroke-width="8.7"/>
      <path d="M4 27C10 39 40 32 31 27 25 24 9 28 12 21Q13 18 21 14" stroke="#61cd89" stroke-width="5.4"/>
      <path d="m13 30-1 4m11-4v4m-4-10v4m-8-9 4 3" stroke="#f5dc55" stroke-width="2.8"/>
      <path fill="#8fdf76" stroke="#225e4c" d="M18 10c3-8 16-6 15 3-1 8-19 8-15-3Z"/>
      ${eye(24,10,2.3)}${dot(30,12,1,'#245644')}`,
    apple: `
      <path d="M20 15q2-8-3-11" stroke="#7b492d" stroke-width="3.2"/>
      <path fill="#7dcd5b" stroke="#357343" d="M21 10q1-8 11-7-1 8-11 7Z"/>
      <path fill="#fb5551" stroke="#a23443" d="M20 13C4 4 0 21 9 32q4 6 11 3 8 3 12-4C40 17 33 6 20 13Z"/>
      <path d="M10 22q0-5 4-6" stroke="#ffd8b8" stroke-width="3.2"/>`,
    flower: `
      <path d="M20 18v19" stroke="#237454" stroke-width="3"/>
      ${pair('<path fill="#62c77d" stroke="#237454" d="M20 35Q9 36 6 27q11-1 14 8Z"/>')}
      <g fill="#ff8fc7" stroke="#a94282">
        ${Array.from({length:6},(_,i)=>`<ellipse cx="20" cy="8" rx="5.1" ry="6.5" transform="rotate(${i*60} 20 15)"/>`).join('')}
      </g>
      <circle cx="20" cy="15" r="6.8" fill="#ffce4a" stroke="#a65b24"/>
      ${pair(eye(17.6,14,1.15))}<path d="M18 17q2 2 4 0" stroke="#95472a" stroke-width="1.2"/>`,
    candy: `
      <g transform="rotate(-27 20 20)">
        ${pair('<path fill="#76e1dc" stroke="#267185" d="m11 20-8-7 1 6-2 4 1 4Z"/>')}
        <circle cx="20" cy="20" r="11" fill="#be86ec" stroke="#72378b"/>
        <path d="M13 15q7 0 7 5t7 5M13 25q0-5 7-5t7-5" stroke="#fff4fc" stroke-width="3.2"/>
      </g>`,
    cube: `
      <g stroke="#1e519c">
        <path fill="#9cdaff" d="M4 11 20 3l16 8-16 8Z"/>
        <path fill="#579ff7" d="M4 11l16 8v18L4 29Z"/>
        <path fill="#2b73cf" d="M36 11 20 19v18l16-8Z"/>
      </g>
      <path d="M7 16v10m1-10 8 4m-5-9 9-4" stroke="#ceedff" stroke-width="2.1"/>`
  };
  return name => `<svg xmlns="http://www.w3.org/2000/svg" class="pic-icon" width="40" height="40" viewBox="0 0 40 40"
    aria-hidden="true" focusable="false" fill="none" stroke-width="1.65" stroke-linejoin="round" stroke-linecap="round">
    ${Object.prototype.hasOwnProperty.call(pictures, name) ? pictures[name] : pictures.cube}</svg>`;
})();
