"""Yarım çift yönlü kilitlenme modeli: kayıtlarla sınama (keşif, ön planda yok, simülasyon başlatmaz).

Aynı milisaniyede gönderen iki araç birbirini duyamaz (yarım çift yön). Bu "kilit", ikisinden biri yer
değiştirene kadar sürer. Model:
  r_gen  : araç başına mesaj başına yer değiştirme oranı (bütün mesajlar)
  r_kil  : aynı oran, araç kilitliyken
  pi     : yer değiştiren aracın yeni zamanının belirli bir komşununkiyle çakışma olasılığı
  Kilit oluşumu 2*r_gen*pi, çözülmesi 2*r_kil  =>  kilitli zaman payı f = pi*r_gen/(pi*r_gen + r_kil)
  Kilit uzunluğu geometrik: P(L >= n) = (1 - 2 r_kil)^(n-1), ortalama 1/(2 r_kil).
  Sayaçla: r = q/mu (q: sayaç bitiminde ayrılma olasılığı, mu: ortalama sayaç).
Ölçülen f, ortalama kilit uzunluğu ve kuyruk payı, modelin öngörüsüyle karşılaştırılır.
Yalnız HTX (gönderim zamanı), RESEL (karar) ve konum kayıtlarını okur.
Yazar: sonuclar/hibrit/kilit-modeli/ozet.json
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "analiz/makale1_ikiz"))
from oynat import K, Iz  # noqa: E402

CIKTI = K / "kilit-modeli"
T0, T1, R = 6000, 21000, 300.0
KOSULAR = {}
for t in range(841, 846):
    KOSULAR[("ana", "WSLA99", t)] = K / f"kal/seri/WSLA99-{t}"
    KOSULAR[("ana", "Fixed", t)] = K / f"kal-kontrol/seri/KOR91-{t}"
    KOSULAR[("ana", "Keep", t)] = K / f"kal/seri/KAL-{t}"
for grp, rng in (("yogun", range(861, 866)), ("seyrek", range(871, 876))):
    for t in rng:
        KOSULAR[(grp, "WSLA99", t)] = K / f"trafik-cesit/seri/WSLA99-{t}"
        KOSULAR[(grp, "Keep", t)] = K / f"trafik-cesit/seri/KAL-{t}"
        KOSULAR[(grp, "Split", t)] = K / f"cift/seri/KALC-{t}"


def kos(anahtar):
    d = KOSULAR[anahtar]
    iz = Iz(d)
    tx = {}                                      # düğüm -> sıralı gönderim zamanları
    for t, n, c in iz.htx:
        tx.setdefault(iz.ix[n], []).append(t)
    for i in tx:
        tx[i] = np.array(sorted(tx[i]))
    by = {}
    for i, ts in tx.items():
        for t in ts:
            by.setdefault(int(t), []).append(i)
    # RESEL satırındaki sayaç değeri oynat.oku'da alınmadığı için ayrıca okunur
    import gzip
    sayac = []
    with gzip.open(d / "load.tsv.gz", "rt", encoding="utf8") as f:
        for s in f:
            if s.startswith("RESEL\t"):
                v = s.rstrip("\n").split("\t")
                if v[3] != "ilk" and len(v) > 6:
                    sayac.append(int(v[6]))
    mu = float(np.mean(sayac)) if sayac else float("nan")

    # 1) Yer değiştirmeler: ardışık iki gönderim arası 100 ms değilse
    deg_toplam = deg_kilit = msj_toplam = msj_kilit = 0
    pi_pay = pi_payda = 0
    xcache = {}

    def X(t):
        if t not in xcache:
            xcache[t] = iz.x(t)
        return xcache[t]

    def komsu_ayni(i, t):
        x = X(t)
        return [j for j in by.get(t, []) if j != i and np.isfinite(x[j]) and np.hypot(x[i] - x[j], iz.y[i] - iz.y[j]) <= R]

    for i, ts in tx.items():
        for a in range(len(ts) - 1):
            t, t2 = int(ts[a]), int(ts[a + 1])
            if not (T0 <= t < T1):
                continue
            x = X(t)
            if not (np.isfinite(x[i]) and 625 <= x[i] < 1125):
                continue
            k = bool(komsu_ayni(i, t))
            msj_toplam += 1
            msj_kilit += k
            if t2 - t > 150:                      # mesaj kaybı yok (DCC kapalı); büyük boşluk = çıkış
                continue
            ayrildi = t2 != t + 100
            deg_toplam += ayrildi
            deg_kilit += ayrildi and k
            if ayrildi and t2 < T1:
                x2 = X(t2)
                yak = [j for j in range(len(iz.ids)) if j != i and np.isfinite(x2[j]) and iz.gir[j] <= t2 < iz.cik[j]
                       and np.hypot(x2[i] - x2[j], iz.y[i] - iz.y[j]) <= R]
                pi_payda += len(yak)
                pi_pay += sum(1 for j in by.get(t2, []) if j in set(yak))

    # 2) Kilit bölümleri (sırasız çift), uzunluk ve bitiş nedeni
    son = {}
    bolum = []                                    # (uzunluk, çözüldü mü)
    for t in sorted(by):
        if not (T0 <= t < T1):
            continue
        g = by[t]
        if len(g) < 2:
            continue
        x = X(t)
        for a in range(len(g)):
            for b in range(a + 1, len(g)):
                i, j = sorted((g[a], g[b]))
                if not (np.isfinite(x[i]) and np.isfinite(x[j])):
                    continue
                if np.hypot(x[i] - x[j], iz.y[i] - iz.y[j]) > R:
                    continue
                if not (625 <= x[i] < 1125 or 625 <= x[j] < 1125):
                    continue
                e = son.get((i, j))
                if e and e[1] == t - 100:
                    e[0] += 1; e[1] = t
                else:
                    if e:
                        bolum.append(bitir((i, j), e, tx, X, iz))
                    son[(i, j)] = [1, t]
    for key, e in son.items():
        bolum.append(bitir(key, e, tx, X, iz))
    L = np.array([b[0] for b in bolum]); coz = np.array([b[1] for b in bolum])
    # f: 300 m içindeki yönlü çift-mesajlardan aynı zamanda gönderilenlerin payı (alıcı merkezde)
    return anahtar, dict(mu=mu, msj=msj_toplam, msj_kilit=msj_kilit, deg=deg_toplam, deg_kilit=deg_kilit,
                         pi_pay=pi_pay, pi_payda=pi_payda, L=L.tolist(), coz=coz.astype(int).tolist())


def bitir(key, e, tx, X, iz):
    """Bölümün bitişi: bir araç yer değiştirdiyse çözülmüş (1), pencere/menzil/çıkış ise sansürlü (0)."""
    i, j = key
    t = e[1] + 100
    if t >= T1:
        return (e[0], 0)
    ni = tx[i][tx[i] > e[1]]; nj = tx[j][tx[j] > e[1]]
    if len(ni) == 0 or len(nj) == 0:
        return (e[0], 0)
    x = X(t)
    if not (np.isfinite(x[i]) and np.isfinite(x[j])) or np.hypot(x[i] - x[j], iz.y[i] - iz.y[j]) > R:
        return (e[0], 0)
    if not (625 <= x[i] < 1125 or 625 <= x[j] < 1125):
        return (e[0], 0)
    return (e[0], int(ni[0] != t or nj[0] != t))


def km(L, coz, n):
    """Kaplan–Meier: P(L >= n)."""
    L = np.asarray(L); coz = np.asarray(coz)
    s = 1.0
    for k in range(1, n):
        risk = (L >= k).sum()
        if risk == 0:
            break
        s *= 1 - ((L == k) & (coz == 1)).sum() / risk
    return s


def main():
    CIKTI.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as ex:
        sonuc = dict(ex.map(kos, sorted(KOSULAR)))
    ozet = {}
    for grp in ("ana", "yogun", "seyrek"):
        for kol in ("WSLA99", "Fixed", "Keep", "Split"):
            ks = [k for k in sonuc if k[0] == grp and k[1] == kol]
            if not ks:
                continue
            S = lambda f: sum(sonuc[k][f] for k in ks)
            L = sum((sonuc[k]["L"] for k in ks), []); C = sum((sonuc[k]["coz"] for k in ks), [])
            r_gen = S("deg") / S("msj"); r_kil = S("deg_kilit") / max(S("msj_kilit"), 1)
            pi = S("pi_pay") / S("pi_payda")
            f_olc = S("msj_kilit") / S("msj")              # araç-mesaj başına kilitli payı (en az bir komşuyla)
            h = sum(C) / max(sum(L), 1)                    # kilit bölümü sona erme tehlikesi (çözülme / kilitli çift-mesaj)
            ozet[f"{grp}/{kol}"] = dict(
                kosu=len(ks), mu=float(np.mean([sonuc[k]["mu"] for k in ks])),
                r_gen=r_gen, r_kil=r_kil, oran=r_kil / r_gen, pi=pi,
                q_gen=r_gen * 10, q_kil=r_kil * 10,
                bolum=len(L), ort_L_olc=float(np.mean(L)), h_olc=h, h_model=2 * r_kil,
                ort_L_model=1 / (2 * r_kil),
                kuyruk20_olc=km(L, C, 20), kuyruk20_model=(1 - 2 * r_kil) ** 19,
                kuyruk10_olc=km(L, C, 10), kuyruk10_model=(1 - 2 * r_kil) ** 9,
                f_olc=f_olc, komsu=S("pi_payda") / max(S("deg"), 1),
                f_model=(S("pi_payda") / max(S("deg"), 1)) * pi * r_gen / r_kil)
    (CIKTI / "ozet.json").write_text(json.dumps(ozet, indent=1, ensure_ascii=False), encoding="utf-8")
    (CIKTI / "bolumler.json").write_text(json.dumps({"/".join(map(str, k)): dict(L=v["L"], coz=v["coz"]) for k, v in sonuc.items()}), encoding="utf-8")
    for k, v in ozet.items():
        print(k, {a: round(b, 4) if isinstance(b, float) else b for a, b in v.items()})


if __name__ == "__main__":
    main()
