'use strict';
(() => {
  // Each attempt owns its ticket. A lost reply can be retried safely, even
  // when the next attempt happens to be the same fact or lesson.
  const ticket = () => Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('');
  async function save(area,lesson,clean,ticket) {
    const result = await api('/api/coach',{kid,area,lesson,clean,ticket});
    profile.coach = result.coach;
    applyReward(result);
    return result.points;
  }
  function retry(error,action,back) {
    if (!error.status || error.status >= 500) {
      page('Let’s save your work',`<p>You did it! We need to check that your points were saved.</p>
        <div class="actions">${btn(action,icon('refresh',18)+' Try saving again','primary')}</div>`, '', back);
    }
    throw error;
  }
  function award(points,summary=false) {
    const title = summary ? pointText(points)+' this village' : points ? '+'+pointText(points) : 'Already counted';
    return `<div class="coach-award" role="status"><b>${icon('star',19)}${title}</b>
      <span>You have ${pointText(profile.points)}.</span></div>`;
  }

  function tiles() {
    if (profile.active?.seconds) return '';
    const tile = (act,art,title,tag,cls) => btn(act,art+`<span><b>${title}</b><small>${tag}</small></span>`,'coach-tile '+cls);
    const math = tile('timesOpen',`<i>×</i>`,'Times tables','6 through 12','lights');
    const typing = tile('fingerOpen',icon('keyboard',32),'Finger coach',kid==='fox'?'Letters & numbers':'Find the home keys','hands');
    const reading = tile('tinyOpen',icon('book',32),'Tiny stories','One line at a time','stories');
    return `<div class="coach-tiles">${kid==='fox'?math+typing+dictionaryHunt.link():reading+typing}</div>`;
  }

  function suggestion() {
    if (profile.active?.seconds) return '';
    const offer = (act,art,title,tag) => btn(act,icon(art)+`<span>${title}<small>${tag}</small></span>`+icon('arrowRight',18),'practice-link coach-offer');
    if (subject==='reading') return offer('tinyOpen','book','Start with Tiny stories','One line, then two · Listen and point');
    if (subject==='typing') return kid==='fox'
      ? offer('fingerNumbers','keyboard','Learn the number row','Reach up, then come home')
      : offer('fingerOpen','keyboard','Find F and J','Put each finger on its home key');
    return '';
  }

  function parent(k) {
    if (!k.coach) return '';
    const rows = [];
    function add(title,area,ids,labels) {
      const tried = ids.filter(id=>area[id]);
      const total = tried.reduce((n,id)=>n+area[id].runs,0);
      const clean = tried.reduce((n,id)=>n+area[id].clean,0);
      const retry = tried.filter(id=>area[id].missed===area[id].latest)
        .sort((a,b)=>area[b].latest-area[a].latest).slice(0,4);
      rows.push(`<tr><td>${title}</td><td data-col="Completed">${tried.length} of ${ids.length}</td>
        <td data-col="First try">${total?clean+' of '+total:'—'}</td>
        <td data-col="Revisit">${retry.map(id=>esc(labels[id])).join(', ') || '—'}</td></tr>`);
    }
    if (k.coach.times) {
      const tried = Object.keys(k.coach.times);
      const ids = tables.flatMap(a=>factors.map(b=>a+'x'+b));
      add('Times tables · facts', k.coach.times, ids,
        Object.fromEntries(tried.map(id=>[id,id.replace('x',' × ')])));
    }
    const ids = fingerCoach.ids(k.kid);
    add('Finger coach',k.coach.fingers,ids.filter(id=>!id.startsWith('digits')),fingerCoach.titles);
    if (k.kid==='fox') add('Number row',k.coach.fingers,ids.filter(id=>id.startsWith('digits')),fingerCoach.titles);
    if (k.coach.stories) add('Tiny stories',k.coach.stories,Object.keys(tinyReading.titles),tinyReading.titles);
    return `<article class="p-box coach-report"><h2>Extra practice</h2>
      <p>${k.coach.times ? 'Each solved fact earns 1 point. ' : ''}Each completed Finger coach lesson earns 5 points, including replays.</p>
      <p>Completed counts different lessons or facts. First try counts runs without mistakes or hints, including replays. Listening is always OK.</p>
      <table><thead><tr><th>Activity</th><th>Completed</th><th>First try</th><th>Revisit</th></tr></thead><tbody>${rows.join('')}</tbody></table>
      ${k.coach.fingers.products ? `<p>Type my answers · ${k.coach.fingers.products.clean} of ${k.coach.fingers.products.runs} sets with no wrong keys</p>` : ''}
      <p>Finger coach checks the key and the finger choice on screen. Watch one reach to check which finger actually moves.</p></article>`;
  }
  window.coach = {ticket,save,retry,award,tiles,suggestion,parent};
  const tables = [6,7,8,9,10,11,12];
  const factors = [2,3,4,5,...tables];
})();
