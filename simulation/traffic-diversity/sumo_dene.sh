# Dizilişleri radyo olmadan, yalnız SUMO ile sınar. Proje kökünden çalıştırılır.
set -e
P=$PWD; source "$HOME/.nix-profile/etc/profile.d/nix.sh"
W=$(mktemp -d); cd "$W"
S=$(ls -d /nix/store/*sumo-1.9.2*/bin/sumo | head -1); echo $S
for t in 861 862 863 864 865 871 872 873 874 875; do
  mkdir $t; cp "$P/sonuclar/hibrit/kal/seri/KAL-841/highway.net.xml" "$P/sonuclar/hibrit/kal/seri/KAL-841/highway.sumo.cfg" $t/
  python3 "$P/simulasyon/trafik-cesit/trafik.py" $t $t
  (cd $t; export SUMO_HOME=${S%/bin/sumo}/share/sumo; $S -c highway.sumo.cfg --end 22 --seed $t --fcd-output fcd.xml --collision.action warn --no-step-log --duration-log.statistics > log 2>&1 || tail -5 log; grep -i "inserted\|collision\|waiting\|warning\|teleport" log | sort | uniq -c | sort -rn | head -6)
  python3 - $t <<'P'
import sys,xml.etree.ElementTree as E
from collections import defaultdict
from statistics import mean,stdev
d=sys.argv[1]; dep={}; n=[];v=[];lc=0;last={}
for _,s in E.iterparse(d+"/fcd.xml"):
    if s.tag!="timestep": continue
    t=float(s.get("time")); c=0
    for q in s:
        i=q.get("id"); dep.setdefault(i,t); x=float(q.get("x"))
        l=q.get("lane").rsplit("_")[-1]
        if last.get(i,l)!=l: lc+=1
        last[i]=l
        if 6<=t<21 and 625<=x<1125: c+=1; v.append(float(q.get("speed")))
    if 6<=t<21: n.append(c)
    s.clear()
g=[t for i,t in dep.items() if i.startswith("start") and t>0.05]; late=f"{len(g)} (en çok {max(g,default=0)} s)"
tot=sum(1 for a in E.parse(d+"/highway.rou.xml").getroot() if a.tag=="vehicle")
print("   merkez",round(mean(n)/.5,1),"araç/km",min(n)/.5,max(n)/.5,"hız",round(mean(v),2),"±",round(stdev(v),2),"geç başlayan",late,"giren",len(dep),"/",tot,"şerit değişimi",lc)
P
done
