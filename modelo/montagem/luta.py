"""Põe os movimentos da luta (luta.json) nos arquivos prontos, sem tocar em malha nem textura.
   python3 luta.py ../gabrielzinho_jogo.glb ../gabrielzinho_alta.glb ../gabrielzinho.blend
O luta.json sai do eximia FIGHT, com tools/gravar-movimentos.py. Rodar de novo troca os movimentos, não duplica."""
import json,struct,sys,os
import numpy as np
AQUI=os.path.dirname(os.path.abspath(__file__)); D=json.load(open(AQUI+'/luta.json',encoding='utf-8')) if os.path.exists(AQUI+'/luta.json') else dict(fps=30,movimentos={}); FPS=D['fps']; MOV=D['movimentos']
def ler(path):
    b=open(path,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); o=20+n+8; return j,b[o:o+struct.unpack('<I',b[20+n:24+n])[0]]
def limpar(j,bn):
    """tira os movimentos antigos e o que sobrou deles no arquivo"""
    j['animations']=[a for a in j.get('animations',[]) if a['name'] not in MOV]; usa=set()
    for m in j['meshes']:
        for p in m['primitives']: usa|=set(p['attributes'].values())|({p['indices']} if 'indices' in p else set()); [usa.update(t.values()) for t in p.get('targets',[])]
    usa|={s['inverseBindMatrices'] for s in j.get('skins',[]) if 'inverseBindMatrices' in s}
    for a in j['animations']:
        for s in a['samplers']: usa|={s['input'],s['output']}
    na={o:k for k,o in enumerate(sorted(usa))}; j['accessors']=[j['accessors'][o] for o in sorted(usa)]; uv={im['bufferView'] for im in j.get('images',[]) if 'bufferView' in im}
    for a in j['accessors']:
        if 'bufferView' in a: uv.add(a['bufferView'])
        if 'sparse' in a: uv|={a['sparse']['indices']['bufferView'],a['sparse']['values']['bufferView']}
    nv={}; novo=bytearray(); vs=[]
    for o in sorted(uv):
        v=dict(j['bufferViews'][o]); i=v.get('byteOffset',0); 
        while len(novo)%4: novo.append(0)
        v['byteOffset']=len(novo); novo+=bn[i:i+v['byteLength']]; nv[o]=len(vs); vs.append(v)
    j['bufferViews']=vs
    for a in j['accessors']:
        if 'bufferView' in a: a['bufferView']=nv[a['bufferView']]
        if 'sparse' in a:
            for k in('indices','values'): a['sparse'][k]['bufferView']=nv[a['sparse'][k]['bufferView']]
    for im in j.get('images',[]):
        if 'bufferView' in im: im['bufferView']=nv[im['bufferView']]
    for m in j['meshes']:
        for p in m['primitives']:
            p['attributes']={k:na[v] for k,v in p['attributes'].items()}
            if 'indices' in p: p['indices']=na[p['indices']]
            if 'targets' in p: p['targets']=[{k:na[v] for k,v in t.items()} for t in p['targets']]
    for s in j.get('skins',[]):
        if 'inverseBindMatrices' in s: s['inverseBindMatrices']=na[s['inverseBindMatrices']]
    for a in j['animations']:
        for s in a['samplers']: s['input']=na[s['input']]; s['output']=na[s['output']]
    return j,novo
def glb(path):
    j,bn=limpar(*ler(path)); no={n.get('name'):i for i,n in enumerate(j['nodes'])}
    def add(a,typ):
        while len(bn)%4: bn.append(0)
        a=np.asarray(a,'<f4'); j['bufferViews'].append(dict(buffer=0,byteOffset=len(bn),byteLength=a.nbytes)); bn.extend(a.tobytes())
        c=dict(bufferView=len(j['bufferViews'])-1,componentType=5126,count=len(a),type=typ)
        if typ=='SCALAR' and a.ndim==1: c.update(min=[float(a.min())],max=[float(a.max())])
        j['accessors'].append(c); return len(j['accessors'])-1
    t0=add([0.],'SCALAR')
    for nome,m in MOV.items():
        an=dict(name=nome,samplers=[],channels=[]); tt=add(np.arange(m['quadros'])/FPS,'SCALAR')
        def canal(node,cam,ent,sai): an['samplers'].append(dict(input=ent,output=sai,interpolation='LINEAR')); an['channels'].append(dict(sampler=len(an['samplers'])-1,target=dict(node=node,path=cam)))
        for o,q in m['ossos'].items(): q=np.array(q); q/=np.linalg.norm(q,axis=1,keepdims=True); canal(no[o],'rotation',tt if len(q)>1 else t0,add(q,'VEC4'))
        canal(no[next(o for o in m['ossos'] if o.endswith('Hips'))],'translation',tt,add(m['quadril'],'VEC3'))
        for i,nd in enumerate(j['nodes']):
            nm=(j['meshes'][nd['mesh']].get('extras') or {}).get('targetNames') if 'mesh' in nd else None
            if nm: w=np.array([m['rosto'].get(k,[0]*m['quadros']) for k in nm]).T; w=w if w.any() else w[:1]; canal(i,'weights',tt if len(w)>1 else t0,add(w.ravel(),'SCALAR'))
        j['animations'].append(an)
    while len(bn)%4: bn.append(0)
    j['buffers']=[dict(byteLength=len(bn))]; s=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode(); s+=b' '*(-len(s)%4)
    open(path,'wb').write(struct.pack('<4sII',b'glTF',2,12+8+len(s)+8+len(bn))+struct.pack('<I4s',len(s),b'JSON')+s+struct.pack('<I4s',len(bn),b'BIN\0')+bytes(bn)); print(os.path.basename(path),round(os.path.getsize(path)/1e6,2),'MB',[a['name'] for a in j['animations']])
def blend(path,ref=AQUI+'/../gabrielzinho_jogo.glb'):
    """as mesmas faixas no arquivo do Blender, silenciadas como as outras"""
    import bpy; from mathutils import Quaternion,Vector
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path)); arm=next(o for o in bpy.data.objects if o.type=='ARMATURE'); sk=[o for o in bpy.data.objects if o.type=='MESH' and o.data.shape_keys]
    rep={n.get('name'):n for n in ler(ref)[0]['nodes']}; Q=lambda q:Quaternion((q[3],q[0],q[1],q[2])).normalized(); arm.animation_data_create(); [o.data.shape_keys.animation_data_create() for o in sk]
    for dono in [arm]+[o.data.shape_keys for o in sk]:
        for tr in list(dono.animation_data.nla_tracks):
            if tr.name in MOV: ac=[s.action for s in tr.strips]; dono.animation_data.nla_tracks.remove(tr); [bpy.data.actions.remove(a) for a in ac if a]
    def faixa(dono,nome,ac,slot): dono.animation_data.action=None; tr=dono.animation_data.nla_tracks.new(); tr.name=nome; s=tr.strips.new(nome,0,ac); s.action_slot=slot; tr.mute=True
    for nome,m in MOV.items():
        arm.animation_data.action=bpy.data.actions.new(nome)
        for o,q in m['ossos'].items():
            b=arm.pose.bones[o]; b.rotation_mode='QUATERNION'; r=Q(rep[o].get('rotation') or [0,0,0,1]).inverted(); ant=None
            for f,x in enumerate(q):
                v=r@Q(x); v=-v if ant and ant.dot(v)<0 else v; ant=v.copy(); b.rotation_quaternion=v; b.keyframe_insert('rotation_quaternion',frame=f)
            if o.endswith('Hips'):
                for f,x in enumerate(m['quadril']): b.location=r@(Vector(x)-Vector(rep[o]['translation'])); b.keyframe_insert('location',frame=f)
        faixa(arm,nome,arm.animation_data.action,arm.animation_data.action_slot)
        for o in sk:
            K=o.data.shape_keys; K.animation_data.action=bpy.data.actions.new(f'{nome}_{o.name}')
            for kb in K.key_blocks[1:]:
                for f,x in enumerate(m['rosto'].get(kb.name,[0])): kb.value=x; kb.keyframe_insert('value',frame=f)
            faixa(K,nome,K.animation_data.action,K.animation_data.action_slot)
    for b in arm.pose.bones: b.rotation_quaternion=(1,0,0,0); b.location=(0,0,0)
    for o in sk:
        for kb in o.data.shape_keys.key_blocks[1:]: kb.value=0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path),compress=True); print(os.path.basename(path),round(os.path.getsize(path)/1e6,2),'MB',[t.name for t in arm.animation_data.nla_tracks])
if __name__=='__main__':
    for a in sys.argv[1:]: (blend if a.endswith('.blend') else glb)(a)
