import {compareRoute} from './route.mjs';
export function jointGroups(result){
 if(result.schema!=='openrm.joint.1'||result.mapEligible!==false)throw Error('Expected private joint review');
 const retained=compareRoute(result.baseline)[1].filter(g=>g.kind!=='plane' &&
   !(g.kind==='stairs' && result.grades[g.views[0]]?.status==='possible flat markings'));
 const promoted=result.checks.filter(c=>c.status==='candidate'&&c.trial);
 return retained.concat(result.meshes.filter(m=>!promoted.some(c=>c.views[0]===m.views[0]&&c.views[1]===m.views[1])),promoted.map(c=>c.trial));
}
export function drawMesh(T,g){
 const xyz=g.xyz.map(([x,y,z])=>new T.Vector3(x,-y,-z));
 const obj=new T.Group();
 for(const region of new Set(g.regions)){
  const faces=g.faces.filter((f,i)=>g.regions[i]===region);
  const geom=new T.BufferGeometry().setFromPoints(xyz);
  geom.setIndex(faces.flat());
  obj.add(new T.Mesh(geom,new T.MeshBasicMaterial({color:[0x85cbb7,0xe2a75e,0x6faad1][region%3],side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1})));
  obj.add(new T.LineSegments(new T.WireframeGeometry(geom),new T.LineBasicMaterial({color:0x235c55,transparent:true,opacity:.55})));
 }
 return obj;
}
