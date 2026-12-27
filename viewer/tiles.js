// Partition an unindexed triangle stream once. All tiles share the original
// vertex buffers. Each has a short index list and conservative bounds computed
// from every vertex, including long triangles that span multiple grid cells.
export function tileMesh(T, source) {
  const group = new T.Group();
  const {geometry, material} = source;
  const position = geometry.getAttribute("position");
  const tiles = new Map();
  const size = 1500 / 8;
  const point = new T.Vector3();
  for (let i=0; i<position.count; i+=3) {
    const x = position.getX(i)+position.getX(i+1)+position.getX(i+2);
    const z = position.getZ(i)+position.getZ(i+1)+position.getZ(i+2);
    const key = Math.floor(x/(3*size)) + 64*Math.floor(z/(3*size));
    let tile = tiles.get(key);
    if (!tile) {
      tile = {indices:[], bounds:new T.Box3(), rows:[]};
      tiles.set(key, tile);
    }
    tile.indices.push(i,i+1,i+2);
    for (let j=i; j<i+3; j++) tile.bounds.expandByPoint(point.fromBufferAttribute(position,j));
    if (source.userData.rows?.length) tile.rows.push(source.userData.rows[i/3]);
  }
  for (const {indices,bounds,rows} of tiles.values()) {
    const part = new T.BufferGeometry();
    for (const [name,attribute] of Object.entries(geometry.attributes)) part.setAttribute(name,attribute);
    part.setIndex(indices);
    part.boundingBox = bounds;
    part.boundingSphere = bounds.getBoundingSphere(new T.Sphere());
    const mesh = new T.Mesh(part, material);
    mesh.castShadow = source.castShadow;
    mesh.receiveShadow = source.receiveShadow;
    mesh.userData.rows = rows;
    group.add(mesh);
  }
  group.userData.triangles = position.count/3;
  group.userData.material = material;
  return group;
}
