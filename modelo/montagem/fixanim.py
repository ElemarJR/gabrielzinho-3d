"""write the facial (morph weight) tracks straight into the GLB, one key per frame"""
import json,struct,numpy as np
def fix(path,ANIM,FPS=30):
    b=open(path,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); bn=bytearray(b[20+n+8:20+n+8+struct.unpack('<I',b[20+n:24+n])[0]])
    def add(a,typ):
        while len(bn)%4: bn.append(0)
        a=np.asarray(a,'<f4'); j['bufferViews'].append(dict(buffer=0,byteOffset=len(bn),byteLength=a.nbytes)); bn.extend(a.tobytes())
        ac=dict(bufferView=len(j['bufferViews'])-1,componentType=5126,count=a.size,type=typ)
        if len(a) and a.ndim==1: ac.update(min=[float(a.min())],max=[float(a.max())])
        j['accessors'].append(ac); return len(j['accessors'])-1
    for an in j['animations']:
        fn,N,_=ANIM[an['name']]; T=np.arange(N+1); K=[fn(t)[2] for t in T]; ti=add(T/FPS,'SCALAR')
        an['channels']=[c for c in an['channels'] if c['target']['path']!='weights']
        for i,nd in enumerate(j['nodes']):
            if 'mesh' not in nd: continue
            names=(j['meshes'][nd['mesh']].get('extras') or {}).get('targetNames')
            if not names: continue
            W=np.array([[k.get(q,0) for q in names] for k in K],'<f4'); an['samplers'].append(dict(input=ti,output=add(W.ravel(),'SCALAR'),interpolation='LINEAR')); an['channels'].append(dict(sampler=len(an['samplers'])-1,target=dict(node=i,path='weights')))
        # drop samplers nobody uses any more
        use=sorted({c['sampler'] for c in an['channels']}); mp={o:k for k,o in enumerate(use)}; an['samplers']=[an['samplers'][o] for o in use]
        for c in an['channels']: c['sampler']=mp[c['sampler']]
    while len(bn)%4: bn.append(0)
    j['buffers'][0]['byteLength']=len(bn); s=json.dumps(j,separators=(',',':')).encode(); s+=b' '*(-len(s)%4)
    open(path,'wb').write(struct.pack('<4sII',b'glTF',2,12+8+len(s)+8+len(bn))+struct.pack('<I4s',len(s),b'JSON')+s+struct.pack('<I4s',len(bn),b'BIN\0')+bytes(bn))
def check(path):
    b=open(path,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); o=20+n+8
    for an in j['animations']:
        for c in an['channels']:
            nd=j['nodes'][c['target']['node']]
            if c['target']['path']=='weights' and nd['name']=='cabeca':
                a=j['accessors'][an['samplers'][c['sampler']]['output']]; v=j['bufferViews'][a['bufferView']]; w=np.frombuffer(b,'<f4',a['count'],o+v.get('byteOffset',0)+a.get('byteOffset',0)); nm=j['meshes'][nd['mesh']]['extras']['targetNames']; w=w.reshape(-1,len(nm))
                print('TRK',an['name'],len(w),{k:(round(float(w[:,nm.index(k)].min()),2),round(float(w[:,nm.index(k)].max()),2)) for k in('jawOpen','eyeBlinkLeft','mouthFunnel','mouthSmileLeft')})
