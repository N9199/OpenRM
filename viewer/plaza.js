// Optional Centro experiment. Values rounded from the private regular-flight fit.
// Map frame follows way 1180651095, with the middle rail on the mapped axis.
import {profile} from "./plaza-profile.js";
export {profile};
const {drop,run,count}=profile;
const span=Math.hypot(3.78,4.97), s=3.78/span, c=4.97/span;
const min=-10.05,max=5.4,end=25,edge=-3.7;
export const world=(u,v)=>[-140.42-c*u+s*v,446.25+s*u+c*v];
export const local=(x,z)=>[-c*(x+140.42)+s*(z-446.25),s*(x+140.42)+c*(z-446.25)];
const clamp=t=>Math.max(0,Math.min(1,t));
const banks=[-3.55,0,5.05], columns=[-5.9,-2,2.95,4.95];
export function plazaModel(sample,supports=[]){
  const pillars=supports.filter(({xy})=>{
    const [u,v]=local(...xy);
    return u>min && u<max && v>16 && v<21;
  });
  const grade=(u,v)=>sample(world(u,v).map(n=>10*n));
  const high=grade(0,-1)+.1, low=high-drop;
  const ramp=v=>high-drop*clamp((v-7)/14);
  function level(u,v){
    if(v<0)return high+(grade(u,-3)-high)*clamp(-v/3);
    if(v>21)return low+(grade(u,end)-low)*clamp((v-21)/4);
    if(u<edge && v<7)return high;
    if(u<-7)return ramp(v);
    return high-drop*clamp(v/run);
  }
  function floor(x,z){
    const [u,v]=local(x,z);
    if(u<min||u>max||v< -3||v>end)return;
    const kind=v>=0&&v<=run&&u>=edge?'plazaSteps':u< -7&&v>=7&&v<=21?'plazaRamp':'plaza';
    return {x,z,y:level(u,v),upper:false,kind};
  }
  function obstacle(x,z){
    const [u,v]=local(x,z);
    if(v<-.4||v>25.4||u<min-.5||u>max+.5)return;
    if(v<run+.38&&banks.some(a=>Math.abs(a-u)<.39))return 'Pasamanos';
    if(v<21.38&&v>6.6&&Math.abs(u+7)<.42)return 'Muro de rampa';
    if(v<7.36&&v>-.36&&Math.abs(u-edge)<.41)return 'Muro lateral';
    if(v>6.65&&v<7.35&&u<edge&&u> -7)return 'Muro lateral';
    if(v>0&&v<23.8&&(Math.abs(u-min)<.42||Math.abs(u-max)<.42))return 'Muro perimetral';
    if(pillars.some(({xy,radius})=>Math.hypot(x-xy[0],z-xy[1])<radius+.35))return 'Pilar';
    if(columns.some(a=>Math.hypot(a-u,16.8-v)<.48||Math.hypot(a-u,21.5-v)<.48))return 'Pilar';
  }
  return {floor,obstacle,grade,level,high,low,ramp};
}

// Split every crossing triangle at the four limits. Preserve segments outside
// the intervention and all overhead structures and transit access geometry.
export function excavate(surface,ranges,model){
  const result=new Float32Array(surface.length);
  const extra=[];
  let read=0,write=0;
  const cover=new Set(['land','park','walk','steps','road','major','cycle','forecourt','zebra']);
  for(const [kind,n] of ranges){
    const stop=read+n*12;
    if(kind==='supports' && model){
      const part=surface.slice(read,stop);
      for(let i=0;i<part.length;i+=12)for(let k=i;k<i+9;k+=3){
        const [u,v]=local(part[k],part[k+2]);
        if(u>min && u<max && v>16 && v<21 && part[k+1]<model.high)
          part[k+1]=model.low-.05;
      }
      result.set(part,write);write+=part.length;read=stop;continue;
    }
    if(!cover.has(kind)){
      result.set(surface.subarray(read,stop),write);write+=stop-read;read=stop;continue;
    }
    for(;read<stop;read+=12){
      const a=read,b=a+3,d=a+6;
      const far=(k,lo,hi)=>Math.max(surface[a+k],surface[b+k],surface[d+k])<lo||Math.min(surface[a+k],surface[b+k],surface[d+k])>hi;
      if(far(0,-150,-115)||far(2,437,471)){
        result.set(surface.subarray(a,a+12),write);write+=12;continue;
      }
      let poly=[a,b,d].map(i=>[...surface.subarray(i,i+3),...local(surface[i],surface[i+2])]);
      for(const [axis,bound,sign] of [[3,min,1],[3,max,-1],[4,-3,1],[4,end,-1]]){
        if(!poly.length)break;
        const rest=[],out=[];
        let p=poly.at(-1);
        for(const q of poly){
          const f=sign*(p[axis]-bound),g=sign*(q[axis]-bound);
          if((f<0)!==(g<0)){
            const h=p.map((v,j)=>v+(q[j]-v)*f/(f-g));
            rest.push(h);out.push(h);
          }
          (g<0?out:rest).push(q);p=q;
        }
        for(let j=2;j<out.length;j++)extra.push(...out[0].slice(0,3),...out[j-1].slice(0,3),...out[j].slice(0,3),...surface.subarray(a+9,a+12));
        poly=rest;
      }
    }
  }
  if(read!==surface.length)throw Error('Plaza surface ranges');
  const trimmed=new Float32Array(write+extra.length);
  trimmed.set(result.subarray(0,write));trimmed.set(extra,write);
  return trimmed;
}

export function drawPlaza(T,scene,model){
  const {high,low,level,ramp,grade}=model;
  const pos=[],colors=[];
  const point=(u,h,v)=>{const [x,z]=world(u,v);return [x,h,z]};
  function quad(a,b,d,e,tint){
    const color=new T.Color(tint);
    for(const p of [a,b,d,a,d,e]){pos.push(...point(...p));colors.push(color.r,color.g,color.b)}
  }
  const slab=(a,b,v,w,y,h,col)=>quad([a,y,v],[b,y,v],[b,h,w],[a,h,w],col);
  const wall=(u,v,w,y,h,col)=>quad([u,y,v],[u,y,w],[u,h,w],[u,h,v],col);
  const front=(u,r,v,y,h,col)=>quad([u,y,v],[r,y,v],[r,h,v],[u,h,v],col);
  function box(u,r,v,w,y,h,col){
    slab(u,r,v,w,h,h,col);slab(u,r,v,w,y,y,col);
    wall(u,v,w,y,h,col);wall(r,v,w,y,h,col);
    front(u,r,v,y,h,col);front(u,r,w,y,h,col);
  }
  const stone=0xc7bfb2,metal=0x27343c,cap=0xe5dac4,steel=0x96a3ad;
  // Paving, with short terrain tie-ins on both open ends.
  for(let i=0;i<20;i++){
    const u=min+(max-min)*i/20,r=u+(max-min)/20;
    for(const [v,w] of [[-3,0],[21,25]])quad([u,level(u,v),v],[r,level(r,v),v],[r,level(r,w),w],[u,level(u,w),w],stone);
  }
  // Close the outer seams against existing overlays and their height offsets.
  for(const v of [-3,end])for(let i=0;i<20;i++){
    const a=min+(max-min)*i/20,b=a+(max-min)/20;
    quad([a,grade(a,v)-.45,v],[b,grade(b,v)-.45,v],[b,grade(b,v)+.08,v],[a,grade(a,v)+.08,v],stone);
  }
  for(const u of [min,max])for(const [a,b] of [[-3,0],[23,25]]){
    wall(u,a,b,low-.45,Math.max(grade(u,a),grade(u,b),level(u,a),level(u,b))+.17,stone);
  }
  slab(min,edge,0,7,high,high,stone);
  slab(min,-7,7,21,high,low,0xb9b4ac);
  slab(-7,edge,7,21,low,low,stone);
  slab(edge,max,run,21,low,low,stone);
  for(let i=0;i<count;i++){
    const a=i*run/(count-1),b=(i+1)*run/(count-1),h=high-(i+1)*drop/count;
    front(edge,max,a,h,h+drop/count,0x837d75);
    if(i+1<count)slab(edge,max,a,b,h,h,stone);
    front(edge,max,a-.004,h+drop/count-.034,h+drop/count,cap);
  }
  for(let i=0;i<64;i++){
    const u=edge+i*.142;
    slab(u,u+.085,-.68,-.22,high+.006,high+.006,0x77766b);
  }
  for(let i=1;i<16;i++){
    const v=run+i*.98;
    slab(-7,max,v,v+.014,low+.003,low+.003,0x968f85);
  }
  for(let u=-6;u<max;u+=1)slab(u,u+.012,run,21,low+.003,low+.003,0x968f85);
  // Sloped features run along the local v axis.
  function beam(u,v,w,y,h,r,col){
    for(const sign of [-1,1]){
      const x=u+sign*r;
      quad([x,y-r,v],[x,h-r,w],[x,h+r,w],[x,y+r,v],col);
      slab(u-r,u+r,v,w,y+r*sign,h+r*sign,col);
    }
  }
  for(const u of banks){
    for(const v of [0,1.86,3.25,run]){
      const h=high-v*drop/run;
      box(u-.042,u+.042,v-.042,v+.042,h-.19,h+.95,metal);
    }
    beam(u,0,run,high+.96,low+.96,.04,steel);
  }
  for(const u of [min,max]){
    for(let j=0;j<24;j++){
      const h=Math.max(high,grade(u,j))+.38;
      box(u-.085,u+.085,j,j+1,Math.min(low,grade(u,j))-.2,h,stone);
    }
  }
  wall(edge,0,7,low,high+.12,stone);
  front(-7,edge,7,low,high+.12,stone);
  box(edge-.06,edge+.06,0,7,high+.12,high+.2,steel);
  for(let u=-6.95;u<edge;u+=1.55)box(u-.04,u+.04,6.96,7.04,high,high+.95,metal);
  box(-7,edge,6.96,7.04,high+.92,high+1,steel);
  for(const v of [.05,2.5,5,7])box(edge-.04,edge+.04,v-.04,v+.04,high,high+.93,metal);
  beam(edge,0,7,high+.95,high+.95,.04,steel);
  for(let i=0;i<14;i++){
    const v=7+i;
    quad([-7,low,v],[-7,low,v+1],[-7,ramp(v+1)+.13,v+1],[-7,ramp(v)+.13,v],stone);
  }
  for(const u of [-7,min+.22]){
    for(let v=7;v<=21;v+=2)box(u-.035,u+.035,v-.035,v+.035,ramp(v),ramp(v)+.92,metal);
    beam(u,7,21,high+.92,low+.92,.04,steel);
  }
  for(let v=4;v<17;v+=3.1){
    wall(max-.09,v,v+2.93,low+.23,high-.16,0x243034);
    for(let i=0;i<22;i++)wall(max-.105,v+i*.135,v+i*.135+.024,low+.23,high-.16,0x566064);
  }
  // Shaft, tiled plinth, screened walls and projecting cap. No moving cabin.
  const roof=high+3.48;
  // Continue the tiled facing over the exposed retaining face beside the shaft.
  for(let i=0;i<27;i++)for(let j=0;j<10;j++){
    const v=1.4+i*.20,y=low+j*.19;
    wall(edge+.009,v,v+.19,y,y+.18,[0xa88970,0xc3b89e,0x75818a,0x765f50][(i+3*j+Math.floor(i/4))%4]);
  }
  box(-8.4,-5.5,1.4,4.7,low,high+.1,0x716e65);
  box(-8.4,-5.5,1.4,4.7,high+.1,roof,0x344952);
  for(let i=0;i<16;i++)for(let j=0;j<13;j++){
    const y=low+j*.194,v=1.4+i*.206;
    wall(-5.465,v,v+.198,y,y+.187,[0x96725a,0xdbc7a4,0x697f8a,0x90908b,0xaf9885][(i*17+j*7+i*j)%5]);
    front(-8.4+i*.181,-8.225+i*.181,4.74,y,y+.187,[0xb49779,0x8a7974,0xbeb8a2][(i+2*j)%3]);
  }
  for(let i=0;i<38;i++){
    const y=high+.12+i*.087;
    wall(-5.48,1.4,4.7,y,y+.018,0x77828a);
    front(-8.4,-5.5,4.72,y,y+.018,0x77828a);
  }
  for(const u of [-8.4,-5.5])for(const v of [1.4,4.7])box(u-.065,u+.065,v-.065,v+.065,low,roof,steel);
  box(-8.71,-5.19,1.07,5,roof,roof+.16,0x555d63);
  for(const u of [-7.7,-6.95])front(u,u+.735,1.386,high,high+2.36,steel);
  // Canopy extension stops short of the existing mapped deck.
  for(const u of columns)for(const v of [16.8,21.5])box(u-.105,u+.105,v-.105,v+.105,low,low+3,metal);
  for(const [v,w] of [[16.1,17.54],[20.26,22.4]]){
    box(-6.5,max,v,w,low+2.95,low+3.18,0x80513e);
    for(let i=0;i<23;i++){
      const u=-6.5+.51*i;
      slab(u,u+.494,v,w,low+2.94,low+2.94,[0xc78b4e,0xb46148,0xe5be64,0x765549][i%4]);
      for(let j=0;j<3;j++)front(u+.1+j*.13,u+.15+j*.13,v-.006,low+3.03,low+3.1,0xe6c498);
    }
  }
  // A soffit ties the two shade strips together below the mapped deck.
  for(let i=0;i<23;i++){
    const u=-6.5+.51*i;
    slab(u,u+.5,17.54,20.26,low+2.94,low+2.94,[0xb05c47,0xc79341,0x643f36,0xe9b55a][i%4]);
  }
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));
  geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));
  geo.computeVertexNormals();
  const mesh=new T.Mesh(geo,new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide}));
  mesh.castShadow=mesh.receiveShadow=true;scene.add(mesh);
  const canvas=document.createElement('canvas');canvas.width=512;canvas.height=90;
  const ctx=canvas.getContext('2d');ctx.fillStyle='#123d65';ctx.fillRect(0,0,512,90);
  ctx.font='bold 46px sans-serif';ctx.fillStyle='white';ctx.fillText('↕  Ascensor',24,61);
  ctx.font='26px sans-serif';ctx.fillText('/ Elevator',320,57);
  const map=new T.CanvasTexture(canvas);map.colorSpace=T.SRGBColorSpace;
  const sign=new T.Mesh(new T.PlaneGeometry(2.5,.44),new T.MeshBasicMaterial({map}));
  sign.position.set(...point(-5.46,high+2.55,3.05));sign.rotation.y=Math.atan2(-c,s);scene.add(sign);
}
