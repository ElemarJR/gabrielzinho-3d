"""Monta o Gabrielzinho: malhas prontas (*.npz) + texturas (tx/) + esqueleto, expressões e animações.
uso: python3 montar.py [lo|hi] [pasta de saída]"""
import os,sys; AQUI=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,AQUI); TAG=sys.argv[1] if len(sys.argv)>1 else 'lo'; SAIDA=os.path.join(os.path.abspath(sys.argv[2] if len(sys.argv)>2 else AQUI+'/..'),''); os.makedirs(SAIDA,exist_ok=True)
import rig; rig.TAG=TAG
from anim import *
import fixanim
def costura(o):
    me=o.data
    if not me.uv_layers: return np.zeros(0,int)
    u=np.zeros(len(me.loops)*2); me.uv_layers.active.data.foreach_get('uv',u); u=u.reshape(-1,2); vi=np.zeros(len(me.loops),int); me.loops.foreach_get('vertex_index',vi); lo=np.full((len(me.vertices),2),9.); hi=-lo; np.minimum.at(lo,vi,u); np.maximum.at(hi,vi,u); return np.nonzero((hi-lo).max(1)>2e-4)[0]
if TAG=='lo':
    R_={'cabelo_curto':.34,'mechas':.42,'camiseta':.34,'calca':.36,'braco_E':.28,'braco_D':.28,'tenis_E':.35,'tenis_D':.35,'sola_E':.8,'sola_D':.8,'oculos_armacao':.4,'oculos_hastes':.4,'oculos_rebites':.6,'oculos_lentes':.3}; ob=rig.bind
    def bind(o,arm,K,M):
        ob(o,arm,K,M); r=R_.get(o.name)
        if not r: return
        m=o.modifiers.new('d','DECIMATE'); m.ratio=r; m.use_collapse_triangulate=True; sv=costura(o)
        if len(sv) and o.name!='mechas': g=o.vertex_groups.new(name='_d'); g.add(np.setdiff1d(np.arange(len(o.data.vertices)),sv).tolist(),1.0,'REPLACE'); g.add(sv.tolist(),0.0,'REPLACE'); m.vertex_group='_d'; m.vertex_group_factor=1.0
        bpy.context.view_layer.objects.active=o; o.modifiers.move(len(o.modifiers)-1,0); bpy.ops.object.modifier_apply(modifier='d'); o.data.shade_smooth()
        if '_d' in o.vertex_groups: o.vertex_groups.remove(o.vertex_groups['_d'])
    rig.bind=bind
reset(); O,arm=rig.full(); print('TRIS',sum(len(p.vertices)-2 for o in O.values() for p in o.data.polygons),{n:sum(len(p.vertices)-2 for p in o.data.polygons) for n,o in O.items()},'OSSOS',len(arm.data.bones))
bake_anims(O,arm); name=SAIDA+('gabrielzinho_alta.glb' if TAG=='hi' else 'gabrielzinho_jogo.glb')
bpy.ops.export_scene.gltf(filepath=name,export_format='GLB',export_animation_mode='NLA_TRACKS',export_image_format='AUTO',export_apply=False,export_yup=True,export_morph=True,export_morph_normal=True,export_try_sparse_sk=True,export_skins=True,export_influence_nb=4,export_force_sampling=True,export_optimize_animation_size=True,export_tangents=False,export_extras=False,export_cameras=False,export_lights=False)
fixanim.fix(name,ANIM); fixanim.check(name)
if os.path.exists(AQUI+'/luta.json'): import luta; luta.glb(name)
print('GLB',os.path.getsize(name)/1e6)
if TAG=='hi':
    for tr in arm.animation_data.nla_tracks: tr.mute=tr.name!='Parado'
    for o in O.values():
        if o.type=='MESH' and o.data.shape_keys and o.data.shape_keys.animation_data:
            for tr in o.data.shape_keys.animation_data.nla_tracks: tr.mute=tr.name!='Parado'
    s=bpy.context.scene; s.frame_start=0; s.frame_end=150; cd=bpy.data.cameras.new('Camera'); c=bpy.data.objects.new('Camera',cd); s.collection.objects.link(c); c.location=(0,-6.2,1.0); c.rotation_euler=(np.pi/2,0,0); cd.lens=85; s.camera=c; l=bpy.data.lights.new('Sol','SUN'); l.energy=2.5; lo=bpy.data.objects.new('Sol',l); s.collection.objects.link(lo); lo.rotation_euler=(.8,.2,.5); w=bpy.data.worlds.new('Mundo'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,.98,.95,1); w.node_tree.nodes['Background'].inputs[1].default_value=.8
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=SAIDA+'gabrielzinho.blend',compress=True)
    if os.path.exists(AQUI+'/luta.json'): luta.blend(SAIDA+'gabrielzinho.blend',name)
    print('BLEND',os.path.getsize(SAIDA+'gabrielzinho.blend')/1e6)
