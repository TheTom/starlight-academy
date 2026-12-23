'use strict';
(()=>{
  const url='/api/chess-finish';
  const hear=()=>btn('finishHear',icon('sound',18)+' Listen','inline-link');
  const matchButton=()=>btn('vsOpen:review',matchup()+' '+icon('arrowRight',18),'primary');
  const progress=()=>profile.chess.finishing;
  let session;

  chess.finishLink=()=>{
    const p=progress();
    const label=p.done?'Replay · Checkmate and stalemate':
      p.solved+' of '+p.total+' solved · Before your next match';
    return btn('finishOpen',chessPiece('Q')+'<span>Finishing review<small>'+label+'</small></span>'+
      icon(p.done?'check':'arrowRight',20),'practice-link finish-link');
  };
  chess.finishGate=done=>{
    const complete=done[kid], friend=names[kid==='fox'?'bear':'fox'];
    const row=id=>`<div>${icon(done[id]?'check':'book',20)}${names[id]} · ${done[id]?'Done':'To do'}</div>`;
    return `<div class="finish-gate" aria-live="polite">
      <h2>Finishing review</h2>
      <p>${complete?'You finished! When '+friend+' finishes too, you can both tap Ready.':
        'Before your next game, each of you needs to solve four chess puzzles on your own screen.'}</p>
      <div class="finish-pair">${row('fox')}${row('bear')}</div>
      <p class="vs-rule">Practice checkmate and avoid stalemate. Your score and points stay the same.</p>
      <div class="actions">${btn('finishOpen:match',complete?'Practice again':progress().solved?'Continue review':'Start review',
        complete?'soft':'primary')}${btn('vsHear',icon('sound',18)+' Listen','inline-link')}</div>
    </div>`;
  };

  function listen(){
    const text=Array.from(session.el.querySelectorAll('[data-speak]'),el=>el.textContent).join('. ');
    say(text);
  }
  function coach(){
    if(kid==='bear'&&sound&&window.speechSynthesis?.getVoices().some(v=>v.localService&&/^en[-_]/i.test(v.lang)))listen();
  }
  // The two diagrams show the same three-by-three corner. Only the queen
  // changes squares. In both, the black king has no legal move.
  function example(mate){
    const pieces={h8:'k',f6:'K',[mate?'g7':'g6']:'Q'};
    const corner=['f8','g8','h8','f7','g7','h7','f6','g6','h6'];
    return `<div class="finish-example">
      <div class="finish-corner" role="img" aria-label="White king on f6, white queen on ${mate?'g7':'g6'}, black king on h8">
        ${corner.map(s=>'<i class="'+(s==='h8'?(mate?'danger':'safe'):'')+'">'+(pieces[s]?chessPiece(pieces[s]):'')+'</i>').join('')}
      </div>
      <h2 data-speak>${mate?'Checkmate':'Stalemate'}</h2>
      <p data-speak>${mate?'The queen attacks the king. White wins!':'The king is safe. It’s a draw.'}</p></div>`;
  }
  function intro(){
    session.el.innerHTML=`<div class="finish-intro"><p data-speak>Black must move. In both corners the king has no way out.</p>
      <div class="finish-compare">${example(true)}${example(false)}</div>
      <p class="vs-rule" data-speak>Try four puzzles. The last one comes from a game you played!</p>
      <div class="actions">${hear()}${btn('finishNext','Try it '+icon('arrowRight',18),'primary')}</div></div>`;
    coach();
  }
  async function open(from){
    const [state,{Chess}]=await Promise.all([api(url+'?kid='+kid),import('./vendor/chess.js')]);
    page('Finishing review','<div id="finish-review"></div>','ch-wide finish-page',from==='match'?'vsOpen:review':'hub');
    session={state,Chess,el:$('#finish-review')};
    if(state.index===0)intro();
    else next();
  }

  // Use the same rules as the playing board to show the opposing king's
  // actual replies after each try, including captures of unguarded pieces.
  function reply(pieces,black){
    const game=new session.Chess();
    game.clear();
    for(const [square,p] of Object.entries(pieces)){
      game.put({type:p.toLowerCase(),color:p===p.toUpperCase()?'w':'b'},square);
    }
    game.setTurn(black?'w':'b');
    const king=Object.keys(pieces).find(square=>pieces[square]===(black?'K':'k'));
    const exits=game.moves({square:king,verbose:true}).map(m=>m.to);
    return {exits,check:game.isCheck()?king:null};
  }
  function draw(to=null,result=null){
    const {state,el,showHint}=session, q=state.challenge;
    const {origin,targets}=q, pieces={...q.pieces}, mover=pieces[origin];
    const flipped=chess.side(mover)==='Black';
    const opts={flipped};
    let copy, controls, exits=[];
    if(!result){
      opts.selected=origin;
      opts.targets=targets;
      opts.routes=chess.routes(targets.map(dest=>({from:origin,to:dest})));
      opts.action='finishMove';
      copy=`<p data-speak>${esc(q.prompt)}</p>
        <p class="finish-cue" data-speak>Tap a blue ring to move the ${chess.pieceName(mover).toLowerCase()}.</p>
        ${showHint?'<p class="finish-hint" data-speak>'+esc(q.hint)+'</p>':''}`;
      controls=btn('finishHint',icon('bulb',17)+(showHint?' Hide hint':' Hint'),'soft');
    }else{
      pieces[to]=mover;
      delete pieces[origin];
      opts.last=[origin,to];
      const replies=reply(pieces,flipped);
      opts.check=replies.check;
      exits=replies.exits;
      const final=result.correct&&!result.challenge;
      const heading=final?'Review complete!':result.correct?'You got it!':'Try another move';
      const moves=exits.length?'<small class="finish-key" data-speak>Green rings show where the king can go.</small>':'';
      copy=`<div class="finish-feedback ${result.correct?'solved':''}" role="status">
        <b data-speak>${heading}</b><p data-speak>${esc(result.explanation)}</p></div>${moves}
        ${final&&!state.done?winter.won({newMedals:[4]}):''}`;
      controls=final?matchButton():btn(result.correct?'finishNext':'finishRetry',
        result.correct?'Next puzzle '+icon('arrowRight',17):icon('refresh',17)+' Try again','primary');
    }
    const solved=state.index+(result?.correct?1:0);
    el.innerHTML=`<div class="finish-meter"><b>${names[kid]} · ${solved} of ${state.total} solved</b>
      ${meter(solved/state.total)}</div><div class="ch-two">
      ${chess.board(pieces,opts)}
      <div class="ch-copy">
        <span class="finish-source" data-speak>${q.source?'Your '+esc(q.source).toLowerCase():'Puzzle '+(state.index+1)}</span>
        <h2 data-speak>${esc(q.title)}</h2>
        ${copy}
        <div class="actions">${hear()}${controls}</div>
      </div></div>`;
    for(const sq of exits){
      const cell=el.querySelector('[data-square="'+sq+'"]');
      cell.classList.add('finish-exit');
      cell.setAttribute('aria-label',cell.getAttribute('aria-label')+', safe for the king');
    }
    if(to)chess.glide(el,origin,to);
    coach();
  }
  async function move(to){
    const s=session;
    const result=await api(url,{kid,index:s.state.index,to});
    const p=progress();
    p.solved=result.done?result.total:result.index;
    p.done=result.done;
    s.result=result;
    draw(to,result);
  }
  function next(){
    if(session.result?.correct)session.state=session.result;
    session.showHint=false;
    session.result=null;
    draw();
  }
  Object.assign(actions,{
    finishOpen:open,finishMove:move,finishHear:listen,finishNext:next,
    finishRetry:()=>{session.result=null;session.showHint=true;draw();},
    finishHint:()=>{session.showHint=!session.showHint;draw();}
  });
})();
