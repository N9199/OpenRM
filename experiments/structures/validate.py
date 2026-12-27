"""Private survey validation. No imagery or third-party footprints exported."""
from screen import ROOT,Path,json,sys,np,s,get,candidates,scene
from rasterio.features import rasterize
from rasterio import Affine
from PIL import Image,ImageDraw
sys.path.insert(0,str(ROOT/'experiments/aerial'))
from surfaces import score,points,controls,HERE


def run(folder,transfer=None):
    records=get(folder)
    ref=json.loads((folder/'ref.json').read_text())['features']
    labels=json.loads((HERE/'surface-labels.json').read_text())
    for index,k in enumerate(controls):
        d=dict(np.load(folder/(k+'-site.npz')))
        valid=d['valid']
        h,w=valid.shape
        l,t=d['left']-347720,6299180-d['top']
        scope=s.box(l,t,l+w/4,t+h/4)
        bodies,ways=[],[]
        for oid,kind,p in ref:
            if kind=='tree' or len(p)<2:continue
            q=(np.array(p)-[347720,6299180])*[1,-1]
            if kind=='roof':
                if len(q)>3 and p[0]==p[-1]:bodies.append(s.Polygon(q).buffer(0))
            else:ways.append((oid,'route',s.LineString(q)))
        if k=='fau':bodies=[s.Polygon(np.array(r[4])/10).buffer(0) for r in scene['buildings']]
        proposals=[]
        for r in candidates(records,bodies,ways,scope):
            x,y=r['xy']
            u,v=int(4*(x-l)),int(4*(y-t))
            if 0<=u<w and 0<=v<h and valid[v,u]:proposals.append(r)
        y,x=points(valid,index).T
        truth=np.array(list(''.join(labels[k])))
        print(k,'base',score(d['roof'],y,x,truth,'r'))
        strict=[r for r in proposals if r['kind']=='consensus']
        for name,rows in [('loose',proposals),('screened',[r for r in proposals if r['kind'] in ('unconfirmed','consensus')]),('strict',strict)]:
            mask=rasterize([s.Polygon(r['ring']) for r in rows],out_shape=valid.shape,
                           transform=Affine(.25,0,l,0,.25,t)).astype(bool) if rows else np.zeros_like(valid)
            print(name,len(rows),round((mask&valid&~d['roof']).sum()/16,1),score(mask|d['roof'],y,x,truth,'r'))
        if transfer:
            risk=transfer(folder,k,proposals,ways,scope,valid,d["roof"],Affine(.25,0,l,0,.25,t))
            print("route metres inside new roof proposals",risk)
        if not proposals:continue
        # Private inspection sheet, consensus first then the largest other gaps.
        ordered=sorted(proposals,key=lambda r:(r['kind']!='consensus',-r['area']))[:20]
        sheet=Image.new('RGB',(800,160*((len(ordered)+4)//5)))
        base=Image.fromarray(d['a'][:3].transpose(1,2,0))
        for j,r in enumerate(ordered):
            u,v=np.round((np.array(r['xy'])-[l,t])*4).astype(int)
            tile=base.crop((u-80,v-80,u+80,v+80))
            draw=ImageDraw.Draw(tile)
            ring=[tuple(a) for a in (np.array(r['ring'])-[l,t])*4-[u,v]+80]
            draw.line(ring+ring[:1],fill='yellow')
            draw.text((3,3),str(j)+(' *' if r in strict else ''),stroke_width=1,stroke_fill='black')
            sheet.paste(tile,(160*(j%5),160*(j//5)))
        sheet.save(folder/(k+'-gaps.png'))


if __name__=='__main__':run(Path(sys.argv[1]))
