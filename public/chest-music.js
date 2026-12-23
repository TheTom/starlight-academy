'use strict';

// The lid, title and medals share one audio clock. Leave the app's other
// sounds alone when the player skips, mutes or leaves the celebration.
window.chestMusic = function(ctx, medalCount=0){
  const mix=ctx.createGain(), master=ctx.createGain();
  const sources=new Set();
  mix.connect(master);
  master.connect(ctx.destination);
  const noise=ctx.createBuffer(1,ctx.sampleRate,ctx.sampleRate);
  const samples=noise.getChannelData(0);
  for(let i=0;i<samples.length;i++)samples[i]=2*Math.random()-1;

  // A small, snowy hall. Different reflections in each ear give the chimes
  // space without needing a recorded impulse response or a network request.
  const hall=ctx.createConvolver(), room=ctx.createBuffer(2,ctx.sampleRate,ctx.sampleRate);
  for(let ch=0;ch<2;ch++){
    const data=room.getChannelData(ch);
    for(let i=Math.round(.023*ctx.sampleRate);i<data.length;i++){
      data[i]=(Math.random()*2-1)*Math.exp(-6*i/ctx.sampleRate);
    }
  }
  hall.buffer=room;
  mix.connect(hall).connect(master);

  const brass=ctx.createPeriodicWave(new Float32Array(7),new Float32Array([0,1,.44,.3,.17,.08,.04]));
  const zero=ctx.currentTime;
  function play(source,node,at,length,level,attack,pan){
    const t=zero+at, envelope=ctx.createGain();
    envelope.gain.setValueAtTime(0,t);
    envelope.gain.linearRampToValueAtTime(level,t+attack);
    envelope.gain.exponentialRampToValueAtTime(level*.001,t+length);
    node.connect(envelope);
    if(pan && ctx.createStereoPanner){
      const stereo=ctx.createStereoPanner();
      stereo.pan.value=pan;
      envelope.connect(stereo).connect(mix);
    }else envelope.connect(mix);
    sources.add(source);
    source.onended=()=>{
      sources.delete(source);
      if(!sources.size)master.disconnect();
    };
    source.start(t);
    source.stop(t+length);
  }
  function tone(at,hz,level,length,pan=0,attack=.008,type='sine',end=hz){
    const voice=ctx.createOscillator();
    if(type===brass)voice.setPeriodicWave(brass);
    else voice.type=type;
    voice.frequency.setValueAtTime(hz,zero+at);
    if(end!==hz)voice.frequency.exponentialRampToValueAtTime(end,zero+at+length*.48);
    play(voice,voice,at,length,level,attack,pan);
  }
  function air(at,from,to,level,length,attack,pan=0){
    const source=ctx.createBufferSource(), filter=ctx.createBiquadFilter();
    source.buffer=noise;
    filter.type='bandpass';
    filter.Q.value=.8;
    filter.frequency.setValueAtTime(from,zero+at);
    filter.frequency.exponentialRampToValueAtTime(to,zero+at+length);
    source.connect(filter);
    play(source,filter,at,length,level,attack,pan);
  }
  function chime(at,hz,level,pan=0){
    tone(at,hz,level,1.22,pan);
    tone(at,hz*2.01,level*.32,.52,-pan,.004);
  }
  function drum(at,level){
    tone(at,172,level,.58,0,.009,'triangle',58);
    air(at,730,175,level*1.3,.36,.008);
  }

  // Falling through the air, then the weight of wood settling into snow.
  air(0,2350,195,.057,.55,.33);
  drum(.42,.065);
  tone(.44,337,.024,.24,-.35,.004,'triangle',197);
  air(.55,2400,480,.042,.14,.003,.3);

  // Each lock has a double click and a rising clear note.
  [.96,1.42,1.81].forEach((at,i)=>{
    const pan=[-.49,.49,0][i];
    air(at,3200,710,.052,.111,.003,pan);
    air(at+.064,3800,1600,.032,.081,.002,pan);
    tone(at,292,.035,.25,pan,.006,'triangle',110);
    chime(at+.042,[440,587.33,739.99][i],.032,pan);
  });
  tone(.69,146.83,.021,1.54,0,1.31,'triangle');
  air(1.34,195,3150,.068,.89,.78);
  chime(1.974,880,.022,-.36);
  chime(2.057,1174.66,.015,.44);

  // Brief breath, lid release, then a G – A – D fanfare under the title.
  drum(2.35,.088);
  air(2.35,4120,225,.097,.93,.037);
  air(2.62,330,2920,.047,.63,.48);
  function chord(at,notes,length){
    notes.forEach((hz,i)=>tone(at+i*.006,hz,i===0 ? .035:.021,length,[0,-.42,.42,-.22,.22][i],.055,brass));
  }
  chord(2.35,[98,196,246.94,293.66,493.88],.88);
  chord(2.77,[110,220,277.18,329.63,554.37],.84);
  chord(3.18,[146.83,220,293.66,369.99,587.33],1.65);
  [493.88,587.33,783.99,987.77,880,1108.73,1318.51,1760].forEach((hz,i)=>{
    chime(2.38+i*.102,hz,.019,i%2 ? .64:-.64);
  });
  drum(3.18,.053);
  chime(3.18,1174.66,.032);
  chime(3.39,1760,.012,-.45);
  chime(3.55,2349.32,.009,.45);

  [4.10,4.85].slice(0,medalCount).forEach((at,i)=>{
    const hz=i?1174.66:880;
    air(at,1840,470,.042,.32,.008);
    tone(at,hz/2,.022,.95,0,.024,brass);
    chime(at,hz,.032);
    chime(at+.096,hz*1.5,.021,-.51);
    chime(at+.19,hz*2,.013,.51);
  });

  return function stop(){
    const now=ctx.currentTime;
    master.gain.setValueAtTime(master.gain.value,now);
    master.gain.linearRampToValueAtTime(0,now+.018);
    for(const src of sources)src.stop(now+.02);
  };
};
