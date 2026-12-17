import json
import argparse
import re
import os
import tempfile
import sys
import time
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from pathlib import Path


LIGLER = [
    "eng.1", "eng.2", "eng.3", "eng.4", "eng.5",
    "esp.1", "esp.2",
    "ger.1", "ger.2", "ger.3",
    "ita.1", "ita.2",
    "fra.1", "fra.2",
    "tur.1", "tur.2",
    "ned.1", "ned.2",
    "por.1", "bel.1",
    "sco.1", "sco.2",
    "aut.1", "sui.1",
    "gre.1", "den.1",
    "nor.1", "swe.1",
    "pol.1", "arg.1", "bra.1",
    "jpn.1", "aus.1", "rsa.1",
    "arg.2", "bol.1", "chi.1",
    "ecu.1", "ind.1", "ksa.1",
    "par.1", "per.1", "uru.1",
    "mex.1", "usa.1", "ven.1",
    "col.1",
    "arg.3", "crc.1", "hon.1", "gua.1"

]



def recovery_scope():
    # Explicit manual opt-in; reuse the central candidate list, not a second copy.
    root = str(Path(__file__).resolve().parents[1])
    if root not in sys.path:
        sys.path.insert(0, root)
    from v20_recovery_scope import RECOVERY_LEAGUES
    return tuple(dict.fromkeys((*LIGLER, *RECOVERY_LEAGUES)))

GUN = 7
CIKTI = Path("mersin_gecmis.json")


def indir(lig, gun):
    tarih = gun.strftime("%Y%m%d")

    url = (
        "https://site.api.espn.com/apis/site/v2/"
        f"sports/soccer/{lig}/scoreboard"
        f"?dates={tarih}&limit=500"
    )

    req = Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urlopen(req, timeout=20) as cevap:
        return json.load(cevap)


def ayikla(veri, lig, gun=None, hatalar=None):
    # A bad event must not discard unrelated valid events.
    if not isinstance(veri, dict) or not any(isinstance(x, dict) and x.get("slug") == lig for x in veri.get("leagues", [])):
        raise ValueError("Lig kaynak tarafindan dogrulanmadi")
    events = veri.get("events")
    if not isinstance(events, list) or len(events) >= 500:
        raise ValueError("Gecersiz veya kesilmis mac listesi")
    rows = {}; seen = set(); duplicates = set()
    def identity(value):
        if not re.fullmatch(r"[0-9]{1,20}", str(value)):
            raise ValueError("Gecersiz kimlik")
        return str(value)
    def score(value):
        if not re.fullmatch(r"[0-9]{1,2}", str(value)):
            raise ValueError("Gecersiz skor")
        return int(value)
    def stamp(value):
        t = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if t.tzinfo is None: raise ValueError("Saat dilimi eksik")
        return t.astimezone(timezone.utc)
    for m in events:
        ident = ""
        try:
            ident = identity(m["id"])
            if ident in seen:
                duplicates.add(ident)
                raise ValueError("Tekrarlanan mac")
            seen.add(ident)
            durum = m["status"]["type"]
            if durum.get("name") not in ("STATUS_FULL_TIME", "STATUS_FINAL"):
                continue
            if durum.get("completed") is not True: raise ValueError("Sonuc kesin degil")
            comps = m["competitions"]
            if len(comps) != 1 or identity(comps[0]["id"]) != ident: raise ValueError("Mac kimligi uyusmuyor")
            c = comps[0]
            cs = c["status"]["type"]
            if cs.get("completed") is not True or cs.get("name") not in ("STATUS_FULL_TIME", "STATUS_FINAL"): raise ValueError("Sonuc durumu uyusmuyor")
            tarih = stamp(m["date"])
            if stamp(c["date"]) != tarih or tarih >= datetime.now(timezone.utc): raise ValueError("Mac tarihi uyusmuyor")
            # ESPN day boundaries may be local, so allow adjacent UTC days.
            if gun is not None and abs((tarih.date() - gun).days) > 1: raise ValueError("Mac sorgu tarihi disinda")
            teams = c["competitors"]
            if len(teams) != 2 or {t["homeAway"] for t in teams} != {"home", "away"}: raise ValueError("Takim rolleri")
            by = {t["homeAway"]: t for t in teams}; ev, dep = by["home"], by["away"]
            names = [t["team"]["displayName"] for t in (ev, dep)]
            ids = [identity(t["team"]["id"]) for t in (ev, dep)]
            if any(not isinstance(n, str) or not n.strip() for n in names) or names[0].strip().casefold() == names[1].strip().casefold() or ids[0] == ids[1]: raise ValueError("Takim kimligi")
            rows[ident] = dict(id=ident, lig=lig, tarih=m["date"], ev=names[0], dep=names[1], ev_id=ids[0], dep_id=ids[1], ev_gol=score(ev["score"]), dep_gol=score(dep["score"]))
        except (KeyError, ValueError, TypeError, AttributeError, IndexError) as exc:
            if hatalar is not None: hatalar.append((lig, str(gun), ident, str(exc)))
    return [row for ident, row in rows.items() if ident not in duplicates]


def calistir(recovery=False):
    bugun = datetime.now(timezone.utc).date()

    kayitlar = {}
    hatalar = []

    
    arsiv_dosya = Path("mersin_kalici_arsiv.json")
    arsiv = json.loads(
        arsiv_dosya.read_text(encoding="utf-8")
    ) if arsiv_dosya.exists() else {"maclar": []}

    lig_sayilari = {}
    for mac in arsiv["maclar"]:
        lig_kodu = mac["lig"]
        lig_sayilari[lig_kodu] = lig_sayilari.get(lig_kodu, 0) + 1

    for lig in (recovery_scope() if recovery else LIGLER):
        lig_maclari = {}
        gun_sayisi = 35 if lig_sayilari.get(lig, 0) < 30 else GUN

        for i in range(1, gun_sayisi + 1):

            gun = bugun - timedelta(days=i)

            try:
                veri = indir(lig, gun)
                for mac in ayikla(veri, lig, gun, hatalar):
                    key = (lig, mac["id"])
                    lig_maclari[key] = mac
                    kayitlar[key] = mac

            except Exception as hata:
                hatalar.append((lig, str(gun)))
                print(lig, gun, "HATA:", hata)

            time.sleep(0.3)

        print(lig, "MAC:", len(lig_maclari))

    if not kayitlar:
        raise RuntimeError(
            "Hic veri alinamadi. Arsiv korundu."
        )

    if hatalar:
        print("UYARI: Kismi veri toplandi.")
        print("Hatali sorgu sayisi:", len(hatalar))

        for hata in hatalar:
            print("VERI HATASI:", hata)

    rapor = {
        "sistem": "MERSIN LAB V05",
        "kaynak": "ESPN",
        "olusturulma": datetime.now(
            timezone.utc
        ).isoformat(),
        "mac_sayisi": len(kayitlar),
        "maclar": list(kayitlar.values())
    }

    # Atomic staging output: keep the previous file if serialization/write fails.
    fd, temp = tempfile.mkstemp(dir=CIKTI.parent, prefix=CIKTI.name + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(rapor, f, indent=2, ensure_ascii=False)
        os.replace(temp, CIKTI)
    finally:
        if os.path.exists(temp): os.unlink(temp)

    print("TOPLAM GECMIS MAC:", len(kayitlar))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--recovery", action="store_true")
    calistir(recovery=parser.parse_args().recovery)
