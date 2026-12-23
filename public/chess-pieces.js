'use strict';
(()=>{
  // Shared carved bases and flat facets stay crisp on a small board. No
  // gradient or mask IDs, so a piece can appear in any number of squares.
  function draw(type,white){
    const edge=white?'#172f54':'#081832', body=white?'#fff9e9':'#243e67';
    const shade=white?'#bed3e5':'#12284c', light=white?'#fff':'#5576a1';
    const mark=white?edge:'#f0f7ff', gold='#ffbf37';
    const fill=(d,color)=>`<path d="${d}" fill="${color}"/>`;
    const line=(d,color,width)=>`<path d="${d}" fill="none" stroke="${color}" stroke-width="${width}"/>`;
    const solid=(d,color=body,width=3.3)=>`<path d="${d}" fill="${color}" stroke="${edge}" stroke-width="${width}"/>`;
    const circle=(x,y,r,color,width=0)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${color}" stroke="${edge}" stroke-width="${width}"/>`;
    const bead=(x,y)=>circle(x,y,4.3,gold,2.7)+circle(x-1,y-1,1.4,'#fff4ae');
    const foot=solid('M18 55H54Q60 58 60 63Q60 65 57 65H15Q12 65 12 63Q12 58 18 55Z')
      +fill('M14 63L16 61H50Q54 61 53 57Q58 60 58 63Z',shade)
      +line('M19 59H27',light,2.6);
    const stem=solid('M24 36H48Q47 47 55 54Q56 56 53 56H19Q16 56 17 54Q25 47 24 36Z')
      +fill('M26 40H46Q46 48 53 54H39Q44 51 41 45H25Z',shade)
      +line('M28 46L26 51',light,3);
    const collar=solid('M22 36H50A3.5 3.5 0 0 1 50 43H22A3.5 3.5 0 0 1 22 36Z',body,2.8)
      +line('M23 39H32',light,2.5);
    let carving;
    switch(type){
      case 'K':
        carving=stem
          +solid('M32 25V16H26V9H32V4H40V9H46V16H40V25Z')
          +solid('M22 37C21 32 10 29 13 21C16 13 29 17 36 24C43 17 56 13 59 21C62 29 51 32 50 37Z')
          +fill('M48 19Q61 21 47 31L45 35H49Q50 32 55 28Q62 19 48 19Z',shade)
          +line('M18 24Q18 20 23 21',light,3)
          +solid('M36 25L41 31L36 37L31 31Z',gold,2.4)+collar;
        break;
      case 'Q':
        carving=stem
          +solid('M20 37L10 15L26 26L36 8L46 26L62 15L52 37Z')
          +fill('M20 32L51 32L58 20L51 36H21Z',shade)
          +line('M36 19L32 27',light,3)
          +bead(10,15)+bead(36,8)+bead(62,15)+collar;
        break;
      case 'B':
        carving=stem
          +solid('M24 40Q11 30 36 10Q61 30 48 40Z')
          +fill('M41 18Q53 30 46 37H38Q48 32 41 18Z',shade)
          +line('M26 30Q27 26 31 23',light,3)
          +line('M46 20L36 30',mark,4.6)+bead(36,10)+collar;
        break;
      case 'N':
        carving=solid('M19 56C20 48 28 44 31 36Q27 38 23 38L20 42Q18 44 15 42L10 38Q8 36 10 33L21 19L20 10Q20 7 23 9L31 13C47 10 62 27 55 56Z')
          +fill('M32 15Q59 15 53 54H41Q52 28 32 15Z',shade)
          +line('M32 14Q45 18 47 33',edge,3)
          +line('M17 30L24 21',light,3)
          +line('M31 36Q35 34 36 30',edge,3.3)
          +circle(28,24,3.1,mark)+circle(29,24,1.6,edge)+circle(16,36,1.9,mark);
        break;
      case 'R':
        carving=solid('M22 30H50Q48 46 55 54Q56 56 53 56H19Q16 56 17 54Q24 46 22 30Z')
          +fill('M24 32H48Q47 46 53 54H42Q45 46 43 38H24Z',shade)
          +line('M28 38L27 48',light,3.4)
          +solid('M15 12H24V21H31V12H41V21H48V12H57V27L51 33H21L15 27Z')
          +fill('M17 26H52V14H55V26L50 31H22Z',shade)
          +line('M36 41V46',mark,4);
        break;
      case 'P':
        carving=stem+circle(36,26,14,body,3.3)
          +fill('M44 17A12 12 0 0 1 26 33Q45 37 44 17Z',shade)
          +line('M29 24Q30 20 34 19',light,3.4)+collar;
        break;
    }
    const piece=type==='P'?`<g transform="translate(5.4 9.75) scale(.85)">${carving}${foot}</g>`:carving+foot;
    return `<svg xmlns="http://www.w3.org/2000/svg" class="chess-piece" viewBox="0 0 72 72" aria-hidden="true" focusable="false" stroke-linejoin="round" stroke-linecap="round"><ellipse cx="36" cy="64" rx="${type==='P'?24:28}" ry="4" fill="#081832" opacity=".18"/>${piece}</svg>`;
  }
  const pieces=new Map(Array.from('KQRBNPkqrbnp',code=>[code,draw(code.toUpperCase(),code===code.toUpperCase())]));
  window.chessPiece=code=>pieces.get(code)||'';
})();
