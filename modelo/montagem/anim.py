from rig import *
FPS=30
def clear(arm): 
    for b in arm.pose.bones: b.rotation_mode='QUATERNION'; b.rotation_quaternion=(1,0,0,0); b.location=(0,0,0)
def lerp(ks,t):
    """ks: list of (frame, value(tuple)) smooth interpolation"""
    fr=[k for k,_ in ks]; v=np.array([np.atleast_1d(k) for _,k in ks],float); i=np.clip(np.searchsorted(fr,t,side='right')-1,0,len(fr)-2); u=np.clip((t-fr[i])/(fr[i+1]-fr[i]),0,1); u=u*u*(3-2*u); return v[i]*(1-u)+v[i+1]*u
REST=dict(LeftArm=(0,4,0),RightArm=(0,-4,0))
def blink(t,at): return max([np.exp(-((t-a)/2.3)**4) for a in at]+[0])
def idle(t,N=150):
    w=2*np.pi*t/N; br=np.sin(2*w); P_={'Spine1':(-.8*br,0,0),'Spine2':(-1.0*br,0,0),'Neck':(.9*br,0,0),'Head':(1.0*np.sin(w),1.2*np.sin(w+1),6*np.sin(w)*.9),'LeftArm':(1.2*br,1.5+.8*br,0),'RightArm':(1.2*br,-1.5-.8*br,0),'LeftForeArm':(-4-1.5*br,0,0),'RightForeArm':(-4-1.5*br,0,0),'Hips':(0,.8*np.sin(w),0),'LeftEye':(0,0,-5*np.sin(w)),'RightEye':(0,0,-5*np.sin(w))}
    b=blink(t,(38,104)); return P_,(0,0,.4*br),dict(eyeBlinkLeft=b,eyeBlinkRight=b,browInnerUp=.10+.10*np.sin(w),mouthSmileLeft=.12+.1*np.sin(w+2),mouthSmileRight=.12+.1*np.sin(w+2))
def wave(t,N=90):
    e=float(lerp([(0,0),(16,1),(72,1),(90,0)],t)[0]); sw=np.sin((t-16)/56*2*np.pi*3.0)*float(lerp([(0,0),(18,1),(66,1),(76,0),(90,0)],t)[0])
    f=e; P_={'RightShoulder':(0,7*e,0),'RightArm':(-16*e,44*e,0),'RightForeArm':((0,0,-46*e),(-10*e,(108+13*sw)*e,0)),'RightHand':((0,0,-40*e),(0,9*sw*e,0)),'Head':(0,4*e+1.0*sw,-5*e),'Spine2':(0,-4*e,0),'LeftForeArm':(-6,0,0),'LeftArm':(0,2,0)}
    for n in('Index','Middle','Ring','Pinky'): 
        for k in(1,2,3): P_[f'RightHand{n}{k}']=(0,[14,24,24][k-1]*e,0)
    b=blink(t,(8,80)); return P_,(0,0,0),dict(mouthSmileLeft=.75*e,mouthSmileRight=.75*e,browOuterUpLeft=.6*e,browOuterUpRight=.6*e,browInnerUp=.5*e,eyeBlinkLeft=b,eyeBlinkRight=b,jawOpen=.62*e,eyeSquintLeft=.25*e,eyeSquintRight=.25*e)
def walk(t,N=32):
    w=2*np.pi*t/N; P_={}
    for S_,ph in(('Left',0),('Right',np.pi)):
        a=w+ph; hip=-23*np.sin(a)-3; kn=6+38*np.clip(np.sin(a+1.25+np.pi*0),0,1)**1.4*(np.cos(a)>-.35 or 1); kn=6+40*max(0,np.cos(a-.15))**1.5
        P_[S_+'UpLeg']=(hip,0,0); P_[S_+'Leg']=(kn,0,0); P_[S_+'Foot']=(-(hip+kn)*.75-6*np.sin(a),0,0); P_[S_+'ToeBase']=(-18*max(0,-np.sin(a-.45))**2,0,0)
        sg=1 if S_=='Left' else -1; P_[S_+'Arm']=(17*np.sin(a)+4,-1.5*sg,0); P_[S_+'ForeArm']=(-6+7*np.sin(a),0,-3*sg); P_[S_+'Hand']=(3*np.sin(a-.6),0,0)
    P_['Hips']=(2,2.0*np.sin(w),5*np.sin(w)); P_['Spine1']=(0,-1.5*np.sin(w),-5*np.sin(w)); P_['Spine2']=(0,-1*np.sin(w),-5*np.sin(w)); P_['Head']=(-1,0,4*np.sin(w)); b=0
    return P_,(0,0,5.0*abs(np.cos(w))-5.5),dict(mouthSmileLeft=.25,mouthSmileRight=.25)
def talk(t,N=120):
    w=2*np.pi*t/N; en=float(lerp([(0,0),(6,1),(112,1),(120,0)],t)[0]); s1=max(0,np.sin(w*9)*.6+.4*np.sin(w*14+1))*en; s2=max(0,np.sin(w*5+2))*en; g=float(lerp([(0,0),(18,1),(48,.75),(66,1),(100,.7),(120,0)],t)[0]); q=np.sin(w*4)*en
    g2=float(lerp([(0,0),(28,.55),(52,1),(84,.45),(104,.8),(120,0)],t)[0]); q2=np.sin(w*4+1.9)*en
    P_={'Head':(3*np.sin(w*3)*en,2*np.sin(w*2)*en,7*np.sin(w*2+.6)*en),'Spine2':(0,0,3*np.sin(w)*en),
        'LeftArm':(-15*g2,-5*g2,0),'LeftForeArm':(-66*g2-9*q2,0,10*g2+5*q2),'LeftHand':(6*q2,0,38*g2),
        'RightArm':(-18*g,6*g,0),'RightForeArm':(-74*g+10*q,0,-12*g-6*q),'RightHand':(-7*q,0,-42*g)}
    for S_,sg,gg in(('Left',-1,g2),('Right',1,g)):
        for n in('Index','Middle','Ring','Pinky'):
            for k in(1,2,3): P_[f'{S_}Hand{n}{k}']=(0,sg*[6,12,12][k-1]*gg,0)
    b=blink(t,(26,74,108)); return P_,(0,0,0),dict(jawOpen=.55*s1,mouthFunnel=.55*s2*(1-s1),mouthSmileLeft=.25*en,mouthSmileRight=.25*en,mouthLowerDownLeft=.3*s1,mouthLowerDownRight=.3*s1,browInnerUp=.45*max(0,np.sin(w*3))*en,browOuterUpLeft=.35*max(0,np.sin(w*3))*en,browOuterUpRight=.35*max(0,np.sin(w*3))*en,eyeBlinkLeft=b,eyeBlinkRight=b)
ANIM={'Parado':(idle,150,3),'Acenar':(wave,90,2),'Andar':(walk,32,1),'Falar':(talk,120,2)}
def apply(O,arm,fn,t):
    clear(arm); P_,loc_,K=fn(t); pose(arm,P_); hb=arm.pose.bones[PRE+'Hips']; hb.location=hb.bone.matrix_local.to_3x3().inverted()@(Vector(loc_)*S_CALE); keys(O,**K)
def bake_anims(O,arm):
    sk=[o for o in O.values() if o.type=='MESH' and o.data.shape_keys]
    bpy.context.scene.render.fps=FPS
    for name,(fn,N,st) in ANIM.items():
        arm.animation_data_create(); arm.animation_data.action=bpy.data.actions.new(name)
        for o in sk: o.data.shape_keys.animation_data_create(); o.data.shape_keys.animation_data.action=bpy.data.actions.new(name+'_'+o.name)
        used=set(); 
        for t in range(0,N,max(st*10,1)): used|=set(fn(t)[0])
        ku=set(); 
        for t in range(0,N,7): ku|=set(fn(t)[2])
        last={}
        for t in list(range(0,N,st))+[N]:
            apply(O,arm,fn,t)
            for b in arm.pose.bones:
                n=b.name[len(PRE):]
                if n in used:
                    q=b.rotation_quaternion
                    if n in last and last[n].dot(q)<0: b.rotation_quaternion=-q
                    last[n]=b.rotation_quaternion.copy(); b.keyframe_insert('rotation_quaternion',frame=t)
                elif t==0: b.keyframe_insert('rotation_quaternion',frame=0)
            arm.pose.bones[PRE+'Hips'].keyframe_insert('location',frame=t)
            for o in sk:
                for kb in o.data.shape_keys.key_blocks[1:]:
                    if kb.name in ku or t==0: kb.keyframe_insert('value',frame=t)
        for ad in [arm.animation_data]+[o.data.shape_keys.animation_data for o in sk]:
            a=ad.action; slot=ad.action_slot; ad.action=None; tr=ad.nla_tracks.new(); tr.name=name; s_=tr.strips.new(name,0,a); 
            try: s_.action_slot=slot
            except Exception: pass
            tr.mute=True
    clear(arm); keys(O)
if __name__=='__main__':
    reset(); O,M,arm=full()
    for m in('head','arm'): M[m].node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value=0
    stage((300,430),8); s=bpy.context.scene; i=0
    for nm,fr,az in(('Acenar',(12,30,45),12),('Andar',(0,8,16,24),60),('Falar',(20,34,60),-20)):
        for t in fr: apply(O,arm,ANIM[nm][0],t); cam(az,(0,765,530),960,4); shot(f'n_{i}.png'); i+=1
