from team_keys import team_key
import json
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict
from veri_baglantisi import verileri_al
from motorlar import pusula, atlas, radar, tempo, matrix, mersin
ARSIV = Path(__file__).resolve().parent / "mersin_kalici_arsiv.json"

def tarih(s):
    return datetime.fromisoformat(
        s.replace("Z", "+00:00")
    )

def hazirla():
    veri = verileri_al()
    ligler = defaultdict(list)
    takimlar = defaultdict(list)
    simdi = datetime.now(timezone.utc)
    gorulen = set()

    hatalar = []
    for mac in veri["gecmis"]:
        try:
            lig = mac["lig"]
            ident = mac["id"]
            if not isinstance(lig, str) or not lig.strip() or ident is None or not str(ident).strip():
                raise ValueError("lig veya mac kimligi eksik")
            kimlik = (lig, str(ident))
            if kimlik in gorulen:
                continue
            if tarih(mac["tarih"]) >= simdi:
                continue
            if any(type(mac.get(k)) is not int or mac[k] < 0 for k in ("ev_gol", "dep_gol")):
                raise ValueError("gecersiz skor")
            ev = team_key(lig, mac["ev"])
            dep = team_key(lig, mac["dep"])
            if not ev or not dep or ev == dep:
                raise ValueError("gecersiz takimlar")
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            hatalar.append({"id": str(mac.get("id", "")) if isinstance(mac, dict) else "", "neden": str(exc)})
            continue
        gorulen.add(kimlik)
        ligler[lig].append(mac)
        takimlar[(lig, "h", ev)].append(mac)
        takimlar[(lig, "a", dep)].append(mac)

    return {
        "ligler": ligler,
        "takimlar": takimlar,
        "fikstur": veri["fikstur"],
        "mac_sayisi": len(gorulen),
        "gecmis_hatalari": hatalar,
        "fikstur_hatalari": veri.get("fikstur_hatalari", [])
    }
def hesapla(veri):
    sayac = defaultdict(int)

    for mac in veri["fikstur"]:
        lig = mac["lig"]

        gecmis = veri["ligler"].get(lig, [])

        ev = veri["takimlar"].get(
            (lig, "h", team_key(lig, mac["ev"])), []
        )

        dep = veri["takimlar"].get(
            (lig, "a", team_key(lig, mac["dep"])), []
        )

        p = pusula(gecmis)
        a = atlas(gecmis, ev, dep)
        r = radar(gecmis, ev, dep)
        t = tempo(gecmis)

        modeller = {
            "PUSULA X": p,
            "ATLAS X": a,
            "RADAR X": r,
            "TEMPO X": t,
            "MATRIX X": matrix([p, a, t]),
            "MERSIN": mersin([p, a, t])
        }

        for isim, sonuc in modeller.items():
            if sonuc is not None:
                sayac[isim] += 1

    print("MERSIN V12 MOTOR KONTROLU")

    for isim in (
        "PUSULA X", "ATLAS X", "RADAR X",
        "TEMPO X", "MATRIX X", "MERSIN"
    ):
        print(isim, "AKTIF MAC:", sayac[isim])
if __name__ == "__main__":
    veri = hazirla()
    print("MERSIN LAB V11")
    print("GECMIS MAC:", veri["mac_sayisi"])
    print("TOPLAM LIG:", len(veri["ligler"]))
    print("GUNCEL FIKSTUR:", len(veri["fikstur"]))
    hesapla(veri)
