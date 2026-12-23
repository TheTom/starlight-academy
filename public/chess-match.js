'use strict';
(()=>{
  const url='/api/chess-match';
  const {board,glide,pieceName}=chess;
  const {describe,note,code,player}=chess.play;
  const other=k=>k==='fox'?'bear':'fox';
  const turn=m=>m.moves.length%2?other(m.white):m.white;
  const link=(action,label)=>btn(action,label,'inline-link');
  const hear=()=>link('vsHear',icon('sound',18)+' Listen');
  const promise='I’ll take turns, use kind words and say “Good game!” whether I win or lose.';
  const rule='I’ll say “good game” whether I win or lose. If I feel upset, I can take a break.';
  let session;

  chess.matchLink=()=>btn('vsOpen',`<i>${portrait('fox')}${portrait('bear')}</i>
    <span>${matchup()}<small>Two devices · Scoreboard</small></span>${icon('arrowRight',20)}`,'practice-link vs-link');

  function scoreboard(m){
    const side=k=>`<div class="vs-side">${portrait(k)}<div><b>${names[k]}</b>
      <span>${plural(m.score[k],'win')}</span></div></div>`;
    return `<section class="vs-score" aria-label="Chess scoreboard">
      ${side('fox')}<div class="vs-center"><small>Scoreboard</small>
      <strong>${plural(m.score.draws,'draw')}</strong></div>${side('bear')}</section>`;
  }
  function seats(white){
    const seat=(who,piece,color)=>`<span>${chessPiece(piece)}<b>${names[who]}</b> · ${color}</span>`;
    return `<div class="vs-seats">${seat(white,'K','White')}${seat(other(white),'k','Black')}</div>`;
  }
  function lobby(s){
    const m=s.match, white=m.state==='finished'?other(m.white):m.white;
    const friend=names[other(kid)];
    if(m.ready===kid){
      return `<div class="vs-lobby">${seats(white)}
        <h2>Waiting for ${friend}</h2>
        <p class="vs-help">On the other device, choose ${friend}, then Chess, then ${matchup()}. Tap <b>${friend} is ready</b>.</p>
        <p class="vs-promise">${icon('clock',22)}Your game will start here automatically.</p>
        <div class="ch-tools">${hear()}${link('vsCancel','Cancel invite')}</div></div>`;
    }
    const help=m.ready?friend+' is ready on the other device. Join to start!':
      'Play on two devices. Each of you taps ready on your own screen.';
    return `<div class="vs-lobby">${seats(white)}
      <h2>Our chess promise</h2>
      <p class="vs-promise">${icon('heart',23)}${promise}</p>
      <p class="vs-rule">${rule}</p>
      <p class="vs-help">${help}</p>
      <div class="actions">${hear()}${btn('vsReady',icon('check',20)+names[kid]+' is ready','primary')}</div>
      ${m.ready?link('vsCancel','Decline invite'):
        m.state==='finished'?link('vsReturn','Back to result'):''}</div>`;
  }

  function result(m){
    const reason={
      checkmate:'Checkmate! The king cannot get out of check.',
      stalemate:'Stalemate. The king is safe but there is no legal move.',
      material:'Too few pieces are left to make checkmate.',
      repetition:'The same position came up three times.',
      fifty:'Fifty moves each without a capture or a pawn move.',
      agreement:'You both agreed to a draw.',
      resign:m.winner?names[other(m.winner)]+' resigned.':''
    }[m.reason];
    return `<h2>${m.winner?names[m.winner]+' wins!':'It’s a draw!'}</h2>
      <p>${reason}</p>
      <p class="vs-promise">${icon('heart',21)}Say “Good game!” and tell each other one move you liked.</p>
      <p class="vs-rule">Game results don’t change your points.</p>
      <div class="actions">${hear()}${btn('vsAgain',icon('refresh',17)+' Play again','primary')}</div>`;
  }
  function options(s){
    const who=kid;
    const m=s.match, canScore=m.moves.length>=2;
    const back=link('vsClose','Back to game');
    if(s.panel==='resign'){
      return `<h2>Resign, ${names[who]}?</h2><p>${names[other(who)]} will win this game. This can’t be undone.</p>
        <div class="actions">${btn('vsClose','Keep playing','primary')}${btn('vsResign','Yes, resign')}</div>`;
    }
    return `<h2>${names[who]}’s choices</h2><p class="vs-rule">You can take a break. Your game saves after every move.</p>
      <div class="vs-choices">
        ${btn('vsOffer:stop','Ask to stop without scoring')}
        ${canScore?btn('vsOffer:draw','Offer a draw')+link('vsPanel:resign','Resign this game'):''}
        ${back}</div>`;
  }
  function reply(m){
    const {kid:sender,kind}=m.offer;
    const respond=sender!==kid;
    const title=kind==='draw'?'Call it a draw?':'Stop without scoring?';
    const info=kind==='draw'?'The scoreboard will show a draw.':'The game will end. The score will stay the same.';
    return `<h2>${title}</h2><p>${names[sender]} asked to ${kind==='draw'?'draw':'stop'}. ${info}</p>
      <p class="vs-rule">${respond?names[other(sender)]+', do you agree?':'Waiting for '+names[other(sender)]+'.'}</p>
      <div class="actions">${respond?btn('vsDecline','Keep playing','primary')+btn('vsAccept','Yes, '+(kind==='draw'?'draw':'stop')):
       btn('vsDecline','Take back request')}</div>`;
  }
  function promotion(s){
    return `<h2>Pick a new piece</h2><p>Your pawn reached the last row!</p>
      <div class="ch-tabs">${[...'qrbn'].map(p=>btn('vsPromote:'+p,
        chessPiece(s.game.turn()==='w'?p.toUpperCase():p)+'<small>'+pieceName(p)+'</small>','')).join('')}</div>
      ${link('vsClose','Cancel')}`;
  }
  function gameView(s){
    const {game,match:m,from,prev}=s;
    const who=turn(m), mine=who===kid;
    const over=m.state==='finished', locked=over||!mine||m.offer||s.panel||s.promotion;
    const pieces={};
    for(const p of game.board().flat())if(p)pieces[p.square]=code(p);
    const check=game.isCheck()?Object.keys(pieces).find(sq=>pieces[sq]===(game.turn()==='w'?'K':'k')):null;
    const choices=from?game.moves({square:from,verbose:true}):[];
    const routes=chess.routes(choices);
    const position=board(pieces,{flipped:s.flipped,all:true,action:locked?'':'vsSquare',
      selected:from,targets:choices.map(x=>x.to),routes,check,last:prev?[prev.from,prev.to]:[]});
    let text;
    if(over)text=result(m);
    else if(m.offer)text=reply(m);
    else if(s.panel)text=options(s);
    else if(s.promotion)text=promotion(s);
    else{
      const title=names[who]+(check?' is in check!':'’s turn');
      const cue=mine?describe(s,choices):'Wait for '+names[who]+' to move. You play '+player(game.turn()==='w'?'b':'w')+'.';
      text=`<div class="vs-turn">${portrait(who)}<div><small>${player(game.turn())} to move</small><h2>${title}</h2></div></div>
        <p class="vs-guide">${esc(cue)}</p>${routes.hint}
        ${prev?'<p class="ch-last">'+esc(note(prev))+'</p>':'<p class="ch-last">Try to checkmate the other king.</p>'}
        <div class="ch-tools">${hear()}${link('vsPanel:menu','Game options')}</div>`;
    }
    return `<div class="ch-two">${position}<div class="ch-copy">${seats(m.white)}
      <div class="vs-info" aria-live="polite">${text}</div></div></div>`;
  }
  function draw(s){
    if(s.match.state!=='playing'&&needsReview(s.match)){
      s.el.closest('.vs-page').classList.remove('vs-wide');
      s.el.innerHTML=scoreboard(s.match)+chess.finishGate(s.match.finishing);
      return;
    }
    const lobbyOpen=['waiting','idle'].includes(s.match.state)||s.again;
    s.el.closest('.vs-page').classList.toggle('vs-wide',!lobbyOpen);
    s.el.innerHTML=scoreboard(s.match)+(lobbyOpen?lobby(s):gameView(s));
  }
  const needsReview=m=>!m.finishing.fox||!m.finishing.bear;
  function update(s,m){
    if(!s.el.isConnected||s!==session)return;
    const old=s.match;
    if(old&&old.id===m.id&&old.version===m.version&&
        old.finishing.fox===m.finishing.fox&&old.finishing.bear===m.finishing.bear)return;
    // A sleeping tab may have missed an agreed stop and a fresh opening.
    const continuing=old?.id===m.id&&old.moves.every((move,i)=>m.moves[i]===move);
    const animate=continuing&&old.moves.length+1===m.moves.length;
    if(!continuing){
      s.game=new s.Chess();
      s.prev=null;
    }
    for(let i=continuing?old.moves.length:0;i<m.moves.length;i++)s.prev=s.game.move(m.moves[i]);
    s.match=m;
    s.flipped=m.white!==kid;
    // The review is saved separately from the match. A waiting player
    // should see Ready as soon as both finish, even on the same match ID.
    s.again=m.state==='finished'&&(old?needsReview(old):s.fromReview);
    s.from=s.panel=s.promotion=null;
    draw(s);
    if(animate){
      glide(s.el,s.prev.from,s.prev.to);
      bell(m.state==='finished'?[523,659,784]:s.game.isCheck()?[659,880]:[440],.03);
    }
  }

  // A poll may finish after the next tap. Ignore its snapshot if this tab
  // already sent a newer request, and leave other pages entirely alone.
  async function poll(s){
    if(!s.el.isConnected||session!==s)return;
    if(!document.hidden&&!s.sending){
      const seq=s.sent;
      try{
        const m=await api(url);
        if(seq===s.sent&&s.el.isConnected){
          s.status.textContent='';
          update(s,m);
        }
      }catch(e){
        if(seq===s.sent)s.status.textContent='Reconnecting to the game…';
      }
    }
    if(s.el.isConnected)s.timer=setTimeout(()=>poll(s),1300);
  }
  async function send(action,params={}){
    const s=session,{id,version,state}=s.match;
    s.sent++;
    s.sending=true;
    try{
      const m=await api(url,{id,version,kid,action,...params});
      s.status.textContent='';
      update(s,m);
    }catch(e){
      if(e.status===409){
        const latest=await api(url);
        update(s,latest);
        // The two ready taps can arrive before either screen has polled.
        // Join that invitation once. Never replay a move or game decision.
        if(action==='ready'&&state!=='waiting'&&latest.ready===other(kid)&&
           (id===latest.id?latest.version===version+1:latest.id===id+1&&latest.version===1)){
          return await send('ready');
        }
      }else s.status.textContent='Checking the board again…';
      notify(e.message);
    }finally{s.sending=false;}
  }
  async function open(source){
    const [{Chess},m]=await Promise.all([import('./vendor/chess.js'),api(url)]);
    page(matchup(),'<div id="vs-match"></div><small role="status" id="vs-status"></small>','vs-page ch-game');
    const s=session={Chess,el:$('#vs-match'),status:$('#vs-status'),sent:0,fromReview:source==='review'};
    update(s,m);
    s.timer=setTimeout(()=>poll(s),1300);
  }
  function move(to,promotion=''){
    const s=session;
    return send('move',{move:s.from+to+promotion});
  }
  function tap(square){
    const s=session,g=s.game,p=g.get(square);
    if(p?.color===g.turn()){
      s.from=s.from===square?null:square;
      return draw(s);
    }
    if(!s.from)return notify('Choose a '+player(g.turn()).toLowerCase()+' piece first.');
    const m=g.moves({square:s.from,verbose:true}).find(m=>m.to===square);
    if(!m)return notify(g.isCheck()?'Keep the king safe. Try a blue ring.':'Try one of the blue rings.');
    if(m.promotion){s.promotion=square;return draw(s);}
    return move(square);
  }
  function control(values){
    Object.assign(session,values);
    draw(session);
  }
  Object.assign(actions,{
    vsOpen:open,vsSquare:tap,vsPromote:p=>move(session.promotion,p),
    vsHear:()=>say(Array.from(session.el.querySelectorAll('.vs-seats span, h2, p'),el=>el.textContent).join('. ')),
    vsReady:()=>send('ready'),
    vsCancel:()=>send('cancel'),vsPanel:panel=>control({panel,from:null}),
    vsClose:()=>control({panel:null,promotion:null}),
    vsOffer:kind=>send('offer',{kind}),vsResign:()=>send('resign'),
    vsAccept:()=>send('accept'),vsDecline:()=>send('decline'),
    vsAgain:()=>control({again:true}),vsReturn:()=>control({again:false})
  });
})();
