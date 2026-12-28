// Independent display groups, Y up, +Z toward viewer. No map registration.
export function surfaces(result) {
  if (result.schema !== 'openrm.hypotheses.1') throw Error('Unknown schema');
  const groups = [];
  function group(kind, views, units) {
    const parts = [];
    groups.push({kind, views, units, parts});
    return (role, x,y,z, w,h,d) => {
      if (![x,y,z,w,h,d].every(Number.isFinite) || Math.min(w,h,d)<=0) throw Error('Bad solid');
      parts.push({role, center:[x,y,z], size:[w,h,d]});
    };
  }
  result.views.forEach(({flight:f, uprights}, i) => {
    if (f) {
      const trial = f.metric?.trial;
      const scaled = trial?.rise>0 && trial.run>0;
      const n = f.rows.length, rise = scaled ? trial.rise : 1;
      const run = scaled ? trial.run : 2;
      const box = group('stairs',[i],scaled?'conditional metres':'unit rise');
      // Convention for display only. Ends and underlying volumes are unobserved.
      const width = rise*(f.span[1]-f.span[0])/(f.rows.at(-1)[0]-f.rows[0][0]);
      for (let j=1;j<=n;j++) {
        const h=j*rise/n;
        box('tread',0,h/2,run*(.5-(j-.5)/n),width,h,run/n);
      }
      for (const {side} of f.screens)
        box('screen',(side==='left'?-1:1)*.51*width,rise/2,0,.02*width,rise,run);
    }
    if (uprights.length>=3) {
      const box = group('spans',[i],'image plane, arbitrary thickness');
      for (const [x,y,u,v] of uprights)
        box('span',(x+u)/2,-(y+v)/2,0,u-x,v-y,1);
    }
  });
  for (const {pair,shape:[w,h,b,offset]} of result.links) {
    const box=group('panel',pair.map(p=>p[0]),'unit width');
    box('face',0,h/2,0,1,h,.035);
    box('strip',0,h-offset-b/2,.023,w,b,.01);
  }
  return groups;
}

export function drawGroup(T, group) {
  const colors = {screen:0xe69a53,tread:0x96c9bc,face:0xadc1ca,strip:0x1862b2,span:0xe69a53};
  const scene = new T.Group();
  for (const {role,size,center} of group.parts) {
    const geo=new T.BoxGeometry(...size);
    const mesh=new T.Mesh(geo,new T.MeshStandardMaterial({color:colors[role]}));
    mesh.add(new T.LineSegments(new T.EdgesGeometry(geo),new T.LineBasicMaterial({color:0x355358})));
    mesh.position.set(...center);
    scene.add(mesh);
  }
  return scene;
}
