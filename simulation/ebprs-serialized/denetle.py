"""Ham kaydı denetler, teslim oranı okumaz. python3 denetle.py kapi | seri

Kayıt sırası olay sırasıdır. Kapıda her alım yazılı olduğu için gönderilen her bayt ve her karar, C++ kodundan bağımsız yeniden kurulur."""
import importlib.util
import json
import math
import os
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def modul(ad, yol):
    s = importlib.util.spec_from_file_location(ad, ROOT / yol)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


W, CD = modul("wire32", "simulasyon/rakip/sinama/wire32.py"), modul("cift_denetle", "simulasyon/cift/denetle.py")
DG = CD.DG
ms, satir = DG.ms, DG.satir
D, ESKI = ROOT / "sonuclar/hibrit/rakip", ROOT / "sonuclar/hibrit/cift/kisa"


def adres(ad):
    h = 14695981039346656037
    for b in ("adres|" + ad).encode():
        h = (h ^ b) * 1099511628211 % 2**64
    return (h ^ h >> 48) & 0xFFFFFFFFFFFF


bitler = lambda a: {a // 2 % 240, a // 3 % 240}
kume = lambda s: {i for i in range(240) if s[i // 8] >> i % 8 & 1}


def q(N, a):
    return 0.0 if not N else min(1.0, max(0.0, .5 + .5 * (200 - N) / 200 - a / N))


def izle(yol, eb, guc, iz):
    """iz: her alım yazılı (yalnız kapı). Döner: sayaçlar ve hatalar."""
    c, hata = Counter(), []
    H = lambda *x: hata.append(" ".join(map(str, x))[:250])
    adr, tx, duz, plan = {}, defaultdict(dict), {}, {}
    alan, toplam = {}, defaultdict(lambda: [0, 0, 0, 0, 0, 0])   # toplam: rapor, alt, üst; 300 m içi: rapor, alt, üst
    ebN, sonTx, alinan = defaultdict(lambda: [0, 0]), {}, defaultdict(dict)
    sci, sonAl = 0, {}
    for v in satir(yol):
        e, t, n = v[0], ms(v[1]), int(v[2])
        if e == "PLAN":
            adr[n] = adres(v[3])
        elif e == "HTX":
            tx[n][t] = int(v[3])
        elif e == "GUC":
            duz[n] = float(v[4])
        elif e == "LAEV" and v[3] == "plan":
            plan[n] = (int(v[4]), int(v[7]), int(v[8]), t)
        elif e == "RESEL":
            plan.pop(n, None)
            c["eb_yeniden_secim"] += v[3].startswith("eb")
        elif e == "TEL":
            sno, b = int(v[3]), bytes.fromhex(v[4])
            c["gonderim"] += 1
            if t not in tx[n]:
                H("yayın kaydı yok", v)
            cbr = round(255 * min(1, max(0, duz.get(n, 0)))) if guc else 0
            if eb:
                s, k = W.unpack_filter(b)
                ebN[n], sonTx[n] = [0, 0], t
                alan[n, sno] = (t, kume(s), k)
            else:
                h, p, k = W.unpack(b)
                g = plan.get(n)
                olan = (g[1] - t, g[2]) if g and g[0] and g[3] <= t < g[1] else None
                if p != olan:
                    H("plan farklı", t, n, p, olan)
                c["duyurulan_plan"] += p is not None
                c["en_uzak"] = max(c["en_uzak"], p[0] if p else 0)
                for i, d in enumerate(h):
                    s0 = t - 1 - i
                    if i == 0 or s0 < 0 or s0 in tx[n]:
                        if d is not None:
                            H("bilinmeyen dilim bilgi taşıyor", t, n, i)
                    elif d is None:
                        H("bilinen dilim boş bırakılmış", t, n, i)
                alan[n, sno] = (t, h, p, k)
            if abs(k - cbr) > (1 if guc else 0):           # yarıda kalan yuvarlama farkı
                H("doluluk farklı", t, n, k, cbr)
        elif e == "TELSCI":
            sci += 1
        elif e == "TELRX":
            g, sno, cm = int(v[3]), int(v[4]), int(v[5])
            c["alim"] += 1
            if (g, sno) not in alan:
                H("gönderilmemiş mesaj alındı", v)
                continue
            x = alan[g, sno]
            if x[0] in tx[n]:
                H("kendi yayını sırasında alım", v)
            sonAl[n, g] = t
            if eb:
                if x[0] > sonTx.get(n, -1):
                    ebN[n][0] += 1
                    ebN[n][1] += bitler(adr[n]) <= x[1]
            else:
                for i, d in enumerate(x[1]):
                    if d is None:
                        continue
                    r = toplam[n, x[0] - 1 - i]
                    for o in ((0,) if cm > 30000 else (0, 3)):
                        r[o] += 1
                        r[o + 1] += d & 3 == 3
                        r[o + 2] += d & 12 == 12
                if x[2]:
                    alinan[n][g] = (x[0] + x[2][0], x[2][1])
        elif e == "KALEV" and iz:
            son, bas, kan, r1, a1, r2, a2, yeter, tut = map(int, v[3:12])
            c["keep_karari"] += 1
            y = [(toplam[n, son - 100 * m][3], toplam[n, son - 100 * m][4 + kan // 2]) if bas <= son - 100 * m < t and (n, son - 100 * m) in toplam else (0, 0) for m in (1, 2)]
            if [(r1, a1), (r2, a2)] != y:
                H("rapor toplamı farklı", v, y)
        elif e == "HUYG" and iz:
            hava, kan, duyuru = int(v[3]), int(v[4]), int(v[6])
            c["son_denetim"] += 1
            b = any(k == kan and 0 <= hava - p <= 200 and (hava - p) % 100 == 0 for p, k in alinan[n].values())
            c["duyuru_cakismasi"] += duyuru
            if b != bool(duyuru):
                H("duyuru bilgisi farklı", v, b)
        elif e == "EBEV":
            st, N, a, qq, deg = int(v[3]), int(v[4]), int(v[5]), float(v[6]), int(v[7])
            c["eb_karar"] += 1
            c["eb_degisim"] += deg
            if abs(qq - q(N, a)) > 1e-5 or a > N or (deg and qq <= 0) or st != sonTx.get(n):
                H("EB kararı tutarsız", v, q(N, a), sonTx.get(n))
            if iz and [N, a] != ebN[n]:
                H("EB sayımı farklı", v, ebN[n])
        elif e == "AWAR2":
            c["farkindalik"] += 1
            eksik = {int(x.split(":")[0]) for x in v[4:]}
            if iz:
                c["eksik_komsu"] += len(eksik)
                for g in eksik:
                    if t - sonAl.get((n, g), -10**6) < 1000:
                        H("duyulmuş komşu eksik sayıldı", v, g)
    c["sci"] = sci
    return c, hata


def icerik(yol, eb):
    """Gönderilen harita ya da filtre, o araç için yazılı alımlardan yeniden kurulur. Bir blok, yayınından 1 ms sonra ve o ms'deki bütün
    gönderimlerin ardından çözülür: harita t - 2 ve öncesini bilir, filtre t0 - 1 <= dilim <= t - 2 aralığını taşır (t0: önceki yayın)."""
    adr, tel, tx, al = {}, defaultdict(list), defaultdict(dict), defaultdict(set)
    for v in satir(yol):
        n = int(v[2])
        if v[0] == "PLAN":
            adr[n] = adres(v[3])
        elif v[0] == "HTX":
            tx[n][ms(v[1])] = int(v[3])
        elif v[0] == "TEL":
            b = bytes.fromhex(v[4])
            tel[n].append((ms(v[1]), int(v[3]), kume(W.unpack_filter(b)[0]) if eb else W.unpack(b)[0]))
        elif v[0] == "TELRX":
            al[n].add((int(v[3]), int(v[4])))
    an = {(n, s): t for n, l in tel.items() for t, s, _ in l}
    say, hata, son = 0, 0, max(an.values())
    for n, l in tel.items():
        coz = defaultdict(list)
        for g, s in al[n]:
            coz[an[g, s]].append(g)
        onc = -10**6
        for t, _, x in l:
            if t < son - 20:                               # kaydın sonunda uygulamaya henüz ulaşmamış bloklar olabilir
                say += 1
                if eb:
                    b = set().union(*(bitler(adr[g]) for u in range(max(0, onc - 1, t - 4000), t - 1) for g in coz.get(u, ())))
                    hata += x != b
                else:
                    for i in range(1, 100):
                        u = t - 1 - i
                        if u >= 0 and u not in tx[n]:
                            m = 0
                            for g in coz.get(u, ()):
                                m |= 3 << tx[g][u]
                            hata += x[i] != m
            onc = t
    return dict(alan=say, hata=hata, gecti=say > 1000 and hata == 0)


def guc(yol):
    """Güç kuralı, doluluk artık 1/255 adımla geliyor: kullanılan en büyük değer kendi ölçümü ya da son 1 s'de pakette gönderilmiş bir değer olmalı."""
    P, duz, pencere, sayac, yayin, n, ust, tx, hata, hgu = {}, {}, deque(), Counter(), {}, 0, 0, 0, 0, 0
    for v in satir(yol):
        e, t, u = v[0], ms(v[1]), int(v[2])
        if e == "GUC":
            n += 1
            d, o, p = map(float, v[4:7])
            hata += abs(P.get(u, 23.0) + .5 * (DG.hedef(o) - P.get(u, 23.0)) - p) > 1e-5 or o < d - 1e-6
            while pencere and t - pencere[0][0] > 1105:
                sayac[pencere.popleft()[1]] -= 1
            if o > d + 1e-6:
                ust += 1
                k = round(255 * o)
                hata += abs(255 * o - k) > 2e-3 or sayac[k] <= 0
            P[u], duz[u] = p, d
        elif e == "TEL":
            b = bytes.fromhex(v[4])
            k = b[1] if b[0] == 128 else W.unpack(b)[2]
            pencere.append((t, k))
            sayac[k] += 1
            yayin[u, t] = math.floor(P.get(u, 23.0) + .5)
        elif e == "RESULT" and int(v[5]) != -1:
            tx += 1
            hgu += int(v[5]) != yayin.get((u, int(v[4])))
    return dict(adim=n, komsudan_gelen=ust, hata=hata, olculen_yayin=tx, yayin_gucu_hatasi=hgu, gecti=n > 1000 and ust > 100 and not hata and not hgu)


def dilim_disi(yol):
    """Kendi yayın dilimi: yeni seçilen yerin bir dönem öncesinde araç yayın yapmamış olmalı (kalma planı hariç)."""
    tx, hata, say = defaultdict(set), 0, 0
    for v in satir(yol):
        if v[0] == "HTX":
            tx[int(v[2])].add(ms(v[1]))
        elif v[0] == "RESEL" and "la_t" not in v[3]:
            say += 1
            hata += int(v[4]) - 100 in tx[int(v[2])]
        elif v[0] == "LAEV" and v[3] == "plan" and v[4] == "1" and v[5] == "0":
            say += 1
            hata += int(v[7]) - 200 in tx[int(v[2])]
    return dict(secim=say, hata=hata, gecti=say > 50 and hata == 0)


def kol(yol, ad, iz):
    eb, p = ad.startswith("EB"), ad.endswith("-P")
    c, h = izle(yol, eb, p, iz)
    r = dict(sayac=dict(c), hata=len(h), ornek=h[:5], kendi_dilimi=dilim_disi(yol))
    ok = not h and r["kendi_dilimi"]["gecti"] and c["gonderim"] > 1000
    if eb:
        ok &= c["eb_karar"] > 500 and c["eb_degisim"] > 0 and c["eb_degisim"] >= c["eb_yeniden_secim"] > 0
    else:
        r["keep"] = DG.kal(yol)
        ok &= r["keep"]["gecti"] and c["duyurulan_plan"] > 100 and c["en_uzak"] <= 198
        if ad.startswith("SPLIT"):
            r["split"] = CD.cift(yol, 3990 if iz else 10**9)
            ok &= r["split"]["gecti"]
    if p:
        r["guc"] = guc(yol)
        ok &= r["guc"]["gecti"] if not iz else not r["guc"]["hata"] and not r["guc"]["yayin_gucu_hatasi"]
    if iz:
        r["icerik"] = icerik(yol, eb)
        ok &= r["icerik"]["gecti"]
        ok &= c["sci"] > c["alim"] > 10000 and c["farkindalik"] > 50        # yalnız SCI'si çözülen mesajlar var ve bilgi vermiyor
    r["gecti"] = bool(ok)
    return r


def kapi():
    z = lambda k, t: D / f"kisa/{k}-{t}/load.tsv.gz"
    r = dict(model=Path(os.environ["V2X_MODEL"]).parent.name if "V2X_MODEL" in os.environ else None, eski={f"{k}-{t}": DG.esit(ESKI / f"{k}-{t}/load.tsv.gz", z(k, t)) for k, t in (("KALC", 871), ("KAL-GUC-C", 801))},
             kollar={f"{k}-{t}": kol(z(k, t), k, True) for k, t in (("EB", 961), ("KEEP", 961), ("SPLIT", 971), ("EB-P", 981), ("SPLIT-P", 981))},
             uretim_ayni=CD.uretim(z("EB", 961)) == CD.uretim(z("KEEP", 961)) and CD.uretim(z("EB-P", 981)) == CD.uretim(z("SPLIT-P", 981)))
    r["gecti"] = all(v["ayni"] for v in r["eski"].values()) and all(v["gecti"] for v in r["kollar"].values()) and r["uretim_ayni"]
    return r, D / "kisa/kapi.json"


def seri():
    r = {}
    for bas, ek in ((971, ""), (961, ""), (981, "-P")):
        for t in range(bas, bas + 5):
            y = {k + ek: D / f"seri/{k}{ek}-{t}/load.tsv.gz" for k in ("EB", "KEEP", "SPLIT")}
            u = [CD.uretim(p) for p in y.values()]
            rota = {(p.parent / "highway.rou.xml").read_bytes() for p in y.values()}
            r[t] = {k: kol(p, k, False) for k, p in y.items()}
            r[t]["eslesme"] = dict(uretim_ayni=u[0] == u[1] == u[2], rota_ayni=len(rota) == 1)
            r[t]["gecti"] = all(r[t]["eslesme"].values()) and all(r[t][k]["gecti"] for k in y)
    r["gecti"] = all(v["gecti"] for v in r.values())
    return r, D / "seri/denetim.json"


if __name__ == "__main__":
    s, f = dict(kapi=kapi, seri=seri)[sys.argv[1]]()
    f.write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(s, indent=1, ensure_ascii=False))
    sys.exit(not s["gecti"])
