'use strict';
(()=>{
  const names={R:'Rook',N:'Knight',B:'Bishop',Q:'Queen',K:'King',P:'Pawn'};
  const pieceName=p=>names[p.toUpperCase()];
  const side=p=>p===p.toUpperCase()?'White':'Black';
  const label=p=>p?side(p)+' '+pieceName(p).toLowerCase():'empty';
  const files='abcdefgh';
  const squares=Array.from({length:64},(_,i)=>files[i%8]+(8-Math.floor(i/8)));
  const practiceSquares=squares.filter(s=>s[0]<='e' && s[1]<='5');
  const xy=s=>[files.indexOf(s[0]),8-Number(s[1])];
  const listen=()=>btn('chListen',icon('sound',18)+' Listen','inline-link');
  const position={};
  [...'RNBQKBNR'].forEach((p,i)=>{
    const f=files[i];
    position[f+'1']=p;position[f+'8']=p.toLowerCase();position[f+'2']='P';position[f+'7']='p';
  });

  // Lessons and a shared screen have White at the bottom. On two devices
  // each player can see their own army at the bottom of the board.
  function board(pieces,opts={}){
    const {from,targets=[],action,selected,check,last=[],answer,tip}=opts;
    const captures=opts.routes?.captures||{};
    const drawing=(opts.small?practiceSquares:opts.flipped?[...squares].reverse():squares).map(s=>{
      const [x,y]=xy(s), p=pieces[s], target=targets.includes(s);
      const take=captures[s], passed=s===opts.routes?.passed;
      const classes=['ch-square',(x+y)%2?'sea':'snowy',from===s?'origin':'',target?'ch-option':'',
        selected===s?'selected':'',p?'occupied':'',check===s?'checked':'',last.includes(s)?'last':'',
        take?'ch-capture':'',passed?'ch-passed':'',
        answer===s?'solved':'',tip===s?'suggested':''].join(' ');
      const text=(opts.small?'':(x===(opts.flipped?7:0)?'<i class="ch-rank">'+s[1]+'</i>':'')+(y===(opts.flipped?0:7)?'<i class="ch-file">'+s[0]+'</i>':''))
        +(p?chessPiece(p):'');
      const desc=s+', '+label(p)+(from===s||selected===s?', start':'')+(check===s?', in check':'')+
        (take?', capture '+take:passed?', pawn you can take en passant':target?', option':'')+(answer===s?', correct':'');
      const attrs='data-square="'+s+'" aria-label="'+esc(desc)+'"';
      const go=opts.identify&&p?'chName:'+s:opts.choices&&target?'pickChoice:'+targets.indexOf(s):
        action&&(target||opts.all)?action+':'+s:'';
      if(go)return btn(go,text,classes,attrs);
      return '<span role="img" '+attrs+' class="'+classes+'">'+text+'</span>';
    }).join('');
    const name=opts.small?'Practice corner, White at the bottom':'Chessboard, '+(opts.flipped?'Black':'White')+' at the bottom';
    return '<div class="ch-board'+(opts.flipped?' flipped':'')+'" role="group" aria-label="'+name+'">'+drawing+
      (opts.routes?.paths||'')+(opts.path?trail(from,opts.path,opts.small):'')+'</div>';
  }
  function route(from,to){
    const [x,y]=xy(from),[a,b]=xy(to);
    const corner=Math.abs((x-a)*(y-b))===2?(Math.abs(x-a)===2?[a,y]:[x,b]):null;
    return [[x,y],corner,[a,b]].filter(Boolean).map(([u,v])=>(u+.5)+','+(v+.5)).join(' ');
  }
  function trail(from,to,small){
    return '<svg aria-hidden="true" class="ch-track" viewBox="'+(small?'0 3 5 5':'0 0 8 8')+'"><polyline points="'+route(from,to)+
      '" stroke="#184c80" stroke-width=".09" stroke-linecap="round" stroke-dasharray=".05 .16" fill="none"/></svg>';
  }

  // Only legal destinations supplied by the game are marked. Keep this
  // separate from lesson choices, which can include deliberate wrong answers.
  function routes(choices){
    const captures={}, lines=new Set();
    let passed, paths='', hint='';
    for(const m of choices){
      lines.add(route(m.from,m.to));
      if(!m.captured)continue;
      const enPassant=m.isEnPassant?.();
      if(enPassant)passed=m.to[0]+m.from[1];
      captures[m.to]='the '+pieceName(m.captured).toLowerCase()+' on '+(enPassant?passed:m.to);
    }
    if(lines.size){
      paths='<svg aria-hidden="true" class="ch-track ch-routes" viewBox="0 0 8 8">'+
        Array.from(lines,points=>'<polyline points="'+points+'"/>').join('')+'</svg>';
      const list=Object.values(captures);
      if(list.length){
        const options=new Intl.ListFormat('en',{type:'disjunction'}).format(list);
        hint='<p class="ch-takes">Tap an orange target to take <b>'+options+'.</b></p>';
      }
    }
    return {captures,passed,paths,hint};
  }

  // The new position is already on the board. Start the piece at its old square.
  function glide(el,from,to,demo=false,castle=false){
    if(!el||!from||!to||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
    const slot=el.querySelector('[data-square="'+to+'"]');
    if(!slot?.querySelector('.chess-piece')||!slot.animate)return;
    const [x,y]=xy(from), [a,b]=xy(to);
    const step=slot.closest('.flipped')?-100:100;
    const frame=(dx,dy,scale)=>({transform:'translate('+step*dx+'%,'+step*dy+'%) scale('+scale+')'});
    const knight=Math.abs((x-a)*(y-b))===2;
    const frames=[frame(x-a,y-b,1)];
    if(knight)frames.push(Math.abs(x-a)===2?frame(0,y-b,1.15):frame(x-a,0,1.15));
    if(castle)frames.push(frame((x-a)/2,y===7?-.8:.8,1.12));
    frames.push(frame(0,0,1));
    slot.style.zIndex='4';
    return slot.querySelector('.chess-piece').animate(frames,{duration:demo?850:360,fill:'backwards',easing:'ease-in-out'});
  }
  function emblem(l){
    const d=l.demo;
    const piece=d.piece||d.board?.[d.from]||'K';
    return '<div class="ch-emblem" aria-hidden="true">'+chessPiece(piece)+'</div>';
  }
  function objective(){
    return btn('chRules:0',chessPiece('k')+'<span>How do I win?<small>Set up the board and learn checkmate</small></span>'+icon('arrowRight',20),'practice-link ch-rules-link');
  }
  function identify(s){
    const el=$('.ch-identify');
    const p=position[s];
    el.querySelector('.selected')?.classList.remove('selected');
    el.querySelector('[data-square="'+s+'"]').classList.add('selected');
    const text=label(p);
    el.querySelector('small').textContent=text;
    if(sound&&window.speechSynthesis?.getVoices().some(v=>v.localService&&/^en[-_]/i.test(v.lang)))say(text);
  }
  function setup(){
    return '<div class="ch-identify">'+board(position,{identify:true})+
      '<small aria-live="polite">Tap a piece to learn its name.</small></div>';
  }
  function showDemo(step=0){
    const demo=profile.chess.levels[selection.level-1].demo, el=$('#ch-demo');
    if(!demo.to&&!demo.special)return;
    // Explicit steps also work without animations for reduced motion.
    const stages={
      promotion:[['d7','d8','The pawn reaches the last row.'],[null,'d8','Choose a new piece. Here we pick a queen.']],
      castle:[['e1','g1','The king goes two steps.'],['h1','f1','The rook hops over. That is one turn.']],
      pass:[['d7','d5','Black moves two squares.'],['e5','d6','White takes the pawn in passing.']]
    }[demo.special]||[[demo.from,demo.to,'']];
    const pieces={...demo.board};
    const [from,to,caption]=step?stages[step-1]:[stages[0][0],null,''];
    for(let i=0;i<step;i++){
      const [a,b]=stages[i];
      if(a){pieces[b]=pieces[a];delete pieces[a];}
      else pieces[b]='Q';
      if(i===1&&demo.special==='pass')delete pieces.d5;
    }
    clearTimeout(el.timer);
    const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
    const controls=$('#ch-progress');
    el.innerHTML=board(pieces,{from,last:to?[to]:[],path:from&&to?to:null})+
      (demo.special?'<small aria-live="polite">'+esc(caption||'Watch the gold square.')+'</small>':'');
    if(from&&to)glide(el,from,to,true,demo.special==='castle'&&step===2);
    controls.innerHTML=step===stages.length?btn('chReplay',icon('refresh',18)+' Replay','inline-link'):
      btn('chStep:'+(step+1),icon('play',16)+(step?' Next step':' Show move'),'inline-link');
    if(step<stages.length&&!reduced){
      el.timer=setTimeout(()=>{if(el.isConnected)showDemo(step+1);},step?2000:1100);
    }
  }
  function lesson(){
    if(selection.mode==='review'){
      page('Chess review','<div class="ch-pair">'+chessPiece('Q')+chessPiece('n')+'</div>'+
        '<p class="desc">Try five questions from a lesson you’ve seen. Use a hint if you get stuck.</p>'+
        '<div class="actions">'+btn('start',icon('play',18)+' Start review','primary')+'</div>','ch-teach',selectionBack);
      return;
    }
    const l=profile.chess.levels[selection.level-1], d=l.demo;
    const visual=Object.keys(d.board).length===32?setup():board(d.board);
    page(esc(l.title),'<div class="ch-two"><div id="ch-demo">'+visual+'</div>'+
      '<div class="ch-copy"><p class="tag">Chess · Lesson '+l.id+'</p><p class="ch-say">'+esc(l.lesson)+'</p>'+
      '<div class="ch-tools">'+listen()+(d.to||d.special?'<span id="ch-progress"></span>':'')+'</div>'+
      '<div class="actions">'+btn('start',icon('play',18)+(l.completed?' Replay quiz':' Try it'),'primary')+'</div>'+
      '<small>'+(l.completed?'Replay for up to 5 points.':'Get 4 of 5 right to earn a star.')+'</small></div></div>',
      'ch-wide ch-teach',selectionBack);
    showDemo();
  }
  function practice(q){
    let image='';
    if(q.board)image=board(q.board,{from:q.from,targets:q.from?q.choices:[],choices:true});
    if(q.piece)image='<div class="ch-big" role="img" aria-label="'+label(q.piece)+'">'+chessPiece(q.piece)+'</div>';
    const picks=q.from?'<p class="ch-move-tip">Tap a blue ring.</p>':
      '<div class="ch-options">'+q.choices.map((c,i)=>btn('pickChoice:'+i,q.symbols?chessPiece(c):esc(c),
        'soft',q.symbols?'aria-label="'+label(c)+'"':'')).join('')+'</div>';
    return '<div class="ch-question"><h1>'+esc(q.prompt)+'</h1>'+image+picks+
      '<div class="help">'+btn('chPrompt',icon('sound',18)+' Listen','inline-link')+btn('hint',icon('bulb',18)+' Hint','inline-link')+'</div>'+
      '<div class="clue" hidden>'+esc(q.hint)+'</div></div>';
  }
  function readPrompt(){
    const q=round.question;
    if(!$('.clue').hidden)return say(q.hint);
    // Read the words in button order. Naming picture choices would give
    // away the piece on a "Tap the knight" card.
    const options=q.from?' Tap a blue ring.':q.symbols?'':' '+q.choices.join(' or ')+'.';
    say(q.prompt+options);
  }
  function feedback(q,r){
    const wrap=$('.ch-question'), feedback=$('#feedback');
    if(window.speechSynthesis)speechSynthesis.cancel();
    wrap.querySelectorAll('button').forEach(b=>b.disabled=true);
    wrap.querySelectorAll('.clue,.help,.ch-move-tip').forEach(el=>el.hidden=true);
    if(q.from){
      const pieces={...q.board}, to=r.answer;
      pieces[to]=pieces[q.from];delete pieces[q.from];
      wrap.querySelector('.ch-board').outerHTML=board(pieces,{from:q.from,answer:to,path:to});
      glide(wrap,q.from,to);
    }else{
      wrap.querySelectorAll('.ch-options button')[q.choices.indexOf(r.answer)].classList.add('ch-right');
    }
    const answer=q.symbols?pieceName(r.answer):r.answer;
    const title=r.correct?'You got it!':q.from?'Try this move':'Answer · '+esc(answer);
    feedback.innerHTML='<p class="feedback-line '+(r.correct?'positive':'')+'">'+icon(r.correct?'check':'bulb',21)+title+'</p>'+
      '<p class="feedback-tip ch-say">'+esc(r.explain)+'</p><div class="actions">'+listen()+btn('next','Next '+icon('arrowRight',18),'primary')+'</div>';
    feedback.scrollIntoView({block:'nearest'});
  }

  const rules=[
    ['Ready to play',position,'White goes first. Take turns moving one piece. Your goal is checkmate. Trap the other king so it cannot get out of check.'],
    ['Set the board',position,'Put a light square on your right. Rooks go in the corners. Then knights, then bishops. Queen on her own color. King beside her. Pawns in front.'],
    ['Check',{h8:'k',f6:'K',h1:'R'},'Black to move. The rook attacks the black king. That’s check! Move the king, block the attack or take the attacker. Here the king can go left.',{check:'h8',targets:['g8']}],
    ['Checkmate',{h8:'k',f6:'K',g7:'Q'},'The queen checks the black king. No safe square. No way to block. The white king guards the queen. That’s checkmate. White wins!',{check:'h8',from:'g7'}],
    ['Stalemate',{h8:'k',f6:'K',g6:'Q'},'Black to move. The king has no safe move, but it is not in check. This is stalemate. The game is a draw.',{from:'g6'}]
  ];
  function showRule(i){
    const [title,layout,text,opts]=rules[i];
    page(title,'<div class="ch-two">'+(layout===position?setup():board(layout,opts))+'<div class="ch-copy"><p class="tag">How to play · '+(i+1)+' of '+rules.length+'</p>'+
      '<p class="ch-say">'+text+'</p>'+listen()+'<div class="actions">'+
      (i?btn('chRules:'+(i-1),icon('arrowLeft',18)+' Back','soft'):'')+
      (i===rules.length-1?btn('chGuide','Meet the pieces','primary'):btn('chRules:'+(i+1),'Next '+icon('arrowRight',18),'primary'))+
      '</div></div></div>','ch-wide ch-teach');
  }

  // Single-piece practice deliberately omits kings and turns. The full game
  // below the Play button uses the separate legal move generator.
  const moves={
    R:'Slide straight up, down or sideways. Stop at the first piece.',
    B:'Slide on a slant. A bishop stays on one color.',
    N:'Jump two squares one way, then one to the side. Make an L. You can hop over pieces.',
    Q:'Slide straight or on a slant. Stop at the first piece.',
    K:'Take one step in any direction. Never step into danger.',
    P:'White pawns go up. Go one step, or two on the first move. Take a piece one step on a slant.'
  };
  let guide;
  function guideTargets(){
    const {piece,square,pieces}=guide,[x,y]=xy(square);
    return squares.filter(s=>{
      if(square===s||pieces[s]&&side(pieces[s])==='White')return false;
      const [a,b]=xy(s),dx=Math.abs(a-x),dy=Math.abs(b-y);
      if(piece==='P')return dx===1?b===y-1&&pieces[s]:
        dx===0&&!pieces[s]&&(b===y-1||(y===6&&b===y-2&&!pieces[files[x]+'3']));
      if(piece==='N')return dx*dy===2;
      if(piece==='K')return Math.max(dx,dy)===1;
      return (piece!=='B'&&(!dx||!dy))||(piece!=='R'&&dx===dy);
    });
  }
  function drawGuide(last){
    const {piece,square,pieces}=guide;
    const done=piece==='P'&&square[1]==='8';
    const targets=guideTargets(), map=routes(targets.map(to=>({from:square,to,captured:pieces[to]})));
    $('#ch-lab').innerHTML=board(pieces,{from:square,targets,action:'chMove',routes:map});
    $('#ch-task').innerHTML=done?'You reached the end! In a game, choose a queen, rook, bishop or knight.':
      'Tap a blue ring to move.'+map.hint;
    if(last)glide($('#ch-lab'),last,square);
  }
  function moveGuide(to){
    if(!guideTargets().includes(to))return;
    const {piece,pieces,square}=guide;
    delete pieces[square];pieces[to]=to[1]==='8'&&piece==='P'?'Q':piece;
    guide.square=to;
    drawGuide(square);
    bell([523,659]);
  }
  function guidePage(piece='R'){
    const square=piece==='P'?'d2':'d4';
    const pieces=piece==='P'?{c3:'p',e3:'p'}:piece==='N'?{c4:'P',d5:'P',e4:'P'}:{};
    guide={piece,square,pieces:{...pieces,[square]:piece}};
    const tabs=Object.keys(moves).map(p=>btn('chGuide:'+p,chessPiece(p)+'<small>'+pieceName(p)+'</small>','',
      'aria-pressed="'+(p===piece)+'"')).join('');
    page('Piece guide','<div class="ch-tabs">'+tabs+'</div><div class="ch-two"><div id="ch-lab"></div>'+
      '<div class="ch-copy"><h2>'+pieceName(piece)+'</h2><p class="ch-say">'+moves[piece]+'</p>'+
      '<div id="ch-task" aria-live="polite"></div><div class="ch-tools">'+listen()+btn('chGuide:'+piece,icon('refresh',18)+' Reset','inline-link')+'</div>'+
      '<div class="actions">'+btn('chPlay','Play a game '+icon('arrowRight',18),'primary')+'</div></div></div>','ch-wide ch-guide');
    drawGuide();
  }
  Object.assign(actions,{chRules:i=>showRule(Number(i)),chGuide:guidePage,chReplay:showDemo,chStep:n=>showDemo(Number(n)),chName:identify,chMove:moveGuide,chPrompt:readPrompt,
    chListen:()=>say([$('.ch-say'),$('.ch-takes')].filter(Boolean).map(el=>el.textContent).join(' '))});
  window.chess={emblem,objective,lesson,practice,feedback,board,glide,listen,pieceName,side,moves,routes};
})();
