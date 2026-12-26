"""Donanım ataması, C++'taki KarmaCekirdek.h'ten ayrı yazılmış Python karşılığı. Analiz ve denetim bunu kullanır."""
PAY = 0.5


M = 2**64


def karistir(h):                                   # MurmurHash3 fmix64; FNV-1a'nın üst bitleri son karaktere duyarsız
    h ^= h >> 33
    h = h * 0xff51afd7ed558ccd % M
    h ^= h >> 33
    h = h * 0xc4ceb9fe1a85ec53 % M
    return h ^ h >> 33


def sayi(ad, tohum):
    h = 14695981039346656037
    for b in f"karma|{ad}#{tohum}".encode():
        h = (h ^ b) * 1099511628211 % M
    return (karistir(h) >> 11) / 9007199254740992


def donanimli(ad, tohum, pay=PAY):
    return sayi(ad, tohum) < pay
