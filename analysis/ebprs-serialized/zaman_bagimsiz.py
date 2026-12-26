"""zaman_cakismasi.py sayımlarını başka veri yapısıyla (araç x ms matrisi, np.interp) üç koşuda yeniden kurar."""
import gzip, numpy as np, csv
B='sonuclar/hibrit/'
for p,n,q in (('trafik-cesit/seri/KAL-871','sparse','KAL'),('cift/seri/KALC-861','dense','KALC'),('dcc-guc/seri/KAL-GUC-801','power','KAL-GUC')):
    kon,yay,goz={}, {}, []
    with gzip.open(B+p+'/load.tsv.gz','rt') as f:
        for s in f:
            v=s.split('\t')
            if v[0]=='CBR': kon.setdefault(int(v[2]),[]).append((float(v[1])*1000,float(v[3])))
            elif v[0]=='HTX': yay.setdefault(int(v[2]),[]).append(round(float(v[1])*1000))
            elif v[0]=='AWARE': goz.append((round(float(v[1])*1000),int(v[2]),int(v[3]),int(v[4])))
    ids=sorted(kon); N=len(ids); ix={a:i for i,a in enumerate(ids)}
    H=np.zeros((N,22100),bool)                       # araç x ms yayın matrisi (betikteki küme/ikili arama yerine)
    for a,t in yay.items():
        if a in ix: H[ix[a],t]=True
    say=celiski=0; fark=[]
    for t,a,kom,duy in goz:
        x=np.array([np.interp(t,*zip(*kon[b])) if kon[b][0][0]<=t<=kon[b][-1][0] else np.nan for b in ids])
        yakin=np.abs(x-x[ix[a]])<=290; yakin[ix[a]]=False
        W=H[:,max(0,t-1010):t+1]; kendi=W[ix[a]]
        sagir=yakin & W.any(1) & ~(W & ~kendi).any(1)
        say+=sagir.any(); celiski+=sagir.sum()>kom-duy; fark.append(kom-int(yakin.sum()))
    r=next(r for r in csv.DictReader(open('sonuclar/hibrit/rakip/hazirlik/zaman-cakismasi-referans.csv')) if (r['panel'],r['arm'],r['seed'],r['radius'],r['guard'])==(n,q,p[-3:],'290','10'))
    print(p,'gözlem',len(goz),r['samples'],'| B',int(say),r['blocked'],'| çelişki',int(celiski))
    assert (int(say), len(goz), int(celiski)) == (int(r['blocked']), int(r['samples']), 0)
