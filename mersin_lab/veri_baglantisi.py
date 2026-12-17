import json
from urllib.request import urlopen
from datetime import datetime, timezone
from pathlib import Path
from collections import defaultdict
try:
    from .team_keys import team_key
except ImportError:
    from team_keys import team_key
SOURCE = Path(__file__).resolve().parent.parent / "v18_tahmin_arsivi.json"


def verileri_al():
    with SOURCE.open("r", encoding="utf-8") as response:
        kayitlar = json.load(response)

    arsiv = Path(__file__).resolve().parent / "mersin_kalici_arsiv.json"
    with arsiv.open("r", encoding="utf-8") as dosya:
        gecmis = json.load(dosya)["maclar"]
    try:
        from .shared_history import recover
    except ImportError:
        from shared_history import recover
    gecmis, recovery = recover(gecmis)
    fikstur = []
    simdi = datetime.now(timezone.utc)

    hatalar = []
    adaylar = defaultdict(list)
    for kayit in kayitlar:
        try:
            mac = kayit["mac"]
            veri = {
                "id": kayit["kimlik"], "lig": mac["lig_kodu"],
                "tarih": mac["tarih"], "ev": mac["ev_sahibi"],
                "dep": mac["deplasman"]
            }
            if any(not isinstance(veri[k], str) or not veri[k].strip() for k in ("id", "lig", "ev", "dep")):
                raise ValueError("eksik fikstur kimligi")
            if team_key(veri["lig"], veri["ev"]) == team_key(veri["lig"], veri["dep"]):
                raise ValueError("ayni takim")
            tarih = datetime.fromisoformat(veri["tarih"].replace("Z", "+00:00"))
            if tarih.tzinfo is None:
                raise ValueError("saat dilimi eksik")
            if tarih > simdi:
                imza = (tarih.astimezone(timezone.utc), team_key(veri["lig"], veri["ev"]), team_key(veri["lig"], veri["dep"]))
                adaylar[(veri["lig"], veri["id"])].append((imza, veri))
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            hatalar.append({"id": str(kayit.get("kimlik", "")) if isinstance(kayit, dict) else "", "neden": str(exc)})

    # Conflicting identities cannot be safely published; unrelated fixtures survive.
    for (_, ident), rows in adaylar.items():
        if len({sig for sig, _ in rows}) != 1:
            hatalar.append({"id": ident, "neden": "celiskili fikstur kimligi"})
            continue
        fikstur.append(rows[0][1])
        if len(rows) > 1:
            hatalar.append({"id": ident, "neden": "tekrarlanan fikstur kimligi", "adet": len(rows)-1})

    return {
        "gecmis": gecmis,
        "shared_history_recovery": recovery,
        "fikstur": fikstur,
        "fikstur_hatalari": hatalar
    }


if __name__ == "__main__":
    veri = verileri_al()
    print("Gecmis mac:", len(veri["gecmis"]))
    print("Guncel fikstur:", len(veri["fikstur"]))
