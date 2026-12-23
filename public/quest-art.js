'use strict';
(() => {
  const ink='#132d55', snow='#fffefa', frost='#c3e6ff', gold='#ffcb43', light='#fff7ad';
  const path=(d,fill,weight=0,stroke=ink)=>
    `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${weight}"/>`;
  const line=(d,color,width)=>path(d,'none',width,color);
  const dot=(x,y,r,fill,weight=0)=>
    `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${ink}" stroke-width="${weight}"/>`;
  const spark=(x,y,r,fill=light)=>`<g transform="translate(${x} ${y}) scale(${r/10})">`+
    path('M0-10Q1-1 9 0Q1 1 0 10Q-1 1-9 0Q-1-1 0-10Z',fill)+'</g>';
  const svg=(size,art)=>`<svg xmlns="http://www.w3.org/2000/svg" class="quest-art" aria-hidden="true"
    viewBox="0 0 120 120" width="${size}" height="${size}" stroke-linecap="round" stroke-linejoin="round">${art}</svg>`;

  function foxCoat(){
    return path('M33 114Q1 115 4 80Q30 89 33 114Z',frost,3.3)+
      path('M6 83Q18 87 21 94L14 92 16 98 8 95Z',snow)+
      path('M30 75Q16 95 22 111Q46 122 80 111Q87 89 72 74Z','#3473bf',3.6)+
      path('M40 90L50 88 62 90 55 96 60 98 51 115 43 113Z',frost)+
      path('M42 93L56 91 49 110Z',snow)+
      path('M36 87Q18 94 19 106Q21 116 37 112Q44 108 39 98Z',snow,3)+
      line('M26 109L27 105M32 110L33 106','#779ece',2.3)+
      path('M52 82Q54 96 64 113L82 106Q70 94 69 78Z','#008d88',3.3)+
      line('M62 104L74 99M65 109L77 104','#fff3b7',3.1)+
      path('M18 69Q15 86 29 90Q52 99 76 86Q84 80 77 68Z','#00ada0',3.5)+
      path('M20 74Q43 94 78 76Q72 87 49 88Q29 88 20 74Z','#00757f')+
      line('M25 82Q28 86 40 88','#69efd0',2.7);
  }

  function foxFace(){
    const eyes=[32,66].map(x=>dot(x,50,6.2,ink)+dot(x-1.5,48,2.2,snow)+dot(x+2,52,1.1,'#76b8db')).join('');
    return path('M14 40Q7 26 9 10Q10 6 14 8Q27 13 35 23L62 22Q72 12 83 8Q88 7 88 12Q88 28 82 39L89 52 84 51 91 62 83 61Q75 72 53 79Q49 81 44 79Q22 73 13 63L6 64 12 53 6 54Z',snow,3.6)+
      path('M17 34Q13 28 14 14Q25 20 28 26Z','#ff9e9b')+
      path('M70 25Q75 18 83 14Q83 26 80 34Z','#ffac91')+
      path('M15 47Q19 31 28 26L72 26Q80 35 82 47Q63 40 49 59Q33 41 15 47Z','#d0ebff')+
      path('M12 60Q25 67 41 72L36 66 51 78Q28 73 16 61Z',frost)+
      path('M86 55L81 60Q77 69 56 76Q78 62 75 58L83 51Z','#ffdc83')+
      line('M22 58L29 59M69 59L76 58','#ff9f97',4.6)+eyes+
      path('M42 60Q43 56 49 56Q55 56 56 60Q49 71 42 60Z',ink)+
      line('M46 59H49','#95bedc',1.7)+
      line('M49 64V66Q45 71 41 66M49 66Q53 71 57 66',ink,2.5);
  }

  function explorerCap(){
    return dot(39,10,8,gold,3.2)+dot(37,8,3,light)+
      path('M21 31Q23 12 45 11Q67 9 75 28Z','#2864ae',3.3)+
      path('M25 27Q28 12 53 13Q39 15 37 25Z','#52aafa')+
      line('M51 13Q57 16 60 22M33 23Q34 18 38 15','#153c79',2.1)+
      path('M18 31Q19 24 44 21Q70 18 78 26L79 32Q79 36 73 35Q47 31 23 39Q18 40 18 31Z','#235298',3.3)+
      line('M23 31Q32 25 47 25','#70ceff',2.6)+
      dot(61,28,10,gold,2.6)+dot(61,28,7,'#0b7780')+
      path('M64 20L64 29 58 36 58 27Z',snow)+path('M58 27L64 20 64 29Z','#ff7061');
  }

  function lantern(){
    return path('M76 78Q82 71 84 64Q90 60 96 69Q95 84 81 94Z','#3971b6',3.2)+
      path('M83 60Q84 51 93 54Q102 56 99 66Q97 72 89 72Q81 71 83 60Z',snow,3.2)+
      line('M100 75C118 51 84 53 92 68',ink,5.5)+
      line('M100 75C118 51 84 53 92 68',gold,2.4)+
      path('M85 76H111L114 102H82Z','#ff9b26',3.2)+
      path('M89 78H107L109 99H87Z',gold)+
      path('M90 98Q84 93 98 81Q97 87 104 89Q110 94 105 98Z',light)+
      spark(97,93,7,snow)+
      path('M81 77L92 67H104L115 77ZM85 101H111L115 109H81Z','#bb4531',3.2)+
      line('M91 73L94 70H99M88 105H98','#ffbd59',2.5)+
      spark(101,40,8,gold)+spark(112,51,4,snow)+spark(74,97,5,light);
  }

  window.questFox=(size=100)=>svg(size,foxCoat()+foxFace()+explorerCap()+lantern());

  function star(x,y,r){
    return `<g transform="translate(${x} ${y}) scale(${r/22})">`+
      path('M0-22L7-8 22-6 11 5 14 21 0 13-14 21-11 5-22-6-7-8Z',gold,3.7)+
      path('M0-18L0 0-17-5-6-6Z',light)+
      path('M0 0L17-5 9 4 12 17 0 11Z','#ff9d24')+
      path('M0 0L-11 17-8 5Z','#fff183')+'</g>';
  }

  function lid(){
    return path('M9 61Q9 26 28 25H92Q111 26 111 61Z','#278ce7',4.5)+
      path('M14 53Q15 31 29 30H91Q101 31 104 44Q49 35 14 53Z','#59c7fa')+
      line('M39 34H78','#c0efff',4)+
      path('M10 62Q9 28 28 25H39Q26 32 27 62ZM93 62Q94 32 81 25H92Q111 26 110 62Z',gold,3.7)+
      line('M17 48Q18 36 25 31M96 32L100 37',light,3.5)+
      spark(83,17,10,gold)+spark(97,9,5,snow);
  }

  function treasure(){
    return path('M14 68L7 41Q5 27 16 27H104Q115 27 113 41L106 68Z',gold,4.4)+
      path('M23 67L16 37H104L97 67Z','#3b3378',3.6)+
      path('M30 66L10 16 50 50 60 5 72 51 110 16 90 66Z','#ffdb6355')+
      path('M40 66L26 33 53 58 60 25 68 58 94 33 80 66Z','#fff294bb')+
      [26,42,60,78,94].map((x,i)=>dot(x,i%2?55:60,10,gold,2.6)+dot(x-1,i%2?52:57,5,light)).join('')+
      star(60,27,22)+spark(27,17,10,gold)+spark(89,12,7,light)+spark(111,20,5,gold);
  }

  window.questChest=(size=88,opened=false)=>svg(size,
    (opened?treasure():lid())+
    path('M10 62H110L105 103Q104 108 99 108H21Q16 108 15 103Z','#2453ad',4.6)+
    path('M17 71H103L100 94Q33 93 21 99Z','#248be4')+
    path('M24 78H67L32 94H24ZM78 78H90L54 94H42Z','#49b8fb')+
    path('M11 66H27L30 96H90L93 66H109L105 103Q104 108 99 108H21Q16 108 15 103Z',gold,3.8)+
    line('M22 100H67M17 76L18 88M98 77L97 87',light,3.2)+
    path('M7 60H113V72H7Z',gold,4)+line('M13 64H78',light,3.4)+
    dot(20,66,2.7,ink)+dot(100,66,2.7,ink)+
    (opened?path('M52 67H68V80L60 85 52 80Z',gold,3.3)+dot(60,75,3,ink)+spark(82,48,10,snow):
      dot(60,66,20,'#163d7c',3)+star(60,65,16))+
    spark(15,52,10,snow)+spark(102,97,9,light));
})();
