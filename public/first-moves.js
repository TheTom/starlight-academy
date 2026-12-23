'use strict';
(()=>{
  // Short, fixed demonstrations. Only moves on the separate, fresh boards
  // from the server count towards completing a lesson.
  const lessons={
    rook:{title:'The rook',look:'It looks like a tower.',from:'c1',board:{c1:'R',c4:'p'},demo:'c4',
      cue:'The rook slides up, down or sideways.',result:'It lands on the pawn and takes it.'},
    bishop:{title:'The bishop',look:'Find the little cut in its hat.',from:'c2',board:{c2:'B',e4:'p'},demo:'e4',
      cue:'The bishop slides on a slant.',result:'It stays on one color all the way.'},
    queen:{title:'The queen',look:'Look for the crown with three gold tips.',from:'a1',board:{a1:'Q',d4:'p'},demo:'d4',
      cue:'The queen slides straight or on a slant.',result:'She can move like a rook or a bishop.'},
    king:{title:'The king',look:'Find the cross on top.',from:'c3',board:{c3:'K',d3:'p'},demo:'d3',
      cue:'The king takes one safe step.',result:'Just one square. He can step any way.'},
    knight:{title:'The knight',look:'It looks like a horse.',from:'b1',board:{b1:'N',c3:'p'},demo:'c3',
      cue:'The knight jumps in an L.',result:'Two up, then one across. That’s an L!'},
    pawn:{title:'The pawn',look:'Look for a round head.',from:'c2',board:{c2:'P'},demo:'c3',
      cue:'Our pawn walks up the board.',result:'One step forward into an empty square.'},
    capture:{title:'Pawn capture',look:'Find the pawn again.',from:'a3',board:{a3:'P',a4:'p',b4:'p'},demo:'b4',
      cue:'A pawn takes one step on a slant to capture.',result:'It took the side pawn. The one ahead blocks it.'},
    escape:{title:'Save the king',look:'Find the king with the cross.',from:'c2',board:{c2:'K',c5:'r',e5:'k'},demo:'d2',
      cue:'Check! The rook can reach our king.',result:'One step out of the rook’s line. Safe!'},
    mate:{title:'Checkmate',look:'Find the queen with the gold crown.',from:'b5',board:{b5:'Q',c2:'K',a2:'k'},demo:'b2',
      cue:'Trap the black king with your queen.',result:'Our king guards the queen. Black has no escape. Checkmate!'}
  };
  const ids=Object.keys(lessons);
  const code=l=>l.board[l.from];
  const name=l=>chess.pieceName(code(l)).toLowerCase();
  const piece=id=>chessPiece(code(lessons[id]));
  const saved=()=>profile.chess.firstMoves;

  function home(state){
    const count=state.done.length, next=ids[count];
    const id=state.current?.lesson || next || ids[0];
    const heading=state.current?'Keep going':next?'Start':'Replay';
    return `<div class="board-head">
        <div class="ch-emblem">${piece(id)}</div>
        <div><p class="tag">First moves</p><h2>${lessons[id].title}</h2>
        <p>${state.streak?'One more move!':'Watch and try'}</p></div>
        ${btn('fmStart:'+id,icon('play',19)+heading,'primary big')}
      </div>
      <div class="fm-progress"><div><b>${count} of ${ids.length} done</b>${meter(count/ids.length)}</div>
      ${btn('fmMap',icon('map',20)+' My moves','lesson-link')}</div>`;
  }
  function map(){
    const count=saved().done.length;
    page('First moves','<div class="fm-map">'+ids.map((id,i)=>
      btn('fmStart:'+id,piece(id)+lessons[id].title+(i<count?icon('check',19):i>count?icon('lock',16):icon('play',16)),
        i<count?'finished':i===count?'available':'',i>count?'disabled':'' )).join('')+'</div>');
  }
  function report(state){
    const next=state.current?.lesson || ids[state.done.length];
    return `<p><b>First moves · ${state.done.length} of ${ids.length} done</b><br>
      ${next?lessons[next].title+' · '+state.streak+' of 2 solo moves':'All nine lessons complete'}</p>`;
  }

  let lesson, stage, example, selected, voiceLine;
  function speak(line){
    voiceLine=line;
    if(sound && window.speechSynthesis?.getVoices().some(v=>v.localService && /^en[-_]/i.test(v.lang)))say(line);
  }
  const listen=()=>btn('fmListen',icon('sound',19)+' Listen','inline-link');
  function hint(text){
    $('.fm-hint').textContent=text;
    speak(text);
  }
  async function request(action,square){
    const result=await api('/api/first-moves',{kid,action,lesson,id:saved().current?.id,square});
    profile.chess.firstMoves=result.firstMoves;
    return result;
  }
  async function start(id){
    lesson=id;
    await request('start');
    if(saved().streak)return solo();
    const intro=lessons[id], want=code(intro);
    const others=[...'RBQKNP'].filter(p=>p!==want);
    const take=()=>others.splice(Math.floor(Math.random()*others.length),1)[0];
    const choices=[take(),take()];
    choices.splice(Math.floor(Math.random()*3),0,want);
    const line='Tap the '+name(intro)+'.';
    page('Meet the '+name(intro),`<div class="fm-hero">${piece(id)}</div>
      <p class="fm-hint" aria-live="polite">${intro.look}</p>
      <h2>${line}</h2>
      <div class="fm-find">${choices.map(p=>btn('fmFind:'+p,chessPiece(p),'','aria-label="'+chess.pieceName(p)+'"')).join('')}</div>
      ${listen()}`,'fm-intro');
    speak('This is the '+name(intro)+'. '+intro.look+' '+line);
  }
  function find(p){
    const intro=lessons[lesson];
    if(p!==code(intro))return hint('That’s a '+chess.pieceName(p).toLowerCase()+'. '+intro.look);
    bell([659,784]);
    teach(intro);
  }

  function teach(board,feedback='',miss=''){
    example=board;
    draw('watch',feedback,miss);
  }
  function solo(){
    example=saved().current;
    draw('solo');
  }
  function draw(phase,feedback='',miss=''){
    stage=phase;
    selected=false;
    const watching=phase==='watch', alone=phase==='solo';
    const title=watching?'Watch':alone?'On your own':'Your turn';
    const line=watching?'Tap the '+name(example)+' to watch.':'Tap the '+name(example)+'.';
    const message=feedback || (alone?example.prompt:example.cue);
    const help=alone?btn('fmHelp',icon('bulb',18)+' Show me','inline-link'):
      watching?'':btn('fmReplay',icon('refresh',18)+' Watch again','inline-link');
    const count=alone?' · '+(saved().streak+1)+' of 2':'';
    render(title+count,message,line,help);
    putBoard({from:alone?null:example.from,action:'fmTap',all:true});
    if(miss)markMiss(miss);
  }
  function render(title,message,line,tools,buttons=''){
    page(lessons[lesson].title,`<div class="fm-body">
      <div class="fm-coach">
        <p class="tag">${title}</p>
        <h2>${esc(message)}</h2>
        <p class="fm-hint" aria-live="polite">${esc(line)}</p>
      </div>
      <div id="fm-board"></div>
      <div class="fm-tools">
        ${buttons?'<div class="actions">'+buttons+'</div>':''}
        <div class="ch-tools">${listen()}${tools}</div>
      </div>
    </div>`,'fm-lesson');
    speak(message+' '+line);
  }
  function putBoard(opts,pieces=example.board){
    $('#fm-board').innerHTML=chess.board(pieces,{small:true,...opts});
  }
  function markMiss(square){
    const el=$('#fm-board [data-square="'+square+'"]');
    el.classList.add('fm-miss');
    el.insertAdjacentHTML('beforeend',icon('close',18));
  }
  function finishMove(to,message,won=false){
    const {board,from}=example, pieces={...board,[to]:board[from]};
    delete pieces[from];
    const watching=stage==='watch', copying=stage==='copy';
    const target=watching?'fmCopy':won?'hub':'fmSolo';
    const label=watching?'My turn':won?'All done':copying?'Try on my own':'One more';
    const next=ids[ids.indexOf(lesson)+1];
    const extra=watching||copying?btn('fmReplay',icon('refresh',18)+' Watch again','inline-link'):
      won && next?btn('fmStart:'+next,'Next · '+lessons[next].title,'inline-link'):'';
    const explain={escape:'How did you save your king?',mate:'Why can’t the king get away?',capture:'How does a pawn take a piece?'};
    const line=won?(explain[lesson]||'Show someone how the '+name(example)+' moves!'):watching?'Now you try.':'';
    render(watching?'Watch':copying?'You did it!':won?'Two solo moves!':'One solo move!',message,line,extra,
      btn(target,icon(won?'check':'play',18)+label,'primary'));
    putBoard({from,path:to,answer:to},pieces);
    const slide=chess.glide($('#fm-board'),from,to,watching);
    if(slide && watching)slide.playbackRate=.7;
    if(slide && board[to]){
      // Keep the other piece in place until the moving piece actually lands.
      const target=$('#fm-board [data-square="'+to+'"]');
      target.insertAdjacentHTML('afterbegin',chessPiece(board[to]));
      const pawn=target.firstElementChild;
      slide.onfinish=slide.oncancel=()=>pawn.remove();
    }
    if(!watching)bell(won?[523,659,784,1047]:[659,784]);
  }
  async function tap(square){
    const {from,demo}=example;
    if(!selected){
      if(square!==from)return hint('First tap the white '+name(example)+'.');
      if(stage==='watch')return finishMove(demo,example.result||example.cue);
      selected=true;
      const copy=stage==='copy';
      putBoard({from,action:'fmTap',all:true,targets:copy?[demo]:[],path:copy?demo:null});
      if(copy)hint('Tap the blue ring.');
      else {
        $('.fm-hint').textContent=Object.values(example.board).includes('p')?'Tap a black pawn.':'Tap a square.';
        speak(example.prompt);
      }
      return;
    }
    if(square===from)return hint(stage==='copy'?'Now tap the blue ring.':example.prompt);
    if(stage==='copy'){
      if(square!==demo)return hint('Follow the dots to the blue ring.');
      return finishMove(square,example.result||example.cue);
    }
    const result=await request('try',square);
    if(result.correct){
      finishMove(square,result.feedback,result.finished);
      if(result.questCompleted)root.querySelector('.fm-tools').insertAdjacentHTML('afterbegin',dailyQuests.won(result));
      return;
    }
    // The server has already changed the independent board. Teach on the
    // missed one first so the child can see, then redo, that exact move.
    teach(example,result.feedback,square);
  }
  Object.assign(actions,{
    fmStart:start,fmMap:map,fmFind:find,fmTap:tap,fmReplay:()=>teach(example),
    fmCopy:()=>draw('copy'),fmSolo:solo,fmListen:()=>say(voiceLine),
    fmHelp:async()=>{await request('help');teach(example);}
  });
  window.firstMoves={home,report,next:()=>start(saved().current?.lesson||ids[saved().done.length]||ids[0])};
})();
