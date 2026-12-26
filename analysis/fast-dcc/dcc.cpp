// ebprs.cpp + DCC incelemesi. Yeni anahtarlar verilmezse ebprs.cpp ile ayni sonucu verir.
// guckon 1: dogrusal guc kurali (umin,umax,pmin,eta)  guckon 2: hedef doluluk (hedef,adim,pmin)  guckon 3: hizli in, yavas cik (hedef,adim,cik,pmin)  hiz 1: SAE araclar arasi sure kurali  hiz 2: yumusak hiz (hedef,hkaz,hmin)
// pay 1/2: guc ve hiz, kendi olcumu yerine 1 (2) sicrama icindeki en dolu komsunun bildirdigi dolulukla ayarlanir. dpay: duzlestirme
// geri x: kendi CBR'si x'i asan arac standart yonteme doner  yuk 1: DCC doluluk yerine sunulan yuku olcer  reselect 0: dusurme rezervasyonu silmez
// kal.cpp + EB-PRS (Hyeon vd., JCN 26(2), 2024, Algoritma 1-3, Esitlik 1-4). kol EB disinda kal.cpp ile ayni sonucu verir.
// EB: her CAM, gonderenin son yayinindan beri duydugu araclarin Bloom suzgecini (L=240 bit, K=2) tasir. p=a/N, q=clip(f(beta)-p).
// ebmod 0: karar paket uretilirken, son yayindan beri gelen geri bildirimle. ebmod 1: bir onceki tam aralikla (100 ms) karar.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstring>
#include <string>
#include <vector>
#include <random>
#include <algorithm>
#include <map>
#include <cstdint>
#include <bitset>
using namespace std;
typedef float F;
struct Plan{bool gec=false,tut=false;int n=0,c=0;};
struct Node{int id;double x0,v,y;int tin,tout,gen;
  // grant
  bool grant=false;int c=0,e=0,next=0,basi=-1,son=0;int sira=-1;bool bekle=false;int bekSira=-1;
  int sonDeger=-1,sonErken=-1000000,zorT=0;bool zorla=false;Plan plan;int duy=-1;
  vector<pair<int,int>> tx; // gonderimler (t,c)
  double cbr=0;int cbrFaz=0;double P=23;bool std=false;double kredi=1,vd=-1,oran=1,cbrs=-1,duz=-1,yay0=0,yay1=0,ortak=0;int tip=0;};
int main(int ac,char**av){
  map<string,string> A;for(int i=1;i+1<ac;i+=2)A[av[i]]=av[i+1];
  auto D=[&](const char*k,double d){return A.count(k)?atof(A[k].c_str()):d;};
  const string kol=A["kol"];const bool WS=kol.find("WS")==0,LA=kol.find("LA")!=string::npos,PLUS=kol.back()=='+';
  const unsigned toh=(unsigned)D("tohum",1);const double ESIK=D("esik",-110),KEEP=D("keep",.4);const int W=(int)D("W",100);
  const bool DCC=D("dcc",0)>0;const int RES=(int)D("reselect",1);const double XA=D("xa",625),XB=D("xb",1125);const double SIG=D("sigma",3);
  const int TSON=(int)D("son",21000),T0=(int)D("bas",6000);const bool HTX=D("htx",0)>0;
  const bool CDUZ=D("cbrduz",0)>0;const bool TETIK=D("tetik",1)>0,ACKP=D("ackpuan",1)>0;const double GUC=D("guc",23);const double CLIM=D("crust",.003);
  const int DEG=int(D("karsilastir",1)), TEKRAR=int(D("tekrar",0));
  const double VETO=D("veto",0); // 0 = yok. Enerji dBm/RE.
  const double KAL=D("kal",0);const int KALM=int(D("kalmod",0));const bool FB=WS||KAL>0;long kalE=0,kalH=0,kalY=0;
  const int GK=int(D("guckon",0)),HIZ=int(D("hiz",0)),YUK=int(D("yuk",0)),YAS=int(D("yas",0));const double UMIN=D("umin",.5),UMAX=D("umax",.8),PMIN=D("pmin",10),ETA=D("eta",.5),HEDEF=D("hedef",.75),ADIM=D("adim",10),CIK=D("cik",1),DPAY=D("dpay",.2),GERI=D("geri",0);
  const double SINIR=D("sinir",.8);const int SERI=int(D("seri",0)),PAY=int(D("pay",0));const double HKAZ=D("hkaz",.1),HMIN=D("hmin",.5),HDUZ=D("hduz",1);
  long atP[4]={0};double orT=0;
  long tipP[3]={0},tipO[3]={0},yasN=0,yasH2[12]={0},stdN=0;double yasT=0,gucT=0;long gucN=0;
  const bool EB=kol=="EB";const int EBM=int(D("ebmod",0));const double BETA=D("beta",.5);long ebT=0,ebK=0;double ebP=0;
  const bool ESKI=D("eskipuan",0)>0;
  long ekA=0,ekB=0,ekC=0,adet20=0,adayC=0;
  mt19937_64 R(toh*7919+13);uniform_real_distribution<double> U(0,1);normal_distribution<F> G(0,1);
  vector<Node> V;{FILE*f=fopen(A["iz"].c_str(),"r");Node n;while(fscanf(f,"%d %lf %lf %lf %d %d %d",&n.id,&n.x0,&n.v,&n.y,&n.tin,&n.tout,&n.gen)==7){n.cbrFaz=n.gen%100;n.P=D("guc",23);V.push_back(n);}fclose(f);}
  const int N=V.size();
  if(D("hiz",0)>0){mt19937 h(toh+5);for(auto&v:V)v.kredi=double(h()%1000)/1000;} // araclar ayni anda susmasin
  typedef bitset<240> Bl;vector<Bl> suz(EB?N:0),adr(EB?N:0);vector<int> eN(N,0),eA(N,0),oN(N,0),oA(N,0);
  if(EB){mt19937 h(977);for(auto&a:adr){a.set(h()%240);a.set(h()%240);}}
  const double fc=5.91,dbp=4*1.5*1.5*fc*1e9/3e8;
  // dB kaybi tablosu 0.25 m
  vector<F> PL(16000);for(size_t i=0;i<PL.size();++i){double d=max(3.,i*.25);double a=d<dbp?22.7*log10(d)+27+20*log10(fc):40*log10(d)+7.56-2*17.3*log10(1.5)+2.7*log10(fc);PL[i]=max(a,20*log10(d)+46.4+20*log10(fc/5));}
  const double PRE0=-10*log10(288.),NRE=-173.54242509439325+9+10*log10(15000.),NL=pow(10,NRE/10);
  static const double YB[38]={1,0.9883,0.9784,0.9721,0.9631,0.9517,0.9325,0.9133,0.8783,0.849,0.8048,0.7565,0.6958,0.6325,0.5703,0.5049,0.4273,0.3733,0.2989,0.2437,0.1932,0.1467,0.1126,0.0785,0.0592,0.0423,0.0265,0.0186,0.011,0.0072,0.0031,0.0026,0.0011,0.0008,0.0003,0.0002,0.0001,0};
  static const double Y9[11]={1,.9,.7,.4,.13,.045,.017,.007,1e-3,1e-3,1e-3};
  auto bS=[&](double s){if(s<=-6.2)return 1.;if(s>=1.2)return 0.;double q=(s+6.2)/.2;int i=int(q);i=min(i,36);return YB[i]+(YB[i+1]-YB[i])*(q-i);};
  auto bT=[&](double s){if(s<0)return 1.;if(s>20)return 1e-4;double q=s/2;int i=min(int(q),9);return Y9[i]+(Y9[i+1]-Y9[i])*(q-i);};
  const int L=1024;
  vector<F> rssi(size_t(N)*L*2,0.f),rsrp(size_t(N)*L*2,-999.f);vector<uint8_t> say_(YUK?size_t(N)*L*2:0,0);vector<uint8_t> rez(size_t(N)*L*2,0),own(size_t(N)*L,0),ackb(size_t(N)*L,0);
  auto ix=[&](int n,int t,int c){return (size_t(n)*L+(t&(L-1)))*2+c;};auto i1=[&](int n,int t){return size_t(n)*L+(t&(L-1));};
  const int Q=512;vector<uint16_t> rap,ak;if(FB){rap.assign(size_t(N)*Q*2,0);ak.assign(size_t(N)*Q*2,0);}vector<uint16_t> r3,a3;if(KAL>0){r3.assign(size_t(N)*Q*2,0);a3.assign(size_t(N)*Q*2,0);}
  auto iq=[&](int n,int t,int c){return (size_t(n)*Q+(t&(Q-1)))*2+c;};
  vector<uint16_t> yenile(TEKRAR?size_t(N)*Q*2:0,0);
  vector<int> pn;vector<uint8_t> pc;if(LA){pn.assign(size_t(N)*N,-1000000);pc.assign(size_t(N)*N,0);}
  vector<F> sh(size_t(N)*N,0),sd(size_t(N)*N,-1);vector<int> se(size_t(N)*N,-1);
  auto X=[&](const Node&n,int t){return n.x0+n.v*t;};
  long pos[4]={0},okk[4]={0};long dusen=0,uretilen=0,merDus=0,merTx=0;long yakin=0,uzak=0,nsec=0,ilanli=0;
  vector<int16_t> kosu(size_t(N)*N,0);vector<int> sons(size_t(N)*N,-5);long ks[21]={0};long bas=0,kay=0;
  vector<int> sonAl(size_t(N)*N,-100000);vector<int> sonOr(N,-1);long aw=0,awT=0;double awO=0;
  double cb1=0,cb2=0;long cbn=0,cb80=0;long yasH[401]={0};
  struct Ad{double r;double u;int k,c;};struct TxS{int i,c,e;Plan plan;int duy,sira,id;double P;int tip;};vector<TxS> tx,bek;const int T2=(int)D("T2",100);const bool GEC=D("gecikme",1)>0;
  auto aday=[&](int n,int now,int kay_)->vector<Ad>{
    vector<Ad> P;static thread_local vector<uint8_t> dis;dis.assign(400,0);
    const bool SK=V[n].std;
    if(LA&&!SK)for(int s=0;s<N;++s){int p=pn[size_t(n)*N+s];if(p+300<now)continue;for(int m=0;m<3;++m){int k=p+100*m-now+1-kay_;if(k>=1&&k<=100)dis[k*2+pc[size_t(n)*N+s]]=1;}}
    int bos=0;
    auto kur=[&](bool la){P.clear();for(int k=1;k<=T2;++k){int t1=now+k-101;if(t1>=0&&own[i1(n,t1)])continue;for(int c=0;c<2;++c){if(la&&dis[k*2+c])continue;P.push_back({0,U(R),k,c});}}};
    kur(LA&&!SK);if(P.empty())kur(false);(void)bos;
    const int hedef=40;
    if(EB){ // ayrilmis kaynak en kotu (0 dBm), digerleri son olculen S-RSSI
      for(auto&a:P){int t1=now+a.k-101;F v=t1>=0?rssi[ix(n,t1,a.c)]:0.f;a.r=t1>=0&&rez[ix(n,t1,a.c)]==1?0.:10*log10(max<double>(v,NL));}
    }else if(WS&&!SK){
      for(auto&a:P){int t1=now+a.k-101;double top=0;int say=0;for(int m=0;m<10;++m){int t=t1-100*m;if(t<0||t<now-1000)break;if(own[i1(n,t)])continue;F v=rssi[ix(n,t,a.c)];if(v>0){top+=v;++say;}}
        auto o=[](double d){return max(0.,min(1.,(d+110)/110));};double r=1000;if(say)r-=250*o(10*log10(144*top/say));
        if(t1>=0&&rez[ix(n,t1,a.c)]==1)r-=250+250*o(rsrp[ix(n,t1,a.c)]);
        if(t1>=0){int g=rap[iq(n,t1,a.c)],q=ak[iq(n,t1,a.c)];if(PLUS&&g<5&&q==0&&t1>=100){g=rap[iq(n,t1-100,a.c)];q=ak[iq(n,t1-100,a.c)];}if(ACKP&&q>0)r-=125+125.*q/g;}
        if(TEKRAR&&t1>=0){
          ++adayC;
          if(yenile[iq(n,t1,a.c)]>=TEKRAR){r-=250;++ekC;}
        }
        a.r=-r;}
    }else{
      // esik dislamasi
      int dis_=0;map<int,int> grup;vector<int> fak(P.size(),0);
      {int own_=0;for(int k=1;k<=100;++k){int t1=now+k-101;if(t1>=0&&own[i1(n,t1)])++own_;}dis_=2*own_;}
      vector<int> fakT(202,0);for(int k=1;k<=100;++k)for(int c=0;c<2;++c){int t1=now+k-101;if(t1<0||own[i1(n,t1)]||rez[ix(n,t1,c)]!=1)continue;double q=rsrp[ix(n,t1,c)];if(q>ESIK){int f=1+int(ceil((q-ESIK)/3-1e-12));fakT[k*2+c]=f;++grup[f];++dis_;}}
      int gerek=0;if(dis_>158.4)for(auto&g:grup){dis_-=g.second;if(dis_<158.4){gerek=g.first;break;}}
      vector<Ad> P2;for(auto&a:P){int f=fakT[a.k*2+a.c];if(f>gerek)continue;P2.push_back(a);}
      P.swap(P2);
      for(auto&a:P){int t1=now+a.k-101;double top=0;int say=0;for(int m=0;m<10;++m){int t=t1-100*m;if(t<0||t<now-1000)break;if(own[i1(n,t)])continue;top+=rssi[ix(n,t,a.c)];++say;}a.r=say?top/say:0;}
    }
    sort(P.begin(),P.end(),[](const Ad&a,const Ad&b){return a.r!=b.r?a.r<b.r:a.u<b.u;});
    if((int)P.size()>hedef)P.resize(hedef);return P;};
  // Geçmişteki son gerçek ölçüm, yerel bakış. Gelecekteki kararları okumaz.
  auto risk=[&](int n,int when,int c){
    if(when<0||own[i1(n,when)])return 0.0;
    if(rez[ix(n,when,c)]==2)return -130.0; // SCI: tekrar yok
    double v=rssi[ix(n,when,c)]; if(v<=0)return -130.0;
    // Önceden belirlenmiş -120 sinyal tabanı, ölçümde gürültü dahil.
    return v>NL+1e-12?10*log10(v-NL):-130.0;
  };
  auto sec=[&](int n,int t,const vector<Ad>&P){
    int first=int(U(R)*P.size()),best=first;
    if(DEG>1){
      auto rank=[&](int i){const auto&a=P[i];return ESKI?a.r:risk(n,t+a.k-101,a.c);};
      for(int j=1;j<DEG;++j){int k=int(U(R)*P.size());if(rank(k)<rank(best))best=k;}
      ekA+=best!=first;
    }
    return best;
  };
  auto uygun=[&](int n,int now,const Plan&p){int k=p.n-now+1;if(k<1||k>100)return false;const int b=n;for(int s=0;s<N;++s){int q=pn[size_t(b)*N+s];if(pc[size_t(b)*N+s]!=p.c)continue;int d=p.n-q;if(d>=0&&d%100==0&&d/100<=2)return false;}
    int t1=now+k-101;if(rez[ix(n,t1,p.c)]==1&&rsrp[ix(n,t1,p.c)]>ESIK)return false;return true;};
  auto rc=[&](){return 5+int(U(R)*11);};
  vector<F> att,lin,top;vector<double> xb(N);vector<uint8_t> vb(N);vector<double> xs(N);vector<uint8_t> var(N);
  auto phy=[&](int t,vector<TxS>&tx,vector<double>&xs,vector<uint8_t>&var){
    const int Kt=tx.size();if(!Kt)return;
    att.assign(size_t(Kt)*N,0);lin.assign(size_t(Kt)*N,0);top.assign(2*N,0);
    const int ep=t/100;
    for(int k=0;k<Kt;++k){int i=tx[k].i;auto&v=tx[k];for(int n=0;n<N;++n){if(!var[n]||n==i)continue;double dx=xs[n]-xs[i],dy=V[n].y-V[i].y;F d=sqrtf(dx*dx+dy*dy);if(d>1500)continue;size_t q=size_t(min(i,n))*N+max(i,n);
        if(se[q]!=ep){if(se[q]<0)sh[q]=SIG*G(R);else{F r=expf(-fabsf(d-sd[q])/25.f);sh[q]=r*sh[q]+sqrtf(max(0.f,1-r*r))*F(SIG)*G(R);}se[q]=ep;sd[q]=d;}
        F a=PL[size_t(d*4)];att[size_t(k)*N+n]=a;F l=expf((F(v.P+PRE0)-a-sh[q])*0.2302585093f);lin[size_t(k)*N+n]=l;top[v.c*N+n]+=l;if(YUK&&l*144>3.981e-10f)++say_[ix(n,t,v.c)];}}
    
    for(int n=0;n<N;++n)if(var[n]&&!own[i1(n,t)])for(int c=0;c<2;++c)if(top[c*N+n]>0){rssi[ix(n,t,c)]=top[c*N+n]+NL;}
    vector<uint8_t> ok(size_t(Kt)*N,0);
    // plan ve RRI durumu
    for(int c=0;c<2;++c){int I[64],m=0;for(int k=0;k<Kt&&m<64;++k)if(tx[k].c==c)I[m++]=k;if(!m)continue;
      for(int n=0;n<N;++n){if(!var[n]||own[i1(n,t)])continue;F T=top[c*N+n];if(T<=0)continue;int s[64];for(int q=0;q<m;++q)s[q]=I[q];if(m>1)sort(s,s+m,[&](int a,int b){return lin[size_t(a)*N+n]>lin[size_t(b)*N+n];});
        rsrp[ix(n,t,c)]=10*log10f(max(1e-30f,lin[size_t(s[0])*N+n]));
        for(int q=0;q<m;++q){F l=lin[size_t(s[q])*N+n];if(l<=0)break;double si=10*log10(l/(T-l+NL));if(si<-6.2)break;double pd=.5*(1+erf((tx[s[q]].P-att[size_t(s[q])*N+n]+90.5)/(3*M_SQRT2)));
          if(U(R)>=pd)continue;if(U(R)<bS(si))continue;auto&g=tx[s[q]];
          bool rri=g.e>0||(LA&&g.plan.gec&&g.plan.tut);rez[ix(n,t,c)]=rri?1:2;
          if(LA&&g.plan.gec&&g.duy>=0&&g.duy<=t&&g.plan.n>t){pn[size_t(n)*N+tx[s[q]].i]=g.plan.n;pc[size_t(n)*N+tx[s[q]].i]=g.plan.c;}
          if(U(R)>=bT(si)){ok[size_t(s[q])*N+n]=1;ackb[i1(n,t)]|=1<<c;}
          break;}}}
    if(EB){
      for(int k=0;k<Kt;++k){int i=tx[k].i;for(int n=0;n<N;++n)if(ok[size_t(k)*N+n]){++eN[n];eA[n]+=(suz[i]&adr[n])==adr[n];}}
      for(int k=0;k<Kt;++k)for(int n=0;n<N;++n)if(ok[size_t(k)*N+n])suz[n]|=adr[tx[k].i];
      for(int k=0;k<Kt;++k){int i=tx[k].i;suz[i].reset();oN[i]=eN[i];oA[i]=eA[i];eN[i]=eA[i]=0;}
    }
    for(int k=0;k<Kt;++k){int i=tx[k].i;auto&v=tx[k];
      if(FB){uint16_t kn[100],b0[100],b1[100];for(int q=0;q<W;++q){int s=t-1-q;bool o=s<0||own[i1(i,s)];kn[q]=!o;uint8_t b=o?0:ackb[i1(i,s)];b0[q]=b&1;b1[q]=b>>1&1;}
        for(int n=0;n<N;++n)if(ok[size_t(k)*N+n]){const bool yak=hypot(xs[n]-xs[i],V[n].y-V[i].y)<=300;for(int q=0;q<W;++q){int s=t-1-q;if(s<0)break;size_t z=iq(n,s,0);rap[z]+=kn[q];rap[z+1]+=kn[q];ak[z]+=b0[q];ak[z+1]+=b1[q];
          if(KAL>0&&yak){r3[z]+=kn[q];r3[z+1]+=kn[q];a3[z]+=b0[q];a3[z+1]+=b1[q];}
          if(TEKRAR){
            if(b0[q]&&rez[ix(i,s,0)]==1)++yenile[z];
            if(b1[q]&&rez[ix(i,s,1)]==1)++yenile[z+1];
          }}}}
      bool mer=t>=T0&&t<TSON&&xs[i]>=XA&&xs[i]<XB;
      for(int n=0;n<N;++n){bool o=ok[size_t(k)*N+n];if(o)sonAl[size_t(n)*N+i]=t;if(!mer||n==i||!var[n])continue;double d=hypot(xs[n]-xs[i],V[n].y-V[i].y);if(d>500)continue;int b=d<=100?0:d<=200?1:d<=300?2:3;++pos[b];okk[b]+=o;if(b<3){++tipP[v.tip];tipO[v.tip]+=o;}size_t z=size_t(i)*N+n;
        if(b==3){sons[z]=-5;kosu[z]=0;}else{if(sons[z]!=v.sira-1)kosu[z]=0;sons[z]=v.sira;if(o){++bas;kosu[z]=0;}else{++kay;++kosu[z];if(kosu[z]==20)++adet20;++ks[min<int>(kosu[z],20)];}}}
      if(t>=7000&&mer&&t/1000!=sonOr[i]){sonOr[i]=t/1000;int B=0,Aa=0;for(int n=0;n<N;++n)if(n!=i&&var[n]&&hypot(xs[n]-xs[i],V[n].y-V[i].y)<=300){++B;Aa+=t-sonAl[size_t(i)*N+n]<=1000;}++aw;awT+=Aa==B;awO+=double(Aa)/max(B,1);}
    }
  };
  for(int t=0;t<22000&&t<TSON+50;++t){
    for(int n=0;n<N;++n){auto&v=V[n];var[n]=v.tin<=t&&v.tout>t;xs[n]=X(v,t);size_t b=ix(n,t,0);rssi[b]=rssi[b+1]=0;rsrp[b]=rsrp[b+1]=-999;rez[b]=rez[b+1]=0;own[i1(n,t)]=0;ackb[i1(n,t)]=0;if(YUK)say_[b]=say_[b+1]=0;if(FB){size_t q=iq(n,t,0);rap[q]=rap[q+1]=ak[q]=ak[q+1]=0;if(KAL>0)r3[q]=r3[q+1]=a3[q]=a3[q+1]=0;if(TEKRAR)yenile[q]=yenile[q+1]=0;}}
    tx.clear();
    for(int n=0;n<N;++n){auto&v=V[n];if(!var[n])continue;
      // CBR her 100 ms: [t-100,t-1]
      if(t%100==v.cbrFaz&&t>=100){int d=0,s1=0,s2=0,d2=0;for(int q=(CDUZ?2:1);q<=(CDUZ?101:100);++q){if(own[i1(n,t-q)]||t-q<v.tin||t-q<0)continue;for(int c=0;c<2;++c){F p=rssi[ix(n,t-q,c)]*144;++d;if(p>3.981e-10f)++s1;if(q<100){++d2;if(p>6.3096e-10f)++s2;}}}
        v.cbr=d?double(s1)/d:0;
        if(YUK){long m=0;for(int q=1;q<=100;++q)if(!own[i1(n,t-q)])m+=say_[ix(n,t-q,0)]+say_[ix(n,t-q,1)];v.cbr=d?min(1.,double(m)/d):0;}
        v.duz=v.duz<0?v.cbr:DPAY*v.cbr+(1-DPAY)*v.duz;v.ortak=v.cbr;
        if(PAY){double m=v.duz,m2=0;for(int k=0;k<N;++k)if(k!=n&&var[k]&&t-sonAl[size_t(n)*N+k]<=1000){m=max(m,V[k].yay0);m2=max(m2,V[k].yay1);}
          v.yay1=m;v.ortak=PAY==2?max(m,m2):m;}
        if(GK==1){double g=v.ortak<=UMIN?GUC:v.ortak>=UMAX?PMIN:GUC+(PMIN-GUC)*(v.ortak-UMIN)/(UMAX-UMIN);v.P+=ETA*(g-v.P);}
        if(GK==2)v.P=min(GUC,max(PMIN,v.P-ADIM*(v.ortak-HEDEF)));
        if(GK==3){double f=v.ortak-HEDEF;v.P=min(GUC,max(PMIN,v.P-(f>0?ADIM:CIK)*f));}
        v.cbrs=v.cbrs<0?v.ortak:HDUZ*v.ortak+(1-HDUZ)*v.cbrs;
        if(HIZ==2)v.oran=min(1.,max(HMIN,v.oran+HKAZ*(HEDEF-v.cbrs)));
        if(GERI>0)v.std=v.std?v.cbr>GERI-.05:v.cbr>GERI;
        if(HIZ==1){int m=0;for(int k=0;k<N;++k)if(k!=n&&var[k]&&t-sonAl[size_t(n)*N+k]<=1000&&hypot(xs[k]-xs[n],V[k].y-v.y)<=100)++m;v.vd=v.vd<0?m:.05*m+.95*v.vd;}
        if(t>=T0&&t<TSON&&xs[n]>=XA&&xs[n]<XB){gucT+=v.P;++gucN;orT+=v.oran;stdN+=v.std;}
        if(SERI&&xs[n]>=XA&&xs[n]<XB)printf("SERI\t%d\t%d\t%.4f\t%.2f\n",t,n,v.cbr,v.P);if(t>=T0&&t<TSON&&xs[n]>=XA&&xs[n]<XB){cb1+=v.cbr;cb2+=double(s2)/max(d2,1);++cbn;cb80+=v.cbr>SINIR;}}
      if(t>=v.gen&&(t-v.gen)%100==0){
        bool mesaj=true;if(HIZ){double itt=v.vd<=25?100:v.vd>=150?600:v.vd*4;v.kredi+=HIZ==2?v.oran:100/itt;mesaj=v.kredi>=1;if(mesaj)v.kredi=min(v.kredi-1,1.);}
        if(mesaj){++v.sira;++uretilen;v.bekle=true;}
        else if(t>=T0&&t<TSON&&xs[n]>=XA&&xs[n]<XB)for(int k=0;k<N;++k)if(k!=n&&var[k]){double d=hypot(xs[k]-xs[n],V[k].y-v.y);if(d<=500)++atP[d<=100?0:d<=200?1:d<=300?2:3];}
        bool sil=false;
        if(v.grant){
          bool tet=false;
          if(WS&&!v.std)for(auto&q:v.tx){if(q.first<v.basi||q.first<=v.sonDeger||t-q.first<100)continue;v.sonDeger=q.first;int r=rap[iq(n,q.first,q.second)],a=ak[iq(n,q.first,q.second)];tet=r>=5&&a<.6*r;}
          tet=TETIK&&tet&&t-v.sonErken>=3000;
          auto planla=[&](bool tutab){Plan p;bool kal_;
            if(KAL>0&&tutab){ // son iki yayının 300 m içi raporları
              int rr=0,aa=0;for(int m=1;m<=2;++m){int s=v.son-100*m;if(s<v.basi||s>=t)continue;size_t z=iq(n,s,v.c);
                bool gitti=false;for(auto&q:v.tx)gitti|=q.first==s;if(!gitti)continue; // dusen yayinin raporu yok
                if(KALM==1&&m==1)continue; // yalnız olgun yayın
                if(KALM==2&&rr>=5)break;   // en yeni yeterliyse onu kullan
                rr+=r3[z];aa+=a3[z];}
              if(rr<5){kal_=U(R)<KEEP;++kalY;}else{kal_=aa>=KAL*rr;kal_?++kalE:++kalH;}
            }else kal_=tutab&&U(R)<KEEP;
            if(kal_){p.tut=p.gec=true;p.n=v.son+100;p.c=v.c;}else{auto P=aday(n,t,100);if(!P.empty()){auto&a=P[sec(n,t,P)];p.n=t+a.k-1+100;p.c=a.c;p.gec=true;}}v.plan=p;v.duy=t;};
          if(EB){int gn=EBM?oN[n]:eN[n],ga=EBM?oA[n]:eA[n];
            // geri bildirimin anlattigi yayin bu rezervasyona ait olmali
            int yay=0;for(auto&q:v.tx)yay+=q.first>=v.basi;
            if(gn>0&&yay>=(EBM?2:1)){double p=double(ga)/gn,f=BETA+(1-BETA)*max(0,200-gn)/200.;++ebK;ebP+=p;if(U(R)<f-p){sil=true;++ebT;}}}
          if(v.zorla&&t>=v.zorT){v.zorla=false;sil=true;}
          else if(tet){v.sonErken=t;if(!LA)sil=true;else{planla(false);v.zorla=true;v.zorT=t+50;}}
          else if(LA&&!v.std&&!v.plan.gec&&v.son>=t&&v.son-100<t)planla(true);
          if(sil)v.grant=false;
        }
        if(!v.grant){
          auto P=aday(n,t,0);if(!P.empty()){auto&a=P[sec(n,t,P)];int st=t+a.k-1,c=a.c;v.zorla=false;v.tip=v.sira>1?2:0;
            if(LA&&v.plan.gec){if(uygun(n,t,v.plan)){
              int last=v.plan.n-100;
              bool worse=VETO<0&&last>=0&&!own[i1(n,last)]&&rez[ix(n,last,v.plan.c)]==0
                  &&risk(n,last,v.plan.c)>VETO&&risk(n,st-100,c)<risk(n,last,v.plan.c);
              if(worse)++ekB;
              else{st=v.plan.n;c=v.plan.c;++ilanli;v.tip=1;}
            }v.plan.gec=false;}
            int r=rc();v.grant=true;v.c=c;v.basi=st;v.next=st;v.e=r*100;v.son=st+100*r;if(t>=T0)++nsec;}
        }
      }
    }
    if(GEC){phy(t-1,bek,xb,vb);bek.clear();}
    for(int n=0;n<N;++n){auto&v=V[n];if(!var[n])continue;
      if(v.grant&&v.next==t&&v.bekle){
        if((!LA||v.std)&&v.e==100&&U(R)<KEEP)v.e=rc()*100;
        bool dus=false;
        if(DCC){double lim=v.cbr<=.3?1:v.cbr<=.65?.03:v.cbr<=SINIR?.006:CLIM;int b=min(499,v.e);int say=b/100;int a=999-b;for(auto&q:v.tx)if(q.first>t-a)++say;if(2*say/4000.>lim)dus=true;}
        bool mer=t>=T0&&t<TSON&&xs[n]>=XA&&xs[n]<XB;
        if(dus){++dusen;v.bekle=false;if(mer)++merDus;
          if(mer)for(int k=0;k<N;++k)if(k!=n&&var[k]){double d=hypot(xs[k]-xs[n],V[k].y-v.y);if(d>500)continue;int b=d<=100?0:d<=200?1:d<=300?2:3;++pos[b];size_t z=size_t(n)*N+k;if(b==3){sons[z]=-5;kosu[z]=0;}else{if(sons[z]!=v.sira-1)kosu[z]=0;sons[z]=v.sira;++kay;++kosu[z];if(kosu[z]==20)++adet20;++ks[min<int>(kosu[z],20)];}}
          if(RES==1)v.grant=false;else{if(v.e==0)v.grant=false;v.next+=100;v.e-=100;}
        }else{tx.push_back({n,v.c,v.e,v.plan,v.duy,v.sira,v.id,v.P,v.tip});own[i1(n,t)]=1;v.yay0=v.duz;if(mer)++merTx;if(HTX)printf("HTX\t%.3f\t%d\t%d\t%d\n",t/1000.,v.id,v.c*2,int(v.e>0));
          v.tx.emplace_back(t,v.c);if(v.tx.size()>32)v.tx.erase(v.tx.begin());v.bekle=false;if(v.e==0)v.grant=false;else{v.next+=100;v.e-=100;}}
      }else if(HIZ&&v.grant&&v.next==t){if(v.e==0)v.grant=false;else{v.next+=100;v.e-=100;}} // mesaj yok, yuva bos gecer
    }
    if(YAS&&t>=T0+1000&&t<TSON&&t%100==0)for(int i=0;i<N;++i)if(var[i]&&xs[i]>=XA&&xs[i]<XB&&t-V[i].tin>=1000)for(int n=0;n<N;++n)if(n!=i&&var[n]&&t-V[n].tin>=1000&&hypot(xs[n]-xs[i],V[n].y-V[i].y)<=300){
      int a=min(5000,t-sonAl[size_t(n)*N+i]);++yasN;yasT+=a;static const int E[12]={100,200,300,400,500,600,800,1000,1500,2000,3000,5000};for(int h=0;h<12;++h)yasH2[h]+=a>E[h];}
    if(GEC){bek=tx;xb=xs;vb=var;}else phy(t,tx,xs,var);
  }
  long kay10=0;for(int h=10;h<=20;++h)kay10+=ks[h];
  fprintf(stderr,"SAY %ld %ld %ld %ld %ld %ld %ld %ld %ld %ld %ld\n",bas,kay,ks[10],adet20,kay10,ks[20],ekA,ekB,ekC,adayC,merTx);
  fprintf(stderr,"TIP %ld %ld %ld %ld %ld %ld\n",tipP[0],tipO[0],tipP[1],tipO[1],tipP[2],tipO[2]);
  fprintf(stderr,"GUC %.3f STD %.4f URETIM %ld DUSEN %ld ORAN %.4f ATLA %ld %ld %ld %ld\n",gucT/max(1L,gucN),double(stdN)/max(1L,gucN),uretilen,dusen,orT/max(1L,gucN),atP[0],atP[1],atP[2],atP[3]);
  fprintf(stderr,"POS %ld %ld %ld %ld %ld %ld %ld %ld\n",pos[0],pos[1],pos[2],pos[3],okk[0],okk[1],okk[2],okk[3]);
  if(YAS){fprintf(stderr,"YAS %.3f",yasT/yasN);for(int h=0;h<12;++h)fprintf(stderr," %.6f",double(yasH2[h])/yasN);fprintf(stderr,"\n");}
  if(EB)fprintf(stderr,"EB karar %ld degisim %ld ort_p %.4f\n",ebK,ebT,ebP/max(1L,ebK));
  if(KAL>0)fprintf(stderr,"KAL %ld %ld %ld\n",kalE,kalH,kalY);
  long p3=pos[0]+pos[1]+pos[2],o3=okk[0]+okk[1]+okk[2];
  printf("SONUC\t%s\t%u\tprr300\t%.5f\tb\t%.5f\t%.5f\t%.5f\t%.5f\tcbr92\t%.4f\tcbrE\t%.4f\tcbr80\t%.4f\tdus\t%.4f\tsecim\t%ld\tilanli\t%ld\ttam\t%.4f\taw\t%.4f\tN\t%d\tks",kol.c_str(),toh,double(o3)/p3,double(okk[0])/pos[0],double(okk[1])/pos[1],double(okk[2])/pos[2],double(okk[3])/pos[3],cb2/cbn,cb1/cbn,double(cb80)/cbn,double(merDus)/max(1L,merDus+merTx),nsec,ilanli,double(awT)/max(1L,aw),awO/max(1L,aw),N);
  for(int i=1;i<=20;++i)printf("\t%.6f",double(ks[i])/(bas+kay));printf("\n");
}
