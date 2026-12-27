import {resolve} from "./model.js";

// One roof per planar cell and just the exposed interval at each shared edge.
// The plan is independent of height edits, layer colors and camera position.
export function exterior(plan,rows,bases,edits,emit,aerial=false){
  const groups=new Map(), candidates=new Map();
  for(const row of rows){
    const id=row[0], key=plan.aliases[id]??id;
    const [height,type]=resolve(row,edits);
    const [base,low]=bases?.[id]??[0,0];
    const record={row,low,high:base+height,rank:[3,2,1,5,4][type]};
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
    if(top && cap && top.row[0]===cap.way){
      for(const tri of cap.faces)
        emit(...tri.map(([x,rise,z])=>[x,top.high+rise,z]),top.row,"#"+cap.finish);
    }else if(top)for(const tri of plan.roofs[i])
      emit(...tri.map(([x,z])=>[x/10,top.high,z/10]),top.row);
    return top;
  });
  for(const [a,b,i,j] of plan.edges){
    let hi=cells[i],lo=cells[j];
    if(!hi || (lo && lo.high>hi.high))[hi,lo]=[lo,hi];
    if(!hi || (lo && hi.high-lo.high<1e-5))continue;
    const y=lo?.high??hi.low;
    const point=([x,z],h)=>[x/10,h,z/10];
    const A=point(a,y), B=point(b,y), C=point(b,hi.high), D=point(a,hi.high);
    emit(A,B,C,hi.row);
    emit(A,C,D,hi.row);
  }
}
