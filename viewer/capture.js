// Read only DateTimeOriginal in JPEG APP1. Never follow GPS or MakerNote pointers.
export function captureDay(buffer){
  try{
    const v=new DataView(buffer);
    if(v.getUint16(0)!==0xffd8)return null;
    for(let p=2;p+4<=v.byteLength;){
      const marker=v.getUint16(p),size=v.getUint16(p+2);
      if(marker===0xffda||marker===0xffd9||size<2||p+2+size>v.byteLength)return null;
      const start=p+4;
      p+=size+2;
      if(marker!==0xffe1||size<16||v.getUint32(start)!==0x45786966||v.getUint16(start+4)!==0)continue;
      const t=new DataView(buffer,start+6,size-8);
      const order=t.getUint16(0),le=order===0x4949;
      const u16=i=>t.getUint16(i,le),u32=i=>t.getUint32(i,le);
      if((!le&&order!==0x4d4d)||u16(2)!==42)return null;
      function find(offset,tag,type,count){
        if(offset<8)return null;
        const n=u16(offset);
        for(let j=0;j<n;j++){
          const i=offset+2+12*j;
          if(u16(i)===tag&&u16(i+2)===type&&u32(i+4)===count)return u32(i+8);
        }
        return null;
      }
      const exif=find(u32(4),0x8769,4,1);
      if(!exif)return null;
      const pos=find(exif,0x9003,2,20);
      if(!pos||pos+20>t.byteLength)return null;
      const day=String.fromCharCode(...new Uint8Array(buffer,t.byteOffset+pos,10)).replaceAll(":","-");
      if(/^\d{4}-\d{2}-\d{2}$/.test(day)&&new Date(day).toISOString().slice(0,10)===day)return day;
    }
  }catch{/* Missing or malformed metadata must not block annotation. */}
  return null;
}
