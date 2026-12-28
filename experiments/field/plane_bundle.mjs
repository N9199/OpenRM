// Unregistered hypotheses in the first camera's unit-distance gauge.
export function drawBundle(T, model) {
  const object = new T.Group();
  const vec = ([x,y,z]) => new T.Vector3(x,-y,-z);
  model.parts.forEach((part,i)=>{
    const geom = new T.BufferGeometry().setFromPoints(part.xyz.map(vec));
    geom.setIndex(part.faces.flat());
    object.add(new T.Mesh(geom,new T.MeshBasicMaterial({
      color:i ? 0xe9aa6e : 0x8bcdb8,side:T.DoubleSide,polygonOffset:true,
      polygonOffsetFactor:1,polygonOffsetUnits:1
    })));
    object.add(new T.LineSegments(new T.WireframeGeometry(geom),
      new T.LineBasicMaterial({color:0x255951,transparent:true,opacity:.21})));
    object.add(new T.LineSegments(new T.BufferGeometry().setFromPoints(part.segments.map(vec)),
      new T.LineBasicMaterial({color:0x163c36})));
    object.add(new T.Points(new T.BufferGeometry().setFromPoints(part.points.map(vec)),
      new T.PointsMaterial({size:5,sizeAttenuation:false,color:0x9c4321})));
  });
  return object;
}
