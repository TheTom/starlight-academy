'use strict';
// The barrel lid, its brass hoops and the inner lining share the back hinge.
// World units: y points up, z points out of the screen. Origin at the feet.
(()=>{
  const {sin,cos,PI}=Math;
  const ink='#101637', brass='#673317', gold='#ffcb49';
  const brassFace=['#fff7b4','#ffa529','#ffda54','#c56610','#ffbf2e'];
  const edge=['#fffabb','#ffdf67','#ffa52c','#a64914'];
  const blue=['#27ccff','#1479ec','#1640ac','#161956'];
  function jewel(g,x,y,r,angle=0){
    g.save();
    g.translate(x,y);g.rotate(angle);g.scale(r,r);
    const pts=Array.from({length:10},(_,i)=>{
      const a=PI*i/5,d=i%2 ? .495:1;
      return [sin(a)*d,-cos(a)*d];
    });
    g.beginPath();pts.forEach(p=>g.lineTo(...p));g.closePath();
    g.lineWidth=.125;g.strokeStyle='#973510';g.stroke();
    g.fillStyle=gold;g.fill();
    const tints=['#fffcec','#ffc211','#fff594','#ffac05','#ffdf32','#ed7305','#ffe980','#ffac0b','#fffec4','#ffd332'];
    pts.forEach((p,i)=>{
      g.beginPath();g.moveTo(0,-.05);g.lineTo(...p);g.lineTo(...pts[(i+1)%10]);
      g.fillStyle=tints[i];g.fill();
    });
    g.beginPath();pts.forEach(p=>g.lineTo(...p));g.closePath();
    g.lineWidth=.038;g.strokeStyle='#fff1a2';g.stroke();
    g.restore();
  }

  function model(g,{yaw,pitch,hinge,light,gap,shine}){
    const c=cos(yaw),s=sin(yaw),u=sin(pitch),v=cos(pitch);
    const S=sin(hinge),C=cos(hinge),dist=1040;
    function pt(x,y,z){
      const d=z*c-x*s, h=y-100;
      const f=dist/(dist-d*v-h*u);
      return [(x*c+z*s)*f,(d*u-h*v)*f-100];
    }
    const lid=(x,y,z)=>pt(x,115+gap+y*C+(z+90)*S,-90+(z+90)*C-y*S);
    const arc=(x,a,r=90)=>lid(x,sin(a)*r,-cos(a)*r);
    function grad(p,q,colors){
      const fill=g.createLinearGradient(...p,...q);
      colors.forEach((color,i)=>fill.addColorStop(i/(colors.length-1),color));
      return fill;
    }
    function face(points,fill,width=1.9,stroke=ink){
      g.beginPath();points.forEach(p=>g.lineTo(...p));g.closePath();
      if(Array.isArray(fill)){
        const ys=points.map(p=>p[1]);
        g.fillStyle=grad([0,Math.min(...ys)],[0,Math.max(...ys)],fill);
      }else g.fillStyle=fill;
      g.fill();
      if(width){g.strokeStyle=stroke;g.lineWidth=width;g.stroke()}
    }
    function line(points,color,w){
      g.beginPath();points.forEach(p=>g.lineTo(...p));
      g.strokeStyle=color;g.lineWidth=w;g.stroke();
    }
    function circle([x,y],r,color,stroke,w=1){
      g.beginPath();g.arc(x,y,r,0,2*PI);g.fillStyle=color;g.fill();
      if(stroke){g.lineWidth=w;g.strokeStyle=stroke;g.stroke()}
    }
    function stud(p,r=4){
      circle(p,r,'#bd5a13',brass,1);
      circle([p[0],p[1]-.65],r*.76,'#ffc247');
      circle([p[0]-r*.21,p[1]-r*.49],r*.35,'#fffac0');
    }
    function front(x1,x2,y1,y2,z,fill,w=1.6,stroke=ink,project=pt){
      face([project(x1,y2,z),project(x2,y2,z),project(x2,y1,z),project(x1,y1,z)],fill,w,stroke);
    }
    function side(z1,z2,y1,y2,x,fill,w=1.6){
      face([pt(x,y2,z1),pt(x,y2,z2),pt(x,y1,z2),pt(x,y1,z1)],fill,w);
    }
    function rim(y,w,d,fill){
      face([pt(-w,y,-d),pt(w,y,-d),pt(w,y,d),pt(-w,y,d)],fill,2);
    }

    // Back edge and gold lining of the lower box.
    g.lineJoin='round';g.lineCap='round';
    rim(111,153,92,edge);
    rim(112,139,79,['#200f42','#c45428','#ffed79']);
    // Project the camera into lid space to find the two cylinder tangents.
    const eyeY=100+dist*u-115-gap,eyeZ=dist*v*c+90;
    const ey=eyeY*C-eyeZ*S,ez=eyeZ*C+eyeY*S-90;
    const normal=Math.atan2(ez,ey)+PI/2;
    const half=Math.acos(90/Math.hypot(ey,ez));
    const lo=Math.max(0,normal-half),hi=Math.min(PI,normal+half);
    const range=(a,b,n,fn)=>Array.from({length:n+1},(_,i)=>fn(a+(b-a)*i/n));
    if(dist*v*s>150){
      face(range(0,PI,30,a=>arc(-150,a)),['#103782','#245cc2','#0c1c53'],2.4);
      face(range(.09,PI-.09,28,a=>arc(-151,a,78)),['#b66c14','#ffcd4a','#88400b'],1.5);
      face(range(.15,PI-.15,24,a=>arc(-152,a,68)),['#163484','#255abb'],1.5);
      for(const a of [.46,1.55,2.68])stud(arc(-153,a,74),3);
    }
    function strip(x1,x2,a,b,r,fill,w=0,stroke=ink){
      const n=Math.ceil((b-a)*12);
      if(n<=0)return;
      face([...range(a,b,n,t=>arc(x1,t,r)),...range(b,a,n,t=>arc(x2,t,r))],fill,w,stroke);
    }
    if(hi>lo){
      const paint=grad(arc(0,lo),arc(0,hi),['#57eaff','#2294ee','#1454c7','#172267']);
      strip(-150,150,lo,hi,90,paint,2.6);
      // Plank joints, inlaid highlights and a moving specular reflection.
      for(let i=1;i<=5;i++){
        const a=i*PI/6;
        if(a>lo&&a<hi){
          line([arc(-149,a),arc(149,a)],'#112665',2.4);
          line([arc(-149,a+.018),arc(149,a+.018)],'#89deff',1.1);
        }
      }
      const gleam=lo+(hi-lo)*(.23+shine*.14);
      strip(-150,150,gleam,Math.min(gleam+.095,hi),90,'#c2fbff80');
      strip(-150,150,gleam+.15,Math.min(gleam+.18,hi),90,'#c2fbff60');
      for(const x of [-151,115]){
        const metal=grad(arc(x,lo),arc(x,hi),['#fff8ac','#ffd957','#e88b16','#ffdf54','#bb480e']);
        strip(x,x+36,lo,hi,94,metal,2.2);
        strip(x+3,x+7,lo,hi,94,'#fff1a8');
        strip(x+30,x+35,lo,hi,94,'#ac520b');
        strip(x+9,x+28,gleam,Math.min(hi,gleam+.16),94,'#ffface');
        for(const a of [1.83,2.81])if(lo+.12<a&&hi>a+.05)stud(arc(x+18,a,95));
      }
      for(const x of [-97,93])strip(x,x+4,lo,hi,91,'#87efff');
      if(hi===PI){
        front(-153,153,0,12,94,edge,2,ink,lid);
        line([lid(-150,10,95),lid(150,10,95)],'#fff9ae',2);
      }
    }
    if(ey<0){
      const inner=(w,d,y,fill)=>face([lid(-w,y,d),lid(w,y,d),lid(w,y,-d),lid(-w,y,-d)],fill,2);
      inner(153,94,0,edge);
      inner(145,86,-1,['#f8c440','#b96b13','#fff692']);
      inner(132,73,-2,['#231749','#633787','#ffb447']);
      inner(117,58,-3,['#312060','#b04072','#ff9231']);
      for(const a of [-1,1]){
        for(const z of [-79,0,79])stud(lid(140*a,-4,z));
        for(const j of [1,2,3]){
          const x=a*(16+j*23);
          face([[x-7,0],[x,13],[x+7,0],[x,-13]].map(([i,z])=>lid(i,-5,z)),gold,1,brass);
        }
      }
      jewel(g,...lid(0,-5,0),27);
    }
    // A belly full of coins. Back rows are occluded by the front lip.
    if(hinge>.20){
      for(let j=0;j<3;j++)for(let i=0;i<10;i++){
        const x=i*26-118+j*3;
        const p=pt(x,108+Math.min(1,hinge)*(4+29*(1-Math.abs(x)/144)+8*sin(i*4+j*7)),j*41-47);
        g.save();g.translate(...p);g.rotate(.75*sin(i*3+j));g.scale(1,.75+.25*cos(i+j*4));g.translate(-p[0],-p[1]);
        circle(p,14,'#ffb928','#a25313',2);
        circle(p,10,'#ffda45','#fff799',2);
        circle([p[0]-3,p[1]-5],3,'#fff8b3');
        g.restore();
      }
    }
    if(dist*v*s>150){
      side(-90,90,2,112,-150,['#1766c7','#0c2356'],2.3);
      for(const y of [15,40,66,92])line([pt(-151,y,-90),pt(-151,y,90)],ink,2);
      side(-94,-64,2,111,-152,['#ffb235','#703115']);
      side(63,94,2,111,-152,['#ffa71d','#b04a0b','#e48f12']);
      for(const y of [11,102])side(-94,94,y-9,y+9,-154,['#ffbc30','#be6217']);
    }
    front(-150,150,3,111,90,blue,2.5);
    for(const y of [39,65,91]){
      front(-142,142,y-24,y,91,['#2296f3','#1456c2'],1.5);
      line([pt(-145,y-1,92),pt(145,y-1,92)],'#5adfff',1.6);
    }
    for(const sign of [-1,1]){
      const x=sign*133;
      front(x-18,x+18,5,110,94,brassFace,2.3);
      line([pt(x-15,10,95),pt(x-15,108,95)],'#fff29c',3);
      for(const y of [30,82])stud(pt(x,y,96),4.3);
      // Sapphire diamond studs and the feet.
      face([[0,-15],[12,0],[0,15],[-12,0]].map(([a,b])=>pt(x+a,56+b,96)),['#213fa8','#35ffff'],2,brass);
      front(x-21,x+21,-4,18,97,['#ffea7a','#a3550d'],2);
    }
    for(const y of [11,103]){
      front(-154,154,y-8,y+8,96,edge,2.4);
      line([pt(-151,y+6,97),pt(151,y+6,97)],'#fffbc6',2.3);
      for(const x of [-135,-86,86,135])stud(pt(x,y,97),3.2);
    }
    // Star lock with concentric bevels and matching engraved wings.
    for(const sign of [-1,1]){
      for(let i=0;i<3;i++){
        const y=86-12*i;
        face([[37,y],[103-i*10,y-3],[90-i*10,y-11],[42,y-10]].map(([x,h])=>pt(x*sign,h,97)),edge,1.6);
      }
    }
    const lock=(r,z,fill)=>face(range(0,2*PI,12,a=>pt(Math.sin(a)*r,75+Math.cos(a)*r,z)),fill,1.7);
    lock(48,98,brassFace);lock(42,99,['#fff3a1','#ba680d']);lock(36,100,['#081238','#234fad']);
    const center=pt(0,75,103);
    jewel(g,...center,30);
    g.save();g.globalCompositeOperation='lighter';
    if(light){
      g.globalAlpha=light;
      line([pt(-151,113,92),pt(151,113,92)],'#ffaf35',Math.max(3,5+gap));
      const glow=g.createRadialGradient(...center,0,...center,85);
      glow.addColorStop(0,'#fff9cc');glow.addColorStop(.36,'#ffb428a0');glow.addColorStop(1,'#ff780000');
      circle(center,85,glow);
    }
    g.restore();
    return {center,seam:pt(0,114,92),source:pt(0,131,0)};
  }
  window.treasureModel={draw:model,jewel};
})();
