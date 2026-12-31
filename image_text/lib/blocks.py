"""walk a raw deflate stream and list its block types (0 stored, 1 fixed, 2 dynamic) with the declared code counts"""
LB=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258];LE=[0]*8+[1]*4+[2]*4+[3]*4+[4]*4+[5]*4+[0]
DE=[0,0,0,0]+[i for i in range(1,14) for _ in (0,1)]
def table(L):
    c={};code=0
    for n in range(1,16):
        for s,l in enumerate(L):
            if l==n: c[(n,code)]=s;code+=1
        code<<=1
    return c
def walk(b):
    v=int.from_bytes(b,'little');s=bin(v)[2:].zfill(len(b)*8)[::-1];p=0;out=[]
    def bits(n):
        nonlocal p
        r=int(s[p:p+n][::-1],2) if n else 0;p+=n;return r
    def sym(t):
        nonlocal p
        c=0;n=0
        while 1:
            c=c*2+(s[p]=='1');p+=1;n+=1
            r=t.get((n,c))
            if r is not None: return r
            assert n<16
    while 1:
        f=bits(1);ty=bits(2)
        if ty==0:
            p=-(-p//8)*8;n=bits(16);bits(16);p+=n*8;out.append((0,n))
        else:
            if ty==1: A=[8]*144+[9]*112+[7]*24+[8]*8;B=[5]*30;hl=hd=0
            else:
                hl=bits(5)+257;hd=bits(5)+1;hc=bits(4)+4;C=[0]*19
                for i in range(hc): C[[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15][i]]=bits(3)
                T=table(C);L=[]
                while len(L)<hl+hd:
                    q=sym(T)
                    if q<16:L.append(q)
                    elif q==16:L+=[L[-1]]*(bits(2)+3)
                    elif q==17:L+=[0]*(bits(3)+3)
                    else:L+=[0]*(bits(7)+11)
                A=L[:hl];B=L[hl:]
            ta=table(A);tb=table(B);k=0
            while 1:
                q=sym(ta);k+=1
                if q==256:break
                if q>256: p+=LE[q-257];d=sym(tb);p+=DE[d]
            out.append((ty,k,hl,hd,sum(x>0 for x in B)))
        if f: return out
