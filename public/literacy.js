'use strict';
(()=>{
  const canReadAlong=()=>['level','review'].includes(round?.mode);
  function storyLines(s){
    return s.lines.map((line,i)=>{
      const text=esc(line);
      const hear=btn('hearLine:'+i,icon('sound',18)+'<span>'+text+'</span>',
        'read-along',`aria-label="Hear line ${i+1}. ${text}"`);
      return `<p>${canReadAlong()?hear:text}</p>`;
    }).join('');
  }
  function hearLine(i){
    if(!canReadAlong())return;
    root.querySelectorAll('.read-along').forEach((el,n)=>el.classList.toggle('on',n===Number(i)));
    say(round.question.story.lines[i]);
  }
  const words=list=>`<div class="word-strip">${list.map(word=>`<b>${esc(word)}</b>`).join('')}</div>`;
  const drillMenu=group=>{
    const letters=group==='letters';
    page(letters?'Letter lab':'Listen & spell',`
      <p class="desc">${letters?'Try five matches or practice writing with your finger.':'Read the sentence or listen. Tap the missing word.'}</p>
      ${letters?`<div class="actions">${btn('alphabet',icon('edit')+' Trace A–Z','primary')}${btn('alphabet:0','Write 0–9','soft')}</div>`:''}
      <div class="drill-list">${profile.reading.drills.filter(d=>d.group===group).map(d=>
        btn('choose:drill:'+d.id,`<span>${esc(d.title)}<small>${esc(d.skill)}</small></span>${icon('arrowRight',20)}`,'drill-row')).join('')}</div>`,'catalog word-menu');
  };
  function teach(){
    const {mode,level}=selection,story=profile.reading.levels[level-1];
    let title,body;
    if(mode!=='drill'){
      title=story?.skill||'Find the clue';
      body=`${story?words(story.words):''}
        ${level===2?'<p>The s in <b>choose</b> sounds like z.</p>':''}
        <p>Try this line.</p><blockquote>Sam put his hat on the rug.</blockquote>
        <p>Where is the hat?</p><details><summary>Show the clue</summary>“On the rug” tells us where. Point to those words as you read.</details>`;
    }else if(level<=4){
      title='Two ways to write a letter';
      body=`<div class="letter-pairs">${['B','D','P','Q'].map(c=>`<span role="img" aria-label="${c} and lowercase ${c.toLowerCase()}">${letterShape(c)}${letterShape(c.toLowerCase())}</span>`).join('')}</div>
        <p>Follow each line with your finger. For little <b>b</b>, draw the tall line first. For little <b>d</b>, start with a circle.</p>`;
    }else{
      title='Listen for the ending';
      body=`<p>After one short vowel in a one-syllable word, we often double the last <b>f</b>, <b>l</b> or <b>s</b>.</p>
        ${words(['puff','bell','kiss'])}<p>Some words use just one.</p>${words(['if','gas','yes','this','us','bus'])}
        <p>At the end of <b>has</b>, <b>was</b> and <b>is</b>, one s sounds like z.</p>`;
      if(level===9||level===10)body=`<p>Say <b>moon</b>. Hold the oo sound.</p>${words(['food','pool','boot'])}
        <p>Some long oo words end in a silent e. The s in <b>goose</b> sounds like s. The s in <b>choose</b> sounds like z.</p>`;
    }
    page(esc(title),body+`<div class="actions">${btn('start',icon('play',17)+' Give it a try','primary')}</div>`,'literacy-guide','readingBack');
  }
  function openStory(q,onRead){
    const s=q.story;
    const lead=q.guided?'':`<div class="story-lead"><p class="tag">${esc(q.skill)}</p>${words(s.words)}</div>`;
    page(esc(s.title),`${lead}
      <article class="story-page">${storyLines(s)}</article>
      <p class="rule">${canReadAlong()?'Tap a line to hear it.':'Take your time.'} You can look back.</p>
      <button type="button" class="primary" id="read-done">I’ve read it ${icon('arrowRight')}</button>`,'story-first','saveExit');
    $('#read-done').addEventListener('click',onRead,{once:true});
  }
  function practice(q){
    // The sentence match already presents two story lines as answer buttons.
    const open=q.guided&&!q.findLine;
    const extra=q.story?`<details class="reread" ${open?'open':''}><summary>${open?esc(q.story.title):'Read again'}</summary>${storyLines(q.story)}</details>`:
      q.letter?`<div class="letter-target" aria-hidden="true">${letterShape(q.letter)}</div>`:
        `<div class="hear">${btn('hearWord',icon('sound',28)+' Play word','primary big')}<small role="status">Choose the missing word. You can listen too.</small></div>`;
    const prompt=`<h1 class="read-prompt">${esc(q.prompt)}</h1>`;
    const hear=q.story?btn('say',icon('sound',19)+' Hear question','inline-link'):'';
    return `${open?extra+prompt:prompt+extra}
      <div class="choices ${open?'short-answers':q.story?'story-answers':q.letter?'letter-answers':'spell-answers'}">${q.choices.map((c,i)=>
        btn('pickChoice:'+i,q.letter?letterShape(c):esc(c),'soft',q.letter?`aria-label="${c===c.toUpperCase()?'Capital':'Lowercase'} ${c}"`:'')).join('')}</div>
      <div class="help">${hear}${btn('hint',icon('bulb',19)+' Hint','inline-link')}</div><div class="clue" hidden>${esc(q.hint)}</div>`;
  }
  function hearWord(){
    say(round.question.dictation);
  }
  function feedback(q,r){
    window.speechSynthesis?.cancel();
    const clue=$('.clue');
    clue.hidden=true;
    const message=q.story?`<p class="feedback-tip">Story clue · “${esc(q.story.lines[r.evidence])}”</p>`:
      q.letter?`<div class="letter-pairs"><span aria-label="${q.letter} and ${r.answer}">${letterShape(q.letter.toUpperCase())}${letterShape(q.letter.toLowerCase())}</span></div>`:
      `<p class="spell-out">${esc(r.answer.split('').join(' · '))}</p>`;
    if(q.story)$('.reread').open=false;
    $('#feedback').insertAdjacentHTML('beforeend',message+`<div class="actions">${btn('next','Next '+icon('arrowRight',18),'primary')}</div>`);
    $('#feedback').scrollIntoView({block:'nearest'});
  }
  Object.assign(actions,{hearLine,letters:()=>drillMenu('letters'),spelling:()=>drillMenu('spelling'),hearWord,
    readingTeach:teach,readingBack:()=>choose(selection.mode,selection.level,selectionBack)});
  window.literacy={openStory,practice,feedback};
})();
