import json,struct,numpy as np
def qmul(a,b):
    ax,ay,az,aw=np.moveaxis(np.asarray(a),-1,0); bx,by,bz,bw=np.moveaxis(np.asarray(b),-1,0)
    return np.stack([aw*bx+ax*bw+ay*bz-az*by,aw*by-ax*bz+ay*bw+az*bx,aw*bz+ax*by-ay*bx+az*bw,aw*bw-ax*bx-ay*by-az*bz],-1)
def qinv(a): return np.asarray(a)*np.array([-1,-1,-1,1.])
def qrot(q,v):
    v=np.asarray(v,float); return qmul(qmul(q,np.concatenate([v,np.zeros(v.shape[:-1]+(1,))],-1)),qinv(q))[...,:3]
def norm(q): return q/np.linalg.norm(q,axis=-1,keepdims=True)
def slerp(a,b,t):
    a=np.asarray(a,float);b=np.asarray(b,float); d=(a*b).sum(-1,keepdims=True); b=np.where(d<0,-b,b); d=np.clip(np.abs(d),0,1); th=np.arccos(d); s=np.sin(th)
    t=np.asarray(t,float); t=t[...,None] if t.ndim==a.ndim-1 and t.ndim>0 else t
    with np.errstate(all='ignore'): r=np.where(s<1e-6,a+(b-a)*t,(np.sin((1-t)*th)*a+np.sin(t*th)*b)/s)
    return norm(r)
def qbetween(u,v):
    u=u/np.linalg.norm(u);v=v/np.linalg.norm(v); return norm(np.append(np.cross(u,v),1+u@v))
def m2q(M):
    M=np.asarray(M)[:3,:3]; M=M/np.linalg.norm(M,axis=0); K=np.array([[M[0,0]-M[1,1]-M[2,2],0,0,0],[M[0,1]+M[1,0],M[1,1]-M[0,0]-M[2,2],0,0],[M[0,2]+M[2,0],M[1,2]+M[2,1],M[2,2]-M[0,0]-M[1,1],0],[M[2,1]-M[1,2],M[0,2]-M[2,0],M[1,0]-M[0,1],M[0,0]+M[1,1]+M[2,2]]])
    w,v=np.linalg.eigh(K,UPLO='L'); return v[:,-1]
class Glb:
    def __init__(s,p):
        b=open(p,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; s.g=json.loads(b[20:20+n]); s.B=b[28+n:]; N=s.g['nodes']
        s.par={c:i for i,x in enumerate(N) for c in x.get('children',[])}; s.names=[x.get('name') for x in N]; s.idx={}
        for i,x in enumerate(s.names): s.idx.setdefault(x,i)
        s.T=np.array([x.get('translation',[0,0,0]) for x in N],float); s.R=np.array([x.get('rotation',[0,0,0,1]) for x in N],float)
        s.order=[]; st=[i for i in range(len(N)) if i not in s.par]
        while st: i=st.pop(); s.order.append(i); st+=N[i].get('children',[])
    def acc(s,i):
        a=s.g['accessors'][i]; v=s.g['bufferViews'][a['bufferView']]; k={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        return np.frombuffer(s.B,np.float32,a['count']*k,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k).astype(float)
    def bind(s):
        o={}
        for sk in s.g['skins']:
            m=s.acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
            for j,x in zip(sk['joints'],m): M=np.linalg.inv(x); o[s.names[j]]=(M[:3,3],m2q(M))
        return o
    def dur(s,name=None):
        a=s.anim(name); return max(s.g['accessors'][q['input']]['max'][0] for q in a['samplers'])
    def anim(s,name=None): return next(a for a in s.g['animations'] if name is None or a['name']==name)
    def sample(s,name,ts):
        ts=np.asarray(ts,float); T=np.repeat(s.T[None],len(ts),0); R=np.repeat(s.R[None],len(ts),0); a=s.anim(name)
        for c in a['channels']:
            q=a['samplers'][c['sampler']]; k=s.acc(q['input'])[:,0]; v=s.acc(q['output']); n=c['target'].get('node'); p=c['target']['path']
            if p=='scale': continue
            i=np.clip(np.searchsorted(k,ts,'right')-1,0,max(len(k)-2,0)); j=np.minimum(i+1,len(k)-1); d=np.where(k[j]>k[i],k[j]-k[i],1); u=np.clip((ts-k[i])/d,0,1)
            if p=='translation': T[:,n]=v[i]*(1-u[:,None])+v[j]*u[:,None]
            else: R[:,n]=slerp(v[i],v[j],u)
        return T,R
    def fk(s,T,R):
        P=np.zeros_like(T); Q=np.zeros_like(R)
        for i in s.order:
            if i in s.par: p=s.par[i]; P[:,i]=P[:,p]+qrot(Q[:,p],T[:,i]); Q[:,i]=qmul(Q[:,p],R[:,i])
            else: P[:,i]=T[:,i]; Q[:,i]=R[:,i]
        return P,Q
