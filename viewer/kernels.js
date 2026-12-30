// Generated with wat2wasm tests/gray.wat. Four RGBA pixels per SIMD operation.
const binary='AGFzbQEAAAABBQFgAX8AAwIBAAUDAQAGBxECBm1lbW9yeQIABGdyYXkAAApaAVgCAX8BewNAIAH9AAQAIQIgASAAaiACQf8B/RH9TiACQRD9rQFB/wH9Ef1O/a4BIAJBB/2tAUH+A/0R/U79rgFBAv2tAf0LBAAgAUEQaiEBIAEgAEkNAAsL';
export async function benchmark(frames,pipeline){
  // Identical packed RGBA -> u32 luminance, including transfers and readback.
  const bytes=frames[0].byteLength,n=bytes/4;
  if(!bytes||bytes%16||bytes>196608||frames.some(x=>x.byteLength!==bytes))throw Error('size');
  const out={},ref=new Uint32Array(n);
  function js(data){
    for(let i=0,j=0;i<n;i++,j+=4)ref[i]=(data[j]+2*data[j+1]+data[j+2])>>2;
    return ref;
  }
  async function measure(name,run){
    const samples=[];
    const stage={flow:0,features:0,geometry:0,fits:0};
    const process=pipeline?.();
    let total=0;
    for(let i=-5;i<frames.length;i++){
      const data=frames[Math.max(i,0)];
      const t=performance.now(),buf=await run(data);
      if(i>=0){
        samples.push(performance.now()-t);
        if(process){
          process({data,width:256,height:192,gray:buf,time:i/30,profile:stage});
          total+=performance.now()-t;
          if(i%8===7)await new Promise(resolve=>setTimeout(resolve,0));
        }
      }
      if(name!=='JS'){
        js(data);
        for(let j=0;j<n;j++)if(buf[j]!==ref[j])throw Error('mismatch');
      }
    }
    if(process){
      const n=frames.length;
      out[name+' total, flujo, rasgos, pose']=[total/n,stage.flow/n,stage.features/n,stage.geometry/stage.fits];
    }
    samples.sort((a,b)=>a-b);
    out[name]=[.5,.95,.99].map(p=>samples[Math.ceil(p*samples.length)-1]);
  }
  await measure('JS',js);
  try{
    const {instance:{exports:{memory,gray}}}=await WebAssembly.instantiate(Uint8Array.from(atob(binary),c=>c.charCodeAt(0)));
    const src=new Uint8Array(memory.buffer,0,bytes),result=new Uint32Array(memory.buffer,bytes,n);
    await measure('SIMD',data=>{src.set(data);gray(bytes);return result});
  }catch(e){out.SIMD=e.message==='mismatch'?'error':'sin acceso'}
  let device;
  try{
    device=await (await navigator.gpu.requestAdapter()).requestDevice();
    const U=GPUBufferUsage;
    const buffer=usage=>device.createBuffer({size:bytes,usage});
    const src=buffer(U.STORAGE|U.COPY_DST),dst=buffer(U.STORAGE|U.COPY_SRC),read=buffer(U.COPY_DST|U.MAP_READ);
    const module=device.createShaderModule({code:`
      @group(0) @binding(0) var<storage, read> src:array<u32>;
      @group(0) @binding(1) var<storage, read_write> dst:array<u32>;
      @compute @workgroup_size(64) fn main(@builtin(global_invocation_id) id:vec3u){
        if(id.x>=arrayLength(&src)){return;}
        let v=src[id.x];
        dst[id.x]=((v&255u)+((v>>7u)&510u)+((v>>16u)&255u))>>2u;
      }`});
    const pipeline=await device.createComputePipelineAsync({layout:'auto',compute:{module,entryPoint:'main'}});
    const group=device.createBindGroup({layout:pipeline.getBindGroupLayout(0),
      entries:[src,dst].map((buffer,binding)=>({binding,resource:{buffer}}))});
    await measure('WebGPU',async data=>{
      device.queue.writeBuffer(src,0,data);
      const encoder=device.createCommandEncoder(),pass=encoder.beginComputePass();
      pass.setPipeline(pipeline);pass.setBindGroup(0,group);pass.dispatchWorkgroups(Math.ceil(n/64));pass.end();
      encoder.copyBufferToBuffer(dst,0,read,0,bytes);device.queue.submit([encoder.finish()]);
      await read.mapAsync(GPUMapMode.READ);
      const result=new Uint32Array(read.getMappedRange().slice(0));read.unmap();return result;
    });
  }catch(e){out.WebGPU=e.message==='mismatch'?'error':'sin acceso'}finally{device?.destroy()}
  return out;
}
