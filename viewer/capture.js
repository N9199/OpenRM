// Read a small allowlist from JPEG APP1 in memory. Offsets never leave the segment.
export function capture(buffer){
  try{
    const v=new DataView(buffer);
    if(v.getUint16(0)!==0xffd8)return {};
    for(let p=2;p+4<=v.byteLength;){
      const marker=v.getUint16(p),size=v.getUint16(p+2);
      if(marker===0xffda||marker===0xffd9||size<2||p+2+size>v.byteLength)return {};
      const start=p+4;
      p+=size+2;
      if(marker!==0xffe1||size<16||v.getUint32(start)!==0x45786966||v.getUint16(start+4)!==0)continue;
      const t=new DataView(buffer,start+6,size-8);
      const order=t.getUint16(0),le=order===0x4949;
      const u16=i=>t.getUint16(i,le),u32=i=>t.getUint32(i,le);
      if((!le&&order!==0x4d4d)||u16(2)!==42)return {};
      function read(offset,tag,type,count=1){
        if(!(offset>=8 && offset+2<=t.byteLength))return;
        const n=u16(offset);
        if(offset+2+12*n>t.byteLength)return;
        for(let j=0;j<n;j++){
          const i=offset+2+12*j;
          if(u16(i)!==tag)continue;
          if(count===null){
            count=u32(i+4);
            if(count<1||count>64||u16(i+2)!==type)return "unsupported";
          }
          if(u16(i+2)!==type||u32(i+4)!==count)continue;
          const len=[0,1,1,2,4,8][type]*count,at=len<=4?i+8:u32(i+8);
          if(at+len>t.byteLength)return;
          if(type===2)return String.fromCharCode(...new Uint8Array(buffer,t.byteOffset+at,len)).split("\0")[0];
          if(type===3)return u16(at);
          if(type===4)return u32(at);
          const values=[];
          for(let a=at;a<at+len;a+=8){
            if(!u32(a+4))return;
            values.push(u32(a)/u32(a+4));
          }
          return count===1?values[0]:values;
        }
      }
      const root=u32(4),exif=read(root,0x8769,4),gps=read(root,0x8825,4);
      const out={};
      const day=read(exif,0x9003,2,20)?.slice(0,10).replaceAll(":","-");
      if(/^\d{4}-\d{2}-\d{2}$/.test(day)&&Number.isFinite(Date.parse(day))&&new Date(day).toISOString().slice(0,10)===day)out.day=day;
      function coordinate(tag,positive,negative,max){
        const ref=read(gps,tag,2,2),parts=read(gps,tag+1,5,3);
        if(!parts||!(ref===positive||ref===negative))return;
        const [d,m,s]=parts,value=d+m/60+s/3600;
        if(m<60&&s<60&&value<=max)return ref===negative?-value:value;
      }
      const lat=coordinate(1,"N","S",90),lon=coordinate(3,"E","W",180);
      const datum=read(gps,18,2,null);
      if(lat!=null&&lon!=null&&(!datum||/^WGS[ -]?84$/i.test(datum)))out.position=[lon,lat];
      const bearing=read(gps,17,5),ref=read(gps,16,2,2),accuracy=read(gps,31,5);
      if(bearing<360 && (ref==="T"||ref==="M"))Object.assign(out,{bearing,ref});
      if(accuracy>0)out.accuracy=accuracy;
      const mm=read(exif,0x920a,5),eq=read(exif,0xa405,3);
      if(mm>0)out.mm=mm;
      if(eq>0)out.eq=eq;
      return out;
    }
  }catch{/* Invalid metadata must not prevent manual annotation. */}
  return {};
}
export const captureDay=buffer=>capture(buffer).day??null;
