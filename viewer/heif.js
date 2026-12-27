// HEIF item addressing (ISO BMFF). Decode pixels only with the browser's own codecs.
export function isHeif(buffer){
  const v=new DataView(buffer);
  if(v.byteLength<16||v.getUint32(4)!==0x66747970)return false;
  for(let i=8;i+4<=Math.min(v.getUint32(0),v.byteLength,256);i+=4){
    if(i===12)continue;
    const brand=String.fromCharCode(...new Uint8Array(buffer,i,4));
    if(["heic","heix","hevc","hevx","mif1","msf1"].includes(brand))return true;
  }
  return false;
}

export function heifExif(buffer){
  const v=new DataView(buffer);
  function reader(start,end){
    let p=start;
    return n=>{
      if(n>8||p+n>end)throw RangeError("Invalid HEIF field");
      let val=0;
      while(n--)val=val*256+v.getUint8(p++);
      if(!Number.isSafeInteger(val))throw RangeError("HEIF offset");
      return val;
    };
  }
  function boxes(start,end){
    const list=[];
    for(let p=start;p+8<=end;){
      if(list.length>=16384)throw RangeError("HEIF box count");
      const read=reader(p,end);
      let size=read(4);
      const type=String.fromCharCode(...new Uint8Array(buffer,p+4,4));
      read(4);
      const header=size===1?16:8;
      if(size===1)size=read(8);
      else if(!size)size=end-p;
      if(size<header||size>end-p)throw RangeError("HEIF box bounds");
      list.push({type,start:p+header,end:p+size});
      p+=size;
    }
    return list;
  }
  const meta=boxes(0,v.byteLength).find(b=>b.type==="meta");
  if(!meta)return;
  const children=boxes(meta.start+4,meta.end);
  const find=t=>children.find(b=>b.type===t);
  const info=find("iinf"),loc=find("iloc"),data=find("idat");
  if(!info||!loc)return;
  const ids=[];
  for(const entry of boxes(info.start+(v.getUint8(info.start)?8:6),info.end)){
    if(entry.type!=="infe")continue;
    const r=reader(entry.start,entry.end),version=r(1);
    if(version!==2&&version!==3)continue;
    r(3);
    const id=r(version===2?2:4);
    if(r(2)===0&&r(4)===0x45786966)ids.push(id);
  }
  // Ambiguous metadata must not silently assign another camera's position.
  if(ids.length!==1)return;
  const read=reader(loc.start,loc.end),version=read(1);
  if(version>2)return;
  read(3);
  const sizes=read(1),extra=read(1),count=read(version===2?4:2);
  if(count>16384)return;
  for(let j=0;j<count;j++){
    const id=read(version===2?4:2),method=version?read(2)&15:0,ref=read(2);
    const base=read(extra>>4),n=read(2),parts=[];
    let total=0;
    for(let i=0;i<n;i++){
      if(version)read(extra&15);
      const offset=read(sizes>>4),length=read(sizes&15);
      if(id!==ids[0])continue;
      if(ref||method>1||(method===1&&!data)||!length||n>256)return;
      const start=(method?data.start:0)+base+offset;
      total+=length;
      if(total>4*1024*1024||start+length>(method?data.end:v.byteLength))return;
      parts.push(new Uint8Array(buffer,start,length));
    }
    if(!parts.length)continue;
    const bytes=new Uint8Array(total);
    let pos=0;
    for(const part of parts){bytes.set(part,pos);pos+=part.length;}
    const skip=4+new DataView(bytes.buffer).getUint32(0);
    if(skip+8<=total)return new DataView(bytes.buffer,skip);
  }
}

export async function openPhoto(file,bytes){
  const heif=isHeif(bytes);
  const source=heif&&!/^image\/hei[cf]$/i.test(file.type)?file.slice(0,file.size,"image/heic"):file;
  // Safari can display HEIC via HTMLImageElement even when ImageBitmap fails.
  if(!heif&&typeof createImageBitmap==="function"){
    try{return await createImageBitmap(source,{imageOrientation:"from-image"});}catch{}
  }
  const url=URL.createObjectURL(source);
  try{
    const image=new Image();
    image.src=url;
    await image.decode();
    if(!image.naturalWidth||!image.naturalHeight)throw Error("Empty photo");
    return {width:image.naturalWidth,height:image.naturalHeight,image,close:()=>{image.removeAttribute("src");}};
  }finally{URL.revokeObjectURL(url);}
}
