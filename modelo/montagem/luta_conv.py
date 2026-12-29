"""Passa movimentos de outro boneco com o mesmo esqueleto para o Gabrielzinho: a rotação relativa ao repouso é a mesma, o quadril anda na escala das pernas dele."""
import json,sys,numpy as np; from luta import ler
def qm(a,b): x1,y1,z1,w1=np.moveaxis(a,-1,0); x2,y2,z2,w2=np.moveaxis(b,-1,0); return np.stack([w1*x2+x1*w2+y1*z2-z1*y2,w1*y2-x1*z2+y1*w2+z1*x2,w1*z2+x1*y2-y1*x2+z1*w2,w1*w2-x1*x2-y1*y2-z1*z2],-1)
inv=lambda q:q*[-1,-1,-1,1]
def rep(p): return {n['name']:(np.array(n.get('rotation',[0,0,0,1]),float),np.array(n.get('translation',[0,0,0]),float)) for n in ler(p)[0]['nodes'] if n.get('name','').startswith('mixamorig')}
novo=rep(sys.argv[1]); S={}
for origem,js,nomes in((sys.argv[2],sys.argv[3],'Andar Guarda Avancar Recuar Correr Agachar Saltar SaltoLongo Rolar Defender Chute Rasteira Voadora Mergulho Atordoado Cair'.split()),):
    r=rep(origem); D=json.load(open(js)); H='mixamorig:Hips'; e=novo[H][1][1]/r[H][1][1]
    for n in nomes:
        m=D['movimentos'][n]; o={}
        for b,q in m['ossos'].items():
            q=np.array(q,float); q/=np.linalg.norm(q,axis=1)[:,None]; w=qm(np.broadcast_to(novo[b][0],q.shape),qm(np.broadcast_to(inv(r[b][0]),q.shape),q)); o[b]=np.round(w,4).tolist()
        S[n]=dict(quadros=m['quadros'],ciclo=m['ciclo'],ossos=o,quadril=np.round(novo[H][1]+(np.array(m['quadril'])-r[H][1])*e,4).tolist(),rosto=m['rosto'])
json.dump(dict(fps=D['fps'],movimentos=S),open('luta.json','w'),ensure_ascii=False,separators=(',',':')); print(list(S),e)
