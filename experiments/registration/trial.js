// Offline worker. Only local, decoded samples are passed in.
const start=performance.now();
importScripts("opencv.js");
const library=self.cv;
const median=a=>a.slice().sort((a,b)=>a-b)[Math.floor(a.length/2)];
function scope(fn){
  const refs=[];
  try{return fn(o=>{refs.push(o);return o;});}
  finally{for(const o of refs.reverse())o.delete();}
}
function features(cv,image,limit,keep){
  const orb=keep(new cv.ORB()),mat=keep(cv.matFromImageData(image));
  orb.setMaxFeatures(limit);
  const gray=keep(new cv.Mat()),points=keep(new cv.KeyPointVector()),desc=keep(new cv.Mat());
  cv.cvtColor(mat,gray,cv.COLOR_RGBA2GRAY);
  orb.detectAndCompute(gray,keep(new cv.Mat()),points,desc);
  return {points,desc};
}
function match(cv,a,b){
  return scope(keep=>{
    const bf=keep(new cv.BFMatcher(cv.NORM_HAMMING,false));
    const pairs=keep(new cv.DMatchVectorVector());
    bf.knnMatch(a.desc,b.desc,pairs,2);
    const good=new Map();
    for(let i=0;i<pairs.size();i++){
      const pair=pairs.get(i);
      if(pair.size()===2){
        const m=pair.get(0);
        if(m.distance<.76*pair.get(1).distance && m.distance<(good.get(m.trainIdx)?.distance??Infinity))good.set(m.trainIdx,m);
      }
      pair.delete();
    }
    const src=[],dst=[];
    for(const m of good.values()){
      const p=a.points.get(m.queryIdx).pt,q=b.points.get(m.trainIdx).pt;
      src.push(p.x,p.y);dst.push(q.x,q.y);
    }
    const n=good.size;
    if(n<8)return {n,inliers:0,pass:false};
    const coords=x=>keep(cv.matFromArray(n,1,cv.CV_32FC2,x));
    const mask=keep(new cv.Mat());
    const H=keep(cv.findHomography(coords(src),coords(dst),cv.RANSAC,3,mask));
    const inliers=H.empty()?0:mask.data.reduce((a,b)=>a+b,0);
    return {n,inliers,pass:inliers>=12&&inliers>=.4*n};
  });
}
function camera(cv,seed,sigma){
  return scope(keep=>{
    const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)+.5)/4294967296;
    const noise=()=>Math.sqrt(-2*Math.log(rand()))*Math.cos(2*Math.PI*rand());
    const points=[],pixels=[];
    for(let i=0;i<48;i++){
      const x=12*rand()-6,y=6*rand()-3,z=12+12*rand();
      points.push(x,y,z);
      pixels.push(400+650*x/z+1.5*noise()+(i<10?150:0),320+650*y/z+1.5*noise());
    }
    // Perturb only the supplied control coordinates, keeping image observations paired.
    for(let j=0;j<points.length;j++)points[j]+=sigma*noise();
    const mat=(n,m,type,arr)=>keep(cv.matFromArray(n,m,type,arr));
    const xyz=mat(48,1,cv.CV_32FC3,points),uv=mat(48,1,cv.CV_32FC2,pixels);
    const K=mat(3,3,cv.CV_64F,[650,0,400,0,650,320,0,0,1]),D=keep(new cv.Mat());
    const R=keep(new cv.Mat()),T=keep(new cv.Mat()),indices=keep(new cv.Mat());
    if(!cv.solvePnPRansac(xyz,uv,K,D,R,T,false,150,5,.999,indices,cv.SOLVEPNP_EPNP))return null;
    const ids=Array.from(indices.data32S);
    if(ids.length<6)return null;
    const subset=(a,k,t)=>mat(ids.length,1,t,ids.flatMap(i=>a.slice(k*i,k*(i+1))));
    cv.solvePnPRefineLM(subset(points,3,cv.CV_32FC3),subset(pixels,2,cv.CV_32FC2),K,D,R,T);
    return [Math.hypot(...T.data64F),Math.hypot(...R.data64F)*180/Math.PI,ids.length];
  });
}
onmessage=async({data:images})=>{
  try{
    const cv=await library;
    const output={startupMs:performance.now()-start,runs:[]};
    for(const limit of [500,1200]){
      const timings=[],matching=[],runs=[];
      for(let k=0;k<8;k++)scope(keep=>{
        const descriptors=images.map(image=>{
          const start=performance.now(),f=features(cv,image,limit,keep);
          if(k)timings.push(performance.now()-start);
          return f;
        });
        for(let i=0;i<images.length;i++)for(let j=i+1;j<images.length;j++){
          const start=performance.now(),res=match(cv,descriptors[i],descriptors[j]);
          if(k)matching.push(performance.now()-start);
          if(k===1)runs.push({i,j,...res});
        }
      });
      output.runs.push({limit,extract:median(timings),pair:median(matching),runs});
    }
    output.pose=[];
    for(const sigma of [0,.1,.5]){
      const samples=[],times=[];
      for(let i=0;i<200;i++){
        const t=performance.now(),result=camera(cv,i+1,sigma);
        times.push(performance.now()-t);
        if(result)samples.push(result);
      }
      output.pose.push({sigma,success:samples.length,medianMs:median(times),
        medians:[0,1,2].map(j=>median(samples.map(s=>s[j])))});
    }
    postMessage(output);
  }catch(e){postMessage({error:String(e),stack:e.stack?.slice(0,500)});}
};
