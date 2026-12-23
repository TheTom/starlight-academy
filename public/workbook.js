'use strict';
// The picture workbook uses the same saved questions and scoring as regular math.
const workbook=(()=>{
  const pictures=['butterfly','truck','egg','frog','cube','caterpillar','crab','apple','chick','dot','cube'];
  function menu(){
    const drills=profile.math.drills;
    const groups=[['Picture addition',[10,11]],['Compare numbers',[1,2,3,4]],
      ['Count to 20',[5,6]],['Parts and totals',[8,7,9]]];
    page('Picture workbook',`<p class="desc">Pick a picture. Learn together or jump in.</p>${groups.map(([name,ids])=>
      `<h2 class="group-name">${name}</h2><div class="drill-list">${ids.map(n=>{
        const d=drills[n-1];
        const picture=pictures[n-1]==='dot'?dotCard(5):pictureIcon(pictures[n-1]);
        return btn('choose:drill:'+n,picture+`<span>${esc(d.title)}<small>${esc(d.skill)}</small></span>`+icon('arrowRight',18),'drill-row');
      }).join('')}</div>`).join('')}`,'catalog wb-menu');
  }
  function group(item,n,mode='',offset=0){
    const tokens=Array.from({length:n},(_,i)=>{
      const cross=mode==='cross', numbered=mode==='count';
      const cut=mode==='demo'&&i===n-1;
      const picture=pictureIcon(item)+(cut?'<i class="wb-cut"></i>':'');
      return cross||numbered ? btn('wbMark:'+mode+':'+(offset+i),picture,'wb-token',
        `aria-label="${cross?'Cross out':'Count'} ${item} ${i+1}" aria-pressed="false"`)
        : `<span class="wb-token">${picture}</span>`;
    }).join('');
    return `<span class="wb-group" style="--columns:${Math.min(5,n)}" role="group" aria-label="${n} ${item} pictures">${tokens}</span>`;
  }
  function trail(missing){
    const cells=Array.from({length:4},(_,row)=>{
      const segment=Array.from({length:5},(_,col)=>{
        const n=row*5+col+1;
        return `<b class="wb-step${n===missing?' gap':''}">${n===missing?'?':n}</b>`;
      }).join('');
      return '<div>'+segment+'</div>';
    }).join('');
    return '<div class="wb-trail">'+pictureIcon('caterpillar')+cells+'</div>';
  }
  // Read the nine places across each row. Even zero gets a full-sized card.
  const dots=['','5','19','159','1379','13579','134679','1345679','12346789','123456789'];
  function dotCard(n,live=false,offset=0){
    const cells=Array.from({length:9},(_,i)=>{
      const index=dots[n].indexOf(String(i+1));
      if(index<0)return '<span></span>';
      return live?btn('wbMark:count:'+(offset+index),'','wb-token wb-pip',
        `aria-label="Count dot ${index+1}" aria-pressed="false"`):'<span class="wb-token wb-pip"></span>';
    }).join('');
    const label=n===0?'Empty card':n===1?'One dot':n+' dots';
    return `<span class="wb-dot-card" role="group" aria-label="${label}">${cells}</span>`;
  }
  function sumPicture(v,live){
    const {a,b}=v;
    const total=`<b class="wb-answer wb-join" aria-live="polite">${v.solved?a+b:''}</b>`;
    if(v.page===10){
      return `<div class="wb-cards">${dotCard(a,live)}${dotCard(b,live,a)}</div>
        <div class="wb-sum"><b class="wb-join">${a}</b> + <b class="wb-join">${b}</b> = ${total}</div>`;
    }
    const row=(amount,second)=>group('cube',amount,live?'count':'',second?a:0)+
      `<span class="wb-join wb-arrow">${icon('arrowRight',32)}</span>
       <b class="wb-join wb-term">${second?'<span>+</span>':''}${amount}</b>`;
    return `<div class="wb-stack">${row(a,false)}${row(b,true)}
      <div class="wb-line">${total}</div></div>`;
  }
  function scene(v,live=false,choices=[]){
    const {a,b,item}=v, mode=live?'count':'';
    let art;
    switch(v.page){
      case 1: case 4:{
        const option=v.other||item;
        const reference=v.page===1?`<div class="wb-ref">${group(item,a,mode)}</div>`:'';
        const groups=choices.map((n,i)=>live?
          btn('answer:'+n,group(option,Number(n)),'soft',`aria-label="Group ${i+1}, ${n} pictures"`):
          `<div>${group(option,Number(n))}</div>`).join('');
        art=reference+`<div class="wb-pairs${live?' choices':''}">${groups}</div>`;
        break;
      }
      case 2:
        art=group(item,a,live?'cross':'demo')+(live?'<small>Tap one picture to cross it out.</small>':'');
        break;
      case 3:
        art=`<div class="wb-before"><b class="wb-step">?</b>${icon('arrowLeft',28)}<b class="wb-step">${a}</b></div>`;
        break;
      case 5:{
        const pair=group('cube',10,mode)+group('cube',a-10,mode,10);
        const place=(name,value)=>live?btn('wbPlace:'+name+':'+value,name+'<b>?</b>','',
          `aria-label="Show ${name}"`):`<span>${name}<b>${value}</b></span>`;
        art=`<div class="wb-blocks">${pair}</div>`+
          `<div class="wb-places wb-join">${place('Tens',Math.floor(a/10))}${place('Ones',a%10)}</div>`+
          (live?'<small>Tap a ? to check your count.</small>':'');
        break;
      }
      case 6: art=trail(a);break;
      case 7:
        art=`<div class="wb-add">${group(item,a,mode)}<b>+</b>${group(item,b,mode,a)}</div>`;
        break;
      case 8:
        art=`<div class="wb-parts">${group(item,10,mode)}${group(item,b,mode,10)}
          <b>10</b><b>${v.missing==='part'?'?':b}</b>
          <svg viewBox="0 0 30 80" aria-hidden="true"><path d="M0 0 L30 40 L0 80" fill="none" stroke="currentColor" stroke-width="3"/></svg>
          <b class="wb-join">${v.missing==='part'?10+b:'?'}</b></div>`;
        break;
      case 10: case 11:
        art=sumPicture(v,live);
        if(live&&a+b>0)art+=`<small>Tap each ${v.page===10?'dot':'cube'} as you count.</small>`;
        break;
    }
    return `<div class="wb-scene wb-page-${v.page}">${art}</div>`;
  }
  function practice(q){
    const pairs=[1,4].includes(q.visual.page);
    const buttons=pairs?'':`<div class="choices">${q.choices.map(n=>btn('answer:'+n,n,'soft')).join('')}</div>`;
    return `<h1 class="story">${esc(q.prompt)}</h1>${scene(q.visual,true,q.choices)}${buttons}
      <div class="help">${btn('hint',icon('bulb',19)+' Hint','inline-link')}${btn('say',icon('sound',19)+' Listen','inline-link')}</div>
      <div class="clue" hidden>${esc(q.hint)}</div>`;
  }
  actions.wbPlace=(name,value)=>{
    const cell=$('[data-go="wbPlace:'+name+':'+value+'"]');
    cell.querySelector('b').textContent=value;
    cell.setAttribute('aria-label',name+' '+value);
  };
  actions.wbMark=(mode,i)=>{
    const node=$('[data-go="wbMark:'+mode+':'+i+'"]');
    const next=node.getAttribute('aria-pressed')!=='true';
    if(mode==='cross'){
      root.querySelectorAll('.wb-cut').forEach(x=>x.remove());
      root.querySelectorAll('.wb-token').forEach(x=>x.setAttribute('aria-pressed','false'));
      if(next)node.insertAdjacentHTML('beforeend','<i class="wb-cut"></i>');
    }
    node.setAttribute('aria-pressed',String(next));
  };
  function additionLesson(drill){
    const page=drill.id;
    const show=(a,b,text)=>({text,model:scene({page,a,b,solved:true}),next:'Next'});
    const ask=(a,b,text,choices,why)=>({text,model:scene({page,a,b},true),choices,answer:a+b,why});
    const pages=page===10?[
      show(9,1,'Three rows of three make nine dots. Count one more on the next card. Nine plus one makes ten.'),
      show(8,0,'An empty card means zero. Eight dots plus no more dots is still eight.'),
      ask(5,6,'Count five dots, then keep counting on the next card. How many dots in all?',
        [10,11,12],'Five and five make ten. One more makes eleven.')
    ]:[
      show(3,4,'Follow the arrows. Three cubes go on the top row. Four go on the next row. Write seven below the line.'),
      show(10,5,'Two rows of five cubes make ten. Line up the five under the zero. Ten plus five makes fifteen.'),
      ask(6,3,'The top group has six cubes. Count on for each cube below. What goes under the line?',
        [9,8,10],'Start at six. Count seven, eight, nine. Six plus three makes nine.')
    ];
    return {title:drill.title,badge:'+',pages,drill:page};
  }
  function lessons(){
    const examples=[
      ['Start with five butterflies. One fewer means one step back. Five, then four.',
        {a:5,item:'butterfly',other:'caterpillar'},[4,6],'How many caterpillars are in the smaller group?',4,'Four is one fewer than five.'],
      ['Count four planes. Cross one out. That plane flew away.',
        {a:4,item:'plane'},null,'How many planes are left?',3,'Three planes are left. Four take away one is three.'],
      ['Count up to eight. The number just before eight is one less.',
        {a:8},null,'What is one less than eight?',7,'Count back one step from eight to seven.'],
      ['Match one frog in the first group with one frog in the second group. Look for extras.',
        {a:5,b:8,item:'frog'},[5,8],'Which number is greater?',8,'Eight is greater than five. The second group has three more.'],
      ['Two rows of five make one ten. The second box holds six more.',
        {a:16},null,'What number is one ten and six ones?',16,'Ten and six make sixteen.'],
      ['Start at one. Follow the caterpillar from side to side. Keep counting up at each turn.',
        {a:12},null,'Which number comes between eleven and thirteen?',12,'Eleven, twelve, thirteen.'],
      ['Count two crabs, then three more. The plus sign joins the two groups.',
        {a:2,b:3,item:'crab'},null,'How many crabs in all?',5,'Two plus three equals five.'],
      ['Ten apples make one part. Two more make the other part. Follow the lines to the whole.',
        {a:10,b:2,item:'apple',missing:'whole'},null,'What is the whole?',12,'Ten and two make twelve.']
    ];
    const cards={};
    for(const d of profile.math.drills){
      const n=d.id;
      if(n===10||n===11){
        cards['workbook'+n]=additionLesson(d);
        continue;
      }
      const [text,v,counts,check,answer,why]=examples[n===9?7:n-1];
      const model=scene({...v,page:n===9?8:n},false,counts);
      const choices=counts||[answer-1,answer,answer+1];
      const pages=[{text,model,next:'Next'},{text:check,model,choices,answer,why}];
      if(n===9)pages.unshift({text:'Each picture has a different puzzle. Here the missing number is five. Now try a number bond.',model:scene({page:6,a:5}),next:'Next'});
      cards['workbook'+n]={title:d.title,badge:'★',pages,drill:n};
    }
    return cards;
  }
  return {menu,practice,lessons};
})();
