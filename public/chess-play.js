'use strict';
(()=>{
  // Friendly, unscored games stay on this device. The family scoreboard
  // is reserved for the separate Fox vs Bear match.
  const {board,glide,listen,pieceName,moves}=chess;
  const title=mode=>mode==='solo'?'Play the computer':'Play together';
  const key=mode=>'starlight.chess.v1.'+kid+'.'+mode;
  const player=color=>color==='w'?'White':'Black';
  const code=p=>p.color==='w'?p.type.toUpperCase():p.type;
  function read(mode){
    try{
      const data=JSON.parse(localStorage.getItem(key(mode)));
      if(Array.isArray(data))return data;
    }catch(e){}
    return [];
  }
  function menu(){
    const options=['solo','pair'].map((mode,i)=>{
      const desc=read(mode).length?'Continue on this device':i?'Take turns on one screen.':'You play White. The computer plays Black.';
      return btn('chGame:'+mode,chessPiece(i?'K':'n')+'<span>'+title(mode)+'<small>'+desc+'</small></span>'+icon('arrowRight',20),'drill-row');
    }).join('');
    page('Play a game',chess.matchLink()+'<h2>Practice games</h2>'+
      '<div class="drill-list">'+options+'</div><p class="rule">Practice games stay off the scoreboard. You can get a hint or take back a move.</p>','ch-menu');
  }

  // A soft opponent for a first game. Never search ahead through a game tree.
  // Suggestions prefer a checkmate, safe captures, and bringing pieces into play.
  const value={p:1,n:3,b:3,r:5,q:9,k:0};
  function suggest(game,choices){
    let best=-Infinity, picked;
    const opponent=game.turn()==='w'?'b':'w';
    for(const m of choices){
      if(m.san.endsWith('#'))return m;
      let score=(value[m.captured]||0)+(value[m.promotion]||0)+Math.random()*.6;
      if(m.san.endsWith('+'))score+=.6;
      if(m.isKingsideCastle()||m.isQueensideCastle())score+=1.7;
      if('nb'.includes(m.piece)&&'18'.includes(m.from[1]))score+=.65;
      if(/^[de][45]$/.test(m.to))score+=.7;
      game.move(m);
      if(game.isAttacked(m.to,opponent))score-=value[m.piece]*.9;
      game.undo();
      if(score>best){best=score;picked=m;}
    }
    return picked;
  }

  // Keep a session bound to its own DOM node so a pending computer move can
  // never leak into a new game, another child's page, or a scored round.
  let session;
  async function start(mode){
    const {Chess}=await import('./vendor/chess.js');
    const game=new Chess(), history=[];
    for(const lan of read(mode)){
      if(typeof lan!=='string'||!/^[a-h][1-8][a-h][1-8][nbrq]?$/.test(lan)||game.isGameOver())break;
      try{history.push(game.move(lan));}catch(e){break;}
    }
    page(title(mode),'<div class="ch-two" id="ch-match"></div>','ch-wide ch-game','chPlay');
    session={mode,game,history,root:$('#ch-match'),from:null,tip:null,promotion:null,reset:false};
    draw(session);
  }
  function save(s){
    try{localStorage.setItem(key(s.mode),JSON.stringify(s.history.map(m=>m.lan)));}
    catch(e){notify('This game can only stay open in this tab.');}
  }
  function endText(game){
    if(game.isCheckmate())return 'The king is in check and cannot get safe. '+player(game.turn()==='w'?'b':'w')+' wins!';
    if(game.isStalemate())return 'Stalemate! No legal move, but the king is safe. It’s a draw.';
    if(game.isInsufficientMaterial())return 'Too few pieces to make checkmate. It’s a draw.';
    if(game.isThreefoldRepetition())return 'The same position came up three times. It’s a draw.';
    return 'Fifty moves each with no capture or pawn move. It’s a draw.';
  }
  function note(m){
    if(m.isKingsideCastle()||m.isQueensideCastle())return player(m.color)+' castled.';
    const action=m.promotion?' became a '+pieceName(m.promotion).toLowerCase()+' on ':
      m.captured?' took a '+pieceName(m.captured).toLowerCase()+(m.isEnPassant()?' en passant on ':' on '):' moved to ';
    return player(m.color)+' '+pieceName(m.piece).toLowerCase()+action+m.to+'.';
  }
  function describe(s,choices){
    const {game,from,tip}=s;
    if(game.isGameOver())return endText(game);
    if(s.promotion)return 'Your pawn made it! Pick a new piece.';
    if(tip)return 'Try moving the '+pieceName(tip.piece).toLowerCase()+' from '+tip.from+' to '+tip.to+(tip.san.endsWith('#')?' for checkmate!':'.');
    if(from){
      const p=game.get(from), name=pieceName(p.type);
      if(!choices.length)return name+' · '+(game.isCheck()?'That won’t get the king out of check.':'Blocked or unsafe. Pick another piece.');
      if(choices.some(m=>m.isKingsideCastle()||m.isQueensideCastle()))return 'King · Take one safe step, or go two toward your rook to castle.';
      if(choices.some(m=>m.isEnPassant()))return 'Pawn · Tap the orange target behind the pawn that just passed you.';
      if(p.type==='p'&&p.color==='b')return s.flipped?'Pawn · Move up. Take a piece one step up on a slant.':
        'Pawn · Move down. Take a piece one step down on a slant.';
      return name+' · '+moves[p.type.toUpperCase()];
    }
    if(game.isCheck())return 'Get out of check. Move the king, block the attack or take the attacker.';
    return 'Tap a '+player(game.turn()).toLowerCase()+' piece. Then tap a blue ring to move.';
  }
  chess.play={describe,note,code,player};
  function draw(s,animate=false){
    const {root:el,mode,game,history,from,tip}=s;
    if(!el.isConnected)return;
    clearTimeout(s.timer);
    const pieces={};
    for(const p of game.board().flat())if(p)pieces[p.square]=code(p);
    const over=game.isGameOver(), cpu=!over&&mode==='solo'&&game.turn()==='b';
    const locked=over||cpu||s.reset||s.promotion;
    const checked=game.isCheck()?Object.keys(pieces).find(sq=>pieces[sq]===(game.turn()==='w'?'K':'k')):null;
    const choices=from?game.moves({square:from,verbose:true}):[];
    const targets=tip?[tip.to]:choices.map(m=>m.to);
    const routes=chess.routes(tip?[tip]:choices);
    const prev=history[history.length-1];
    const status=over?(game.isCheckmate()?'Checkmate!':'Draw'):cpu?'Computer’s turn':
      player(game.turn())+(checked?' is in check':' to move');
    const position=board(pieces,{all:true,action:locked?'':'chSquare',targets,selected:from,
      check:checked,tip:tip?.to,routes,last:prev?[prev.from,prev.to]:[]});
    let controls='';
    if(s.reset){
      controls='<p>Start over and clear this game?</p><div class="ch-tools">'+btn('chCancel','Keep playing','soft')+btn('chClear','Start over','primary')+'</div>';
    }else if(s.promotion){
      controls='<div class="ch-tabs">'+[...'qrbn'].map(p=>btn('chPromote:'+p,chessPiece(game.turn()==='w'?p.toUpperCase():p)+'<small>'+pieceName(p)+'</small>','')).join('')+'</div>'+btn('chCancel','Cancel','inline-link');
    }else{
      controls='<div class="ch-tools">'+(over||cpu?'':btn('chTip',icon('bulb',18)+' Hint','soft'))+
        btn('chUndo',icon('arrowLeft',18)+' Undo','soft',!history.length||cpu?'disabled':'')+'</div>'+
        '<div class="ch-tools">'+(cpu?'':listen()+btn('chReset',icon('refresh',18)+' New game','inline-link'))+'</div>';
    }
    const info=cpu?'Watch the black pieces.':describe(s,choices);
    el.innerHTML=position+'<div class="ch-copy"><div aria-live="polite"><h2>'+status+'</h2>'+
      '<p class="ch-say">'+esc(info)+'</p>'+routes.hint+(prev?'<p class="ch-last">'+esc(note(prev))+'</p>':'')+'</div>'+controls+'</div>';
    if(animate&&prev)glide(el,prev.from,prev.to);
    if(cpu)s.timer=setTimeout(()=>{
      if(!el.isConnected||s!==session)return;
      const legal=game.moves({verbose:true});
      const move=Math.random()<(kid==='bear'?0.2:0.55)?suggest(game,legal):legal[Math.floor(Math.random()*legal.length)];
      play(s,move);
    },850);
  }
  function play(s,move){
    s.history.push(s.game.move(move));
    s.from=s.promotion=s.tip=null;
    save(s);draw(s,true);
    bell(s.game.isCheck()?[659,880]:[440],.028);
  }
  function tap(square){
    const s=session,g=s.game, p=g.get(square);
    if(p?.color===g.turn()){
      s.from=s.from===square?null:square;s.tip=null;draw(s);return;
    }
    if(!s.from){notify('Pick a '+player(g.turn()).toLowerCase()+' piece first.');return;}
    const m=g.moves({square:s.from,verbose:true}).find(m=>m.to===square);
    if(!m){notify(g.isCheck()?'Keep the king safe. Try a blue ring.':'Try one of the blue rings.');return;}
    if(m.promotion){s.promotion=square;draw(s);return;}
    play(s,m);
  }
  function undo(){
    const s=session;
    if(!s.history.length)return;
    do{s.game.undo();s.history.pop();}while(s.mode==='solo'&&s.game.turn()==='b'&&s.history.length);
    s.from=s.tip=null;save(s);draw(s);
  }
  Object.assign(actions,{chPlay:menu,chGame:start,chSquare:tap,chUndo:undo,
    chPromote:p=>play(session,{from:session.from,to:session.promotion,promotion:p}),
    chTip:()=>{
      const s=session;
      s.tip=suggest(s.game,s.game.moves({verbose:true}));s.from=s.tip.from;draw(s);
    },
    chReset:()=>{session.reset=true;draw(session);},
    chCancel:()=>{session.reset=false;session.promotion=null;draw(session);},
    chClear:()=>{
      const s=session;
      s.game.reset();s.history=[];s.from=s.tip=null;s.reset=false;save(s);draw(s);
    }
  });
})();
