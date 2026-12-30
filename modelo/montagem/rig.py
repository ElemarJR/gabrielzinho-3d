"""esqueleto (54 ossos, nomes do Mixamo), pesos, expressões com nomes do ARKit e materiais do Gabrielzinho"""
import bpy,numpy as np,json,os
from mathutils import Vector,Matrix,Euler
AQUI=os.path.dirname(os.path.abspath(__file__)); PRE='mixamorig:'; S=S_CALE=.002; TAG='lo'
P=lambda v:(np.asarray(v,float).reshape(-1,3)*[1,1,-1]+[0,-765,960])*S      # medidas da ficha -> metros
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1)); gs=lambda d,s:np.exp(-(d/s)**2)
OS=json.load(open(AQUI+'/ossos.json')); L=lambda n:np.load(f'{AQUI}/{n}.npz')
def armature():
    a=bpy.data.armatures.new('Esqueleto'); o=bpy.data.objects.new('Gabrielzinho',a); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
    for n,(h,t,_) in OS.items(): b=a.edit_bones.new(PRE+n); b.head=Vector(P([h])[0]); b.tail=Vector(P([t])[0])
    for n,(_,_,p) in OS.items():
        b=a.edit_bones[PRE+n]
        if p: b.parent=a.edit_bones[PRE+p]; b.use_connect=(b.head-b.parent.tail).length<1e-5
        d=(b.tail-b.head).normalized(); b.align_roll(Vector((0,-1,0)) if abs(d.y)<.8 else Vector((0,0,1)))
    bpy.ops.object.mode_set(mode='OBJECT'); a.display_type='OCTAHEDRAL'; o.show_in_front=True
    grp={'Tronco':[n for n in OS if not n.startswith(('Left','Right'))],'Braços':[n for n in OS if any(k in n for k in('Shoulder','Arm')) or n.endswith('Hand')],'Dedos':[n for n in OS if 'Hand' in n and not n.endswith('Hand')],'Pernas':[n for n in OS if any(k in n for k in('Leg','Foot','Toe'))],'Olhos':[n for n in OS if 'Eye' in n]}
    for g,l in grp.items(): c=a.collections.new(g); [c.assign(a.bones[PRE+n]) for n in l]
    return o
def bind(o,arm,K,M):
    M=np.array(M,float); M[M<.004]=0
    if M.shape[1]>4: th=np.sort(M,1)[:,-4][:,None]; M=np.where(M>=th,M,0)
    M/=np.maximum(M.sum(1),1e-9)[:,None]
    for i,k in enumerate(K):
        nz=np.nonzero(M[:,i]>0)[0]
        if len(nz)==0: continue
        g=o.vertex_groups.new(name=PRE+k.split(':')[-1]); vals=np.round(M[nz,i],3)
        for u in np.unique(vals): g.add(nz[vals==u].tolist(),float(u),'REPLACE')
    o.parent=arm; m=o.modifiers.new('Esqueleto','ARMATURE'); m.object=arm
solido=lambda o,arm,b: bind(o,arm,[b],np.ones((len(o.data.vertices),1)))
def addkeys(o,D):
    o.shape_key_add(name='Basis',from_mix=False); n=len(o.data.vertices); b=np.zeros(n*3); o.data.vertices.foreach_get('co',b)
    for k,d in D.items(): kb=o.shape_key_add(name=k,from_mix=False); kb.data.foreach_set('co',b+(np.c_[d[:,0],d[:,1],-d[:,2]]*S).ravel()); kb.value=0
def pose(arm,D):
    for n,e in D.items():
        b=arm.pose.bones[PRE+n]; b.rotation_mode='QUATERNION'; R=Matrix.Identity(3)
        for q in (e if np.ndim(e)==2 else [e]): R=Euler([np.deg2rad(k) for k in q],'XYZ').to_matrix()@R
        m=b.bone.matrix_local.to_3x3(); b.rotation_quaternion=(m.inverted()@R@m).to_quaternion()
def keys(O,**k):
    for o in O.values():
        if o.type=='MESH' and o.data.shape_keys:
            for kb in o.data.shape_keys.key_blocks[1:]: kb.value=k.get(kb.name,0)
TS=dict(lo=dict(cabeca=2048,casquete=2048,mechas=2048,olho=1024),hi={})
def img(n,cs,nome):
    f=f'{AQUI}/tx/{n}.jpg'; i=bpy.data.images.load(f,check_existing=True); i.name=nome; i.colorspace_settings.name=cs; s=TS[TAG].get(n)
    if s and i.size[0]>s: i.scale(s,i.size[1]*s//i.size[0]); i.pack()
    return i
_m={}
def cor(nome,rgb,rough=.5,metal=0,alpha=1,spec=.5):
    if nome in _m: return _m[nome]
    m=_m[nome]=bpy.data.materials.new(nome); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*rgb,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Alpha'].default_value=alpha; b.inputs['Specular IOR Level'].default_value=spec
    if alpha<1: m.surface_render_method='BLENDED'
    return m
def tex(n,nome,rough=.75,spec=.0,nrm=False,orm=False,forca=1.):
    if nome in _m: return _m[nome]
    m=_m[nome]=bpy.data.materials.new(nome); m.use_nodes=True; t=m.node_tree; b=t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=spec
    no=lambda k,cs:(lambda i:(setattr(i,'image',img(k,cs,f'{nome}_{k.split("_")[-1] if "_" in k else "col"}')),i)[1])(t.nodes.new('ShaderNodeTexImage')); t.links.new(no(n,'sRGB').outputs[0],b.inputs['Base Color'])
    if nrm: nm=t.nodes.new('ShaderNodeNormalMap'); nm.inputs[0].default_value=forca; t.links.new(no(n+'_nrm','Non-Color').outputs[0],nm.inputs[1]); t.links.new(nm.outputs[0],b.inputs['Normal'])
    if orm:
        s=t.nodes.new('ShaderNodeSeparateColor'); t.links.new(no(n+'_orm','Non-Color').outputs[0],s.inputs[0]); t.links.new(s.outputs[1],b.inputs['Roughness']); t.links.new(s.outputs[2],b.inputs['Metallic']); g=bpy.data.node_groups.get('glTF Material Output') or bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
        if not g.interface.items_tree: g.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat'); g.nodes.new('NodeGroupInput')
        gn=t.nodes.new('ShaderNodeGroup'); gn.node_tree=g; t.links.new(s.outputs[0],gn.inputs[0])
    return m
def fora(v,f):
    """vira as faces para fora (o eixo vertical da ficha é invertido)"""
    q=v[f]; n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]); 
    if f.shape[1]==4: n=np.cross(q[:,2]-q[:,0],q[:,3]-q[:,1])
    return (n*(q.mean(1)-v.mean(0))).sum()>0
def malha(nome,v,f,uv,m,cols=None,nor=None):
    v=np.asarray(v,float); f=np.asarray(f); w=P(v)
    if not fora(w,f): f=f[:,::-1]; uv=uv[:,::-1] if uv is not None else None
    fl=[];U=[];sel=[]
    for i,q in enumerate(f.tolist()):
        d={}; [d.setdefault(a,k) for k,a in enumerate(q)]
        if len(d)<3: continue
        fl.append(tuple(d)); sel.append(i)
        if uv is not None: U+=[uv[i,k] for k in d.values()]
    me=bpy.data.meshes.new(nome); me.from_pydata(w.tolist(),[],fl)
    if uv is not None: l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.array(U,np.float32).ravel())
    me.update(); o=bpy.data.objects.new(nome,me); bpy.context.scene.collection.objects.link(o); me.shade_smooth(); me.materials.append(m)
    if nor is not None: q=np.asarray(nor,float)*[1,1,-1]; me.normals_split_custom_set_from_vertices((q/np.linalg.norm(q,axis=1)[:,None]).tolist())      # normais da escultura, antes de reduzir
    return o
def partes(v,f,uv):
    """mechas: cada uma vira para fora por conta própria"""
    m=int(f.max())+1; k=np.zeros(m,int); q=np.unique(f[:,0]//PASSO); F=f.copy(); U=uv.copy(); w=P(v)
    for a in q:
        z=np.nonzero(f[:,0]//PASSO==a)[0]; g=f[z]; b=a*PASSO
        if not fora(w[b:b+PASSO],g-b): F[z]=g[:,::-1]; U[z]=uv[z][:,::-1]
    return F,U
PASSO=15*26
def W_cabeca(v): x,y,r=v.T; h=1-ss(380,412,r); h=np.maximum(h,ss(735,712,y)*ss(400,392,r)); lo=ss(406,430,r)*(1-h); return ['Head','Spine2','Neck'],np.c_[h,lo,1-h-lo]
def olho(s,na=48,nt=28):
    c=np.array([39.3*s,690.,257.]); R=24.5; ex,er=35.4*s,257.9; d=np.array([ex-c[0],0,er-c[2]]); d[1]=-np.sqrt(R*R-d[0]**2-d[2]**2); n=d/R; b=np.array([0,0,1.])-n*n[2]; b/=np.linalg.norm(b); a=np.cross(b,n); a=a if a[0]>0 else -a; V=[];U=[]
    for i in range(nt+1):
        t=np.pi*i/nt; r=min(2*t/np.pi,1)
        for k in range(na): p=2*np.pi*k/na; V.append(c+R*(np.cos(t)*n+np.sin(t)*(np.cos(p)*a+np.sin(p)*b))); U.append((.25+.5*(s>0)+.2495*r*np.cos(p),.5-.499*r*np.sin(p)))
    V=np.array(V);U=np.array(U); f=np.array([(i*na+k,(i+1)*na+k,(i+1)*na+(k+1)%na,i*na+(k+1)%na) for i in range(nt) for k in range(na)]); return V,f,U[f]
K_JAW=.80
def full():
    _m.clear(); O={}; arm=armature(); C=L('corpo'); g=lambda n:(C[n+'_v'],C[n+'_f'],C[n+'_uv'],[str(k) for k in C[n+'_g']],C[n+'_w'])
    def D(o,v): d=L(o); return {str(k):q.astype(float)*(K_JAW if str(k)=='jawOpen' else 1) for k,q in zip(d['names'],d['d'])}
    h=L('head_fin'); v=h['v']; o=O['cabeca']=malha('cabeca',v,h['f'],h['uv'],tex('cabeca','pele_cabeca',.78,nrm=True,forca=.8)); bind(o,arm,*W_cabeca(v)); addkeys(o,D('head_keys',v))
    d=L('casquete'); o=O['cabelo_curto']=malha('cabelo_curto',d['v'],d['f'],d['uv'],tex('casquete','cabelo_curto',.7,.06,nrm=True),nor=d['n']); solido(o,arm,'Head'); o.data.materials[0].use_backface_culling=True      # cabelo culling: não aparece por dentro da boca
    d=L('orelha')
    for s,k in((1,'E'),(-1,'D')): o=O['orelha_'+k]=malha('orelha_'+k,d['v']*[s,1,1],d['f'],d['uv'],tex('orelha','pele_orelha',.78),nor=d['n']*[s,1,1]); solido(o,arm,'Head')
    d=L('oculos'); pr=cor('oculos_preto',(.0055,.005,.005),.3,spec=.5)
    for n,k,m in(('oculos_armacao','armacao',pr),('oculos_hastes','hastes',pr),('oculos_rebites','rebites',cor('metal',(.80,.79,.77),.25,1)),('oculos_lentes','lentes',cor('oculos_lente',(1,1,1),.05,alpha=.045,spec=.2))): o=O[n]=malha(n,d[k+'_v'],d[k+'_f'],None,m); solido(o,arm,'Head')
    for n,m,kw in(('camiseta','camiseta',dict(spec=.05)),('calca','jeans',dict(spec=.05))): v,f,u,gn,w=g(n); o=O[n]=malha(n,v,f,u,tex(n,m,rough=.85,nrm=True,**kw),nor=C[n+'_n'] if n+'_n' in C else None); bind(o,arm,gn,w)
    for n,m,sp in(('braco','pele_bracos',.0),('tenis','tenis_couro',.12),('sola','tenis_sola',.2)):
        v,f,u,gn,w=g(n)
        for s,k in((1,'E'),(-1,'D')): o=O[f'{n}_{k}']=malha(f'{n}_{k}',v*[s,1,1],f,u,tex(n,m,rough=.75 if n=='braco' else .5,spec=sp,nrm=n=='tenis')); bind(o,arm,[q if s>0 else q.replace('Left','#').replace('Right','Left').replace('#','Right') for q in gn],w)
    for n,m in(('cadarco',cor('tenis_cadarco',(.036,.034,.034),.8,spec=.12)),('ilhos',_m['metal'])):      # cadarços e ilhoses em volume
        v,f,gn,w=C[n+'_v'],C[n+'_f'],[str(k) for k in C[n+'_g']],C[n+'_w']
        for s,k in((1,'E'),(-1,'D')): o=O[f'{n}_{k}']=malha(f'{n}_{k}',v*[s,1,1],f,None,m); bind(o,arm,[q if s>0 else q.replace('Left','#').replace('Right','Left').replace('#','Right') for q in gn],w)
    for s,k,b in((1,'E','Left'),(-1,'D','Right')): o=O['olho_'+k]=malha('olho_'+k,*olho(s),tex('olho','olho',.32,.12)); solido(o,arm,b+'Eye')
    d=L('cilios'); o=O['cilios']=malha('cilios',d['v'],d['f'],None,cor('cilios',(.012,.008,.007),.7,spec=.1)); solido(o,arm,'Head'); addkeys(o,D('cilios',d['v']))
    for n,k,m in(('dentes','tooth_ict',tex('dentes','dentes',.35,.25)),('gengiva','gum_ict',tex('lingua','lingua',.5,.2))):      # a cor escurece para o fundo da boca
        d=L(k); y=np.clip((d['v'][:,1]-632)/62,.02,.98); o=O[n]=malha(n,d['v'],d['f'],np.stack([y,0*y+.5],1)[d['f']],m); solido(o,arm,'Head'); addkeys(o,D(k,d['v']))
    return O,arm
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
