"""Kısmi yaygınlık serisinin ham kaydını denetler, teslim oranı okumaz. python3 denetle.py kapi | seri

Karma kolda: her aracın donanım etiketi Python'daki ayrı yazılmış atamayla aynı mı, donanımsız araç alanı boş mu gönderiyor ve S gibi mi
davranıyor, donanımlı aracın Keep sayımları yalnız donanımlı komşuların raporlarından mı geliyor? Ön plan: belgeler/KISMI-YAYGINLIK-ON-PLAN.md"""
import gzip
import importlib.util
import json
import os
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def modul(ad, yol):
    s = importlib.util.spec_from_file_location(ad, ROOT / yol)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


R = modul("rakip_denetle", "simulasyon/rakip/denetle.py")
E = modul("kismi_etiket", "simulasyon/kismi/etiket.py")
W, CD, DG = R.W, R.CD, R.DG
ms, satir = DG.ms, DG.satir
D = ROOT / "sonuclar/hibrit/kismi"
S_DISI = ("KALEV", "CIFT", "LAEV", "HUYG")          # donanımsız (S gibi davranan) aracın yazmaması gereken karar kayıtları


def etiket(yol, tohum, karma):
    """PLAN satırlarındaki SUMO adlarından beklenen etiket; karma kolda KARMA satırlarıyla karşılaştırılır."""
    ad, yazili = {}, {}
    for v in satir(yol):
        if v[0] == "PLAN":
            ad[int(v[2])] = v[3]
        elif v[0] == "KARMA":
            yazili[int(v[2])] = (v[3], int(v[4]))
    beklenen = {n: int(E.donanimli(a, tohum)) if karma else 1 for n, a in ad.items()}
    hata = []
    if karma:
        if set(yazili) != set(ad):
            hata.append(f"KARMA kaydı eksik ya da fazla: {len(set(ad) ^ set(yazili))}")
        hata += [f"etiket farklı {n}" for n, (a, d) in yazili.items() if a != ad.get(n) or d != beklenen.get(n)]
    elif yazili:
        hata.append("karma kapalıyken KARMA kaydı var")
    pay = sum(beklenen.values()) / max(len(beklenen), 1)
    return beklenen, dict(arac=len(ad), donanimli_pay=round(pay, 4), hata=len(hata), ornek=hata[:5], gecti=not hata and len(ad) > 100)


def alan(yol, lab):
    """Donanımsız araç sıfır gönderir. Donanımlı aracın alanı geçerli bir harita. Donanımsız araçta karar kaydı yok."""
    c, hata = Counter(), []
    for v in satir(yol):
        if v[0] == "TEL":
            n, b = int(v[2]), bytes.fromhex(v[4])
            if lab[n]:
                c["dolu"] += 1
                try:
                    W.unpack(b)
                except Exception as e:                     # noqa: BLE001
                    hata.append(f"geçersiz alan {n} {e}")
            else:
                c["bos"] += 1
                if any(b):
                    hata.append(f"donanımsız araç alan doldurdu {n}")
        elif v[0] in S_DISI:
            n = int(v[2])
            c[v[0] + ("_donanimli" if lab.get(n, 1) else "_donanimsiz")] += 1
            if not lab.get(n, 1):
                hata.append(f"donanımsız araçta {v[0]} {n}")
    return dict(sayac=dict(c), hata=len(hata), ornek=hata[:5], gecti=not hata and c["dolu"] > 1000)


def suz(yol, lab, hedef):
    """Donanımsız göndericilerin alanı ve o alanların alımı çıkarılır: alıcı sıfır alanı okumuyor. Kalan kayıt rakip denetimiyle sınanır."""
    with gzip.open(yol, "rt") as f, gzip.open(hedef, "wt") as g:
        for s in f:
            v = s.split("\t", 5)
            if v[0] == "TEL" and not lab[int(v[2])] or v[0] == "TELRX" and not lab[int(v[3])]:
                continue
            g.write(s)
    return hedef


def icerik(yol, lab):
    """R.icerik'in karma karşılığı: donanımlı aracın haritası, o aracın yazılı bütün alımlarından (donanımlı ya da değil) yeniden kurulur."""
    tel, tx, al, an = defaultdict(list), defaultdict(dict), defaultdict(set), {}
    for v in satir(yol):
        n = int(v[2])
        if v[0] == "HTX":
            tx[n][ms(v[1])] = int(v[3])
        elif v[0] == "TEL":
            an[n, int(v[3])] = ms(v[1])
            if lab[n]:
                tel[n].append((ms(v[1]), W.unpack(bytes.fromhex(v[4]))[0]))
        elif v[0] == "TELRX":
            al[n].add((int(v[3]), int(v[4])))
    say, hata, son = 0, 0, max(an.values())
    for n, l in tel.items():
        coz = defaultdict(list)
        for g, s in al[n]:
            coz[an[g, s]].append(g)
        for t, x in l:
            if t < son - 20:
                say += 1
                for i in range(1, 100):
                    u = t - 1 - i
                    if u >= 0 and u not in tx[n]:
                        m = 0
                        for g in coz.get(u, ()):
                            m |= 3 << tx[g][u]
                        hata += x[i] != m
    return dict(alan=say, hata=hata, gecti=say > 500 and hata == 0)


def kol(yol, ad, tohum, iz):
    karma = ad == "MIX50"
    lab, et = etiket(yol, tohum, karma)
    r = dict(etiket=et, alan=alan(yol, lab), kendi_dilimi=R.dilim_disi(yol))
    ok = et["gecti"] and r["alan"]["gecti"] and r["kendi_dilimi"]["gecti"]
    if karma:
        ok &= .40 <= et["donanimli_pay"] <= .60 and r["alan"]["sayac"].get("bos", 0) > 1000
    if ad != "ALL-S":
        with tempfile.TemporaryDirectory() as g:
            s = suz(yol, lab, Path(g) / "s.tsv.gz")
            c, h = R.izle(s, False, False, iz)
            r.update(sayac=dict(c), hata=len(h), ornek=h[:5], keep=DG.kal(s), split=CD.cift(s, 3990 if iz else 10**9))
        ok &= not h and r["keep"]["gecti"] and r["split"]["gecti"] and c["duyurulan_plan"] > 100 and c["en_uzak"] <= 198
        if iz:
            r["icerik"] = icerik(yol, lab)
            ok &= r["icerik"]["gecti"] and c["keep_karari"] > 50 and c["farkindalik"] > 50
    else:
        ok &= not any(k.split("_")[0] in S_DISI for k in r["alan"]["sayac"])       # herkes S: karar kaydı hiç olmamalı
    r["gecti"] = bool(ok)
    return r


def kapi():
    z = lambda k, t: D / f"kisa/{k}-{t}/load.tsv.gz"
    r = dict(model=Path(os.environ["V2X_MODEL"]).parent.name if "V2X_MODEL" in os.environ else None,
             eski={"SPLIT-971": DG.esit(ROOT / "sonuclar/hibrit/rakip/kisa/SPLIT-971/load.tsv.gz", z("SPLIT", 971))},
             kollar={f"{k}-{t}": kol(z(k, t), k, t, k == "MIX50") for k, t in (("MIX50", 991), ("MIX50", 1001), ("ALL-S", 991), ("ALL-SPLIT", 991))},
             uretim_ayni=CD.uretim(z("ALL-S", 991)) == CD.uretim(z("MIX50", 991)) == CD.uretim(z("ALL-SPLIT", 991)))
    r["gecti"] = all(v["ayni"] for v in r["eski"].values()) and all(v["gecti"] for v in r["kollar"].values()) and r["uretim_ayni"]
    return r, D / "kisa/kapi.json"


def seri():
    r = {}
    for t in (*range(991, 996), *range(1001, 1006)):
        y = {k: D / f"seri/{k}-{t}/load.tsv.gz" for k in ("ALL-S", "MIX50", "ALL-SPLIT")}
        u = [CD.uretim(p) for p in y.values()]
        rota = {(p.parent / "highway.rou.xml").read_bytes() for p in y.values()}
        r[t] = {k: kol(p, k, t, False) for k, p in y.items()}
        r[t]["eslesme"] = dict(uretim_ayni=u[0] == u[1] == u[2], rota_ayni=len(rota) == 1)
        r[t]["gecti"] = all(r[t]["eslesme"].values()) and all(r[t][k]["gecti"] for k in y)
    r["gecti"] = all(v["gecti"] for v in r.values())
    return r, D / "seri/denetim.json"


if __name__ == "__main__":
    s, f = dict(kapi=kapi, seri=seri)[sys.argv[1]]()
    f.write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(s, indent=1, ensure_ascii=False))
    sys.exit(not s["gecti"])
