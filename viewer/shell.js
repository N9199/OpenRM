import {resolve} from "./model.js";

// One roof per planar cell and just the exposed interval at each shared edge.
// The plan is independent of height edits, layer colors and camera position.
export function exterior(plan,rows,bases,edits,emit,aerial=false){
  const groups=new Map(), candidates=new Map();
  for(const row of rows){
    const id=row[0], key=plan.aliases[id]??id;
    const [height,type]=resolve(row,edits);
    const [base,low]=bases?.[id]??[0,0];
    // OSM height includes the roof. Keep the peak fixed when lowering the eave.
    const rise=Math.min(height*.5,plan.sections?.[id]?.roof?.rise??0);
    const record={row,low,high:base+height-rise,rise,rank:[3,2,1,5,4,1,1][type]};
    const old=groups.get(key);
    if(!old || record.rank>old.rank ||
       (record.rank===old.rank && id<old.row[0]))groups.set(key,record);
    candidates.set(id,key);
  }
  const cells=plan.owners.map((ids,i)=>{
    let top;
    for(const id of ids){
      const candidate=groups.get(candidates.get(id));
      if(candidate && (!top || candidate.high>top.high ||
        (candidate.high===top.high && candidate.rank>top.rank)))top=candidate;
    }
    const cap=aerial && plan.aerialRoofs?.[i];
    const profile=top && plan.profiles?.[i]?.[top.row[0]];
    const field=top && plan.openings?.[top.row[0]];
    if(field?.cap){
      // Render the reviewed hall as an isolated cell with a continuous roof.
      for(const tri of field.cap)
        emit(...tri.map(([x,z])=>[x,top.high,z]),top.row,"#494343");
    }else if(profile){
      const scale=top.rise/plan.sections[top.row[0]].roof.rise;
      for(const tri of profile)
        emit(...tri.map(([x,y,z])=>[x,top.high+y*scale,z]),top.row);
    }else if(top && cap && top.row[0]===cap.way){
      for(const tri of cap.faces)
        emit(...tri.map(([x,rise,z])=>[x,top.high+rise,z]),top.row,"#"+cap.finish);
    }else if(top)for(const tri of plan.roofs[i])
      emit(...tri.map(([x,z])=>[x/10,top.high,z/10]),top.row);
    const opening=top && plan.openings?.[top.row[0]];
    if(opening){
      // A connected passage may span several independently selectable hosts.
      const ceiling=bases ? opening.ceiling : plan.sections[plan.sections[top.row[0]].opening].below.clearance;
      const y=Math.min(top.high,ceiling);
      const pt=([x,z],h)=>[x,h,z];
      // Legacy releases stored closed rings instead of exposed segments.
      const segments=opening.segments??opening.rings.flatMap(ring=>ring.map((a,k)=>[a,ring[(k+1)%ring.length]]));
      for(const [a,b,reveal] of segments){
        emit(pt(a,top.low),pt(b,top.low),pt(b,y),top.row,undefined,reveal);
        emit(pt(a,top.low),pt(b,y),pt(a,y),top.row,undefined,reveal);
      }
      for(const [a,b] of opening.posts??[]){
        emit(pt(a,top.low),pt(b,top.low),pt(b,y),top.row,"#77503f",true);
        emit(pt(a,top.low),pt(b,y),pt(a,y),top.row,"#77503f",true);
      }
      if(y<top.high){
        for(const tri of opening.soffit)emit(...tri.map(q=>pt(q,y)),top.row,opening.cap?"#51403a":undefined);
        for(const [a,b,c] of opening.ribs??[]){
          const at=([x,dy,z])=>[x,y+dy,z];
          emit(at(a),at(b),at(c),top.row,"#855443",true);
        }
      }
      if(opening.upper){
        if(y<top.high)for(const [a,b,reveal] of opening.upper){
          emit(pt(a,y),pt(b,y),pt(b,top.high),top.row,"#a36147",reveal);
          emit(pt(a,y),pt(b,top.high),pt(a,top.high),top.row,"#a36147",reveal);
        }
        return null;
      }
      return {...top,low:y};
    }
    return top;
  });
  for(const [a,b,i,j] of plan.edges){
    let hi=cells[i],lo=cells[j];
    if(!hi || (lo && lo.high>hi.high))[hi,lo]=[lo,hi];
    if(!hi || (lo && hi.high-lo.high<1e-5))continue;
    const y=lo?.high??hi.low;
    if(y>=hi.high)continue;
    const point=([x,z],h)=>[x/10,h,z/10];
    const A=point(a,y), B=point(b,y), C=point(b,hi.high), D=point(a,hi.high);
    emit(A,B,C,hi.row);
    emit(A,C,D,hi.row);
  }
}
