import {surfaces} from './surfaces.mjs';

// The frozen generator receives an independent projection of the evidence.
// The raw estimates remain available to the reviewer.
export function reviewSurfaces(result) {
  if (result.schema !== 'openrm.constrained.1') throw Error('Missing assessment');
  const views = result.views.map(v => ({
    flight: v.flight && {...v.flight, metric: v.flight.scale?.status === 'conditional' ? v.flight.metric : null},
    uprights: v.structure.filter(s=>s.status==='candidate').map(s=>s.box),
  }));
  const links=result.links.filter(l=>result.tracks.some(t=>t.status==='candidate' &&
    l.pair.every(([i,j])=>t.members.some(([a,b])=>a===i && b===j))));
  return surfaces({schema:'openrm.hypotheses.1',views,links}).map(group=>{
    const scale=group.kind==='stairs' ? result.views[group.views[0]].flight.scale : null;
    return {...group,scale,placement:'unregistered',mapEligible:false,
      parts:group.parts.map(p=>({...p,status:'candidate',scale:scale?.status??'withheld'}))};
  });
}
