import {reviewSurfaces} from './review-surfaces.mjs';

export function compareRoute(r){
  if(r.schema!=='openrm.route.1'||r.mapEligible!==false) throw Error('Expected review data');
  const before=reviewSurfaces(r.before),after=before.slice();
  for(const s of r.patterns){
    const n=s.rows.length;
    const width=s.rows.map(t=>t[2]-t[0]).sort((a,b)=>a-b)[Math.floor(n/2)]/(s.rows.at(-1)[1]-s.rows[0][1]);
    const parts=s.rows.map((_,i)=>({role:'tread',center:[0,(i+1)/(2*n),1-(i+.5)*2/n],size:[width,(i+1)/n,2/n],status:s.status}));
    after.push({kind:'stairs',parts,views:[s.view],mapEligible:false,units:'unit rise · trial'});
  }
  for(const p of r.patches)if(p.status==='relative'){
    after.push({kind:'plane',views:p.pair,xyz:p.alternatives[0].xyz,segments:p.segments,grids:p.grids,units:'relative patch',mapEligible:false});
  }
  return [before,after];
}

// The boundary is a support hull. It is not a building outline.
export function drawPatch(T,g){
  const vec=([x,y,z])=>new T.Vector3(x,-y,-z);
  const points=g.xyz.map(vec);
  const obj=new T.Group();
  const face=new T.BufferGeometry().setFromPoints(points);
  const index=[];
  for(let i=1;i<points.length-1;i++)index.push(0,i,i+1);
  face.setIndex(index);
  obj.add(new T.Mesh(face,new T.MeshBasicMaterial({color:0x91c6b4,side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1})));
  const pen=new T.LineBasicMaterial({color:0x15463f});
  obj.add(new T.LineLoop(new T.BufferGeometry().setFromPoints(points),pen));
  obj.add(new T.LineSegments(new T.BufferGeometry().setFromPoints(g.segments.flat().map(vec)),pen));
  return obj;
}
