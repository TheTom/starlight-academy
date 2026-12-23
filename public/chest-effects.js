'use strict';
(()=>{
  const {PI,cos,sin,abs,min,max,exp}=Math;
  const clamp=x=>max(0,min(1,x));
  const mix=(a,b,t)=>a+(b-a)*t;
  const ease=t=>t*t*(3-2*t);
  const ramp=(t,start,length)=>clamp((t-start)/length);
  const colors=['#fffdf5','#ffdf72','#ffb534','#baffff','#fff1ad'];
  const knocks=[.96,1.42,1.81];
  const seeds=Array.from({length:155},()=>[Math.random(),Math.random(),Math.random(),Math.random()]);
  function glow(g,x,y,w,h,color,amount){
    if(amount<=0||w<=0||h<=0)return;
    g.save();g.translate(x,y);g.scale(w,h);g.globalAlpha*=min(1,amount);
    const fill=g.createRadialGradient(0,0,0,0,0,1);
    fill.addColorStop(0,color);fill.addColorStop(1,color+'00');
    g.fillStyle=fill;g.fillRect(-1,-1,2,2);g.restore();
  }
  function spark(g,x,y,r,color,alpha){
    if(r<.1||alpha<=0)return;
    g.save();g.translate(x,y);g.globalAlpha*=min(1,alpha);g.fillStyle=color;
    g.beginPath();g.moveTo(0,-r);g.lineTo(.19*r,-.2*r);g.lineTo(.83*r,0);
    g.lineTo(.19*r,.2*r);g.lineTo(0,r);g.lineTo(-.19*r,.2*r);
    g.lineTo(-.83*r,0);g.lineTo(-.19*r,-.2*r);g.fill();g.restore();
  }
  function halo(g,x,y,size,t,power){
    if(power<=0)return;
    g.save();g.globalCompositeOperation='lighter';
    glow(g,x,y,size*.77,size*.77,'#ff901b',power*.7);
    g.translate(x,y);g.rotate(t*.14);g.globalAlpha=clamp(power);
    const beam=g.createRadialGradient(0,0,0,0,0,size);
    beam.addColorStop(.05,'#fff4ba8a');beam.addColorStop(.36,'#ffcd5226');beam.addColorStop(1,'#ffb41700');
    g.fillStyle=beam;
    for(let i=0;i<36;i++){
      g.rotate(PI/18);
      const r=size*(i%2 ? .5:1);
      g.beginPath();g.moveTo(0,0);g.lineTo(-r*.042,r);g.lineTo(r*.036,r);g.fill();
    }
    g.restore();
  }
  function ring(g,x,y,w,h,alpha,stroke=1.7){
    if(alpha<=0)return;
    g.save();g.globalAlpha=clamp(alpha);g.lineWidth=stroke;g.strokeStyle='#fff4ac';
    g.beginPath();g.ellipse(x,y,w,h,0,0,2*PI);g.stroke();g.restore();
  }
  // Particle positions depend on elapsed time, never on frame counts.
  function spray(g,t,x,y,unit,kind,count){
    if(t<0||t>2.6)return;
    const snow=kind==='snow', burst=kind==='burst';
    g.save();g.translate(x,y);g.scale(unit,unit);
    for(let i=0;i<count;i++){
      const [a,b,c,d]=seeds[i];
      const age=t-.10*d,life=snow ? .29+c*.34:burst?1.1+1.40*c:.34+.64*c;
      if(age<=0||age>life)continue;
      const vx=(a<.5?-1:1)*(snow?(.1+b*.35):(.05+b*.78))*(burst?1:.62);
      const vy=snow ? .04+.22*c:burst ? .32+.92*d:.14+.42*d;
      const gravity=snow ? .86:burst?1.17:.82;
      const side=snow?Math.sign(vx)*(.17+.06*d):0;
      const px=(side+vx*(1-exp(-age)))*600,py=600*age*(gravity*age/2-vy);
      const r=2.5+b*(burst?6:4),alpha=clamp((life-age)*3);
      g.globalAlpha=alpha;
      if(snow){
        g.fillStyle='#d7f6ff';g.beginPath();g.arc(px,py,r,0,PI*2);g.fill();
      }else if(i%3===0){
        g.save();g.translate(px,py);g.rotate(age*8+d*6);g.fillStyle=colors[i%5];
        g.fillRect(-r/2,-.9*r,r*abs(cos(9*age)),r*1.55);g.restore();
      }else{
        if(age<.48&&burst){
          g.strokeStyle=colors[i%5];g.lineWidth=1.5;g.globalAlpha=alpha*(1-age/.48)*.75;
          g.beginPath();g.moveTo(px,py);
          g.lineTo(px-45*vx*exp(-age),py-45*(age*gravity-vy));g.stroke();
        }
        g.globalAlpha=alpha;
        spark(g,px,py,r*1.2,colors[i%5],1);
      }
    }
    g.restore();
  }

  function paint(g,w,h,t,medals){
    const size=min(h,w*1.54,1150),unit=size/600;
    const release=t-2.35, rise=ease(ramp(t,2.51,.67)), settle=ease(ramp(t,2.42,.94));
    const power=knocks.reduce((n,k)=>n+.2*ease(ramp(t,k,.12)),0);
    const strike=knocks.map(k=>t<k?0:sin((t-k)*39)*exp(-11*(t-k))).reduce((a,b)=>a+b,0);
    const charge=power+ramp(t,1.92,.24)*.4;
    const bright=charge*(1-settle);
    const burst=release<0?0:exp(-3.5*release);
    const shake=sin(74*t)*ramp(t,1.66,.58)*(1-ramp(t,2.19,.07));
    const floor=(.737+settle*.012)*h,starY=(medals ? .147:.19)*h;
    g.clearRect(0,0,w,h);g.save();g.translate(w/2,0);
    for(let i=0;i<94;i++){
      const [a,b,c,d]=seeds[i];
      if(i<60){
        spark(g,w*(a-.5),b*h*.56,1+4*c,'#edfcff',.55+.43*sin(t*3+44*d));
      }else{
        const y=(b*h+t*(18+c*23))%h,x=(a-.5)*w+sin(t*1.5+d*17)*21;
        g.fillStyle='#dcfaffad';g.beginPath();g.arc(x,y,1+2*d,0,PI*2);g.fill();
      }
    }
    // The chest lands, takes three pulses from the quest seals, then springs open.
    const fall=ramp(t,0,.42),land=t-.42;
    const bounce=land>0?abs(sin(land*17))*exp(-land*8)*66:0;
    const squash=land<0?0:sin(land*28)*exp(-land*10)*.10;
    const approach=ease(ramp(t,.53,1.75));
    const retreat=medals?mix(.53,.605,clamp((size/h-.77)*5)):.54;
    const scale=unit*(.92+.13*approach-retreat*settle-.035*strike+.10*burst);
    const y=floor-(1-fall*fall)*h*.92-unit*(bounce+strike*10+burst*22+bright*6);
    const x=(shake*2+strike*4+9*burst*sin(48*t))*unit;
    const yaw=.54-.35*ease(ramp(t,0,2.24))+.14*settle+.026*shake+.07*strike;
    const pitch=.29-.17*approach+.22*settle;
    const swivel=ramp(t,2.35,.37);
    const hinge=1.88*(1-Math.pow(1-swivel,3))+
      (release>.37 ? .21*sin((release-.37)*21)*exp(-(release-.37)*7):0);
    const footY=floor+scale*29;
    glow(g,0,footY,310*scale,60*scale,'#071334',fall);
    glow(g,0,footY,200*scale,48*scale,'#081331',fall);
    glow(g,0,footY,324*scale,77*scale,'#ffc958',.48*charge);
    for(const k of [.42,...knocks,2.35]){
      const f=ramp(t,k,.64);
      if(f>0&&f<1)ring(g,0,footY,(87+f*275)*unit,(23+f*49)*unit,(1-f)*.83);
    }
    const y0=y-scale*140;
    glow(g,0,y0,320*scale,270*scale,'#4bb3ff',.6);
    halo(g,0,y0,size*(.54+burst*.58),t,.44*bright+.68*settle+burst);
    g.save();g.translate(x,y);g.rotate(-.13*(1-fall)+strike*.062+.009*shake);
    g.scale(scale*(1+squash),scale*(1-squash));
    const {seam,source,center}=treasureModel.draw(g,{yaw,pitch,hinge,shine:sin(2*t),
      gap:max(0,bright*7+strike*7),light:bright});
    if(bright>0){
      g.save();g.globalCompositeOperation='lighter';g.rotate(-sin(yaw)*sin(pitch));
      glow(g,seam[0],seam[1],248,16+bright*25,'#ffb328',bright);
      glow(g,seam[0],seam[1],194,8,'#ffeb66',bright);
      g.restore();
    }
    const [sx,sy]=source;
    if(release>0){
      g.save();g.globalCompositeOperation='lighter';
      g.globalAlpha=.08+.46*burst;
      const beam=g.createLinearGradient(0,sy,0,sy-410);
      beam.addColorStop(0,'#fff7a6cc');beam.addColorStop(.28,'#ffb63d55');beam.addColorStop(1,'#ffae2d00');
      g.fillStyle=beam;
      for(let i=-2;i<=2;i++){
        const xx=i*122+sin(3*t+i)*30;
        g.beginPath();g.moveTo(sx-58,sy);g.lineTo(sx+58,sy);g.lineTo(xx+44,sy-410);g.lineTo(xx-44,sy-410);g.fill();
      }
      g.globalAlpha=.18+burst*.44;
      glow(g,sx,sy,200,114,'#ffc431',.75);
      g.restore();
    }
    g.restore();
    spray(g,land,0,floor,unit,'snow',60);
    const cx=x+center[0]*scale,cy=y+center[1]*scale;
    if(t<2.41){
      knocks.forEach((k,i)=>{
        const f=ramp(t,k-.34,.34);
        const sealX=(i-1)*size*.103,sealY=h*.308;
        if(f>0&&f<1){
          for(let n=0;n<15;n++){
            const a=clamp(f-n*.022),px=mix(sealX,cx,a)+(i-1)*sin(PI*a)*size*.11;
            const py=mix(sealY,cy,a*a);
            spark(g,px,py,(13-n*.8)*unit,'#fff6a7',1-n/15);
          }
        }
        glow(g,sealX,sealY,53*unit,53*unit,'#ffc53a',(.6+.4*sin(t*6+i))*(1-f));
        if(f<1)treasureModel.jewel(g,sealX,sealY,(16+2*sin(5*t+i))*unit*(1-f));
        if(t>k)spray(g,t-k,cx,cy,unit*.47,'lock',20);
      });
    }
    const ax=x+sx*scale,ay=y+sy*scale;
    if(t>1.68){
      g.save();g.globalCompositeOperation='lighter';
      for(let i=0;i<49;i++){
        const [a,b,c,d]=seeds[i],p=(a+t*(.29+c*.36))%1;
        const left=(b-.5)*scale*(226+p*154)+14*sin(d*9+t*2);
        spark(g,ax+left,ay-p*size*.33,unit*(1+d*6),'#ffe76a',sin(p*PI)*charge);
      }
      g.restore();
    }
    if(release>=0){
      const f=ramp(t,2.35,.8);
      ring(g,ax,ay,size*f*.79,size*f*.79,(1-f)*.76,4*(1-f));
      spray(g,release,ax,ay,unit,'burst',145);
      glow(g,ax,ay,size*.66,size*.53,'#fff4bb',.77*burst);
      glow(g,ax,ay,size*.32,size*.23,'#fffce7',burst);
    }
    if(t>=2.51){
      const px=mix(ax,0,rise),py=mix(ay,starY,rise)-sin(PI*rise)*.105*size;
      const pulse=t<3.18?0:exp(-7*(t-3.18));
      const radius=size*(.027+.035*rise+pulse*.018);
      halo(g,px,py,size*.34,t,.80);
      glow(g,px,py,radius*1.8,radius*1.8,'#ffeb77',.53);
      g.save();g.translate(px,py);g.scale(.13+.87*abs(cos(PI*3*rise)),1);
      treasureModel.jewel(g,0,0,radius,(1-rise)*-1.6);g.restore();
      if(rise>=1){
        spray(g,t-3.18,0,starY,unit*.56,'lock',50);
        for(const side of [-1,1]){
          for(let j=0;j<3;j++)spark(g,side*(1.5+.64*j)*radius,starY+sin(j*2+t)*radius*.34,
            (8-j*1.4)*unit,'#fff6a0',.75+.25*sin(j+t*3));
        }
      }
    }
    // A second, smaller shower follows each medal as it springs out.
    for(let i=0;i<medals;i++){
      const x=medals===1?0:(i-.5)*min(250,w*.48);
      const elapsed=t-4.10-.75*i;
      if(elapsed>=0&&elapsed<1){
        halo(g,x,h*.44,unit*172,t,.73*(1-elapsed));
        spray(g,elapsed,x,h*.44,unit*.72,'lock',42);
      }
    }
    g.restore();
  }
  window.paintTreasure=paint;
})();
