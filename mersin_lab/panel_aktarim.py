from team_keys import team_key
import json
import math
from pathlib import Path
from datetime import datetime, timezone
from motor_ulke_filtresi import izin_var, sahip
from entegrasyon import hazirla
from motorlar import (
    LINES, pusula, atlas, radar,
    tempo, matrix, mersin
)

CIKTI = Path(__file__).resolve().parent / "mersin_panel.json"


def yuzdeler(sonuc):
    if sonuc is None:
        return None

    if len(sonuc) != len(LINES):
        raise ValueError("Model uzunluk hatasi")

    if any(
        type(p) not in (int, float) or not math.isfinite(p) or not 0 <= p <= 1
        for p in sonuc
    ):
        raise ValueError("Gecersiz olasilik")

    if any(a < b for a, b in zip(sonuc, sonuc[1:])):
        raise ValueError("Olasilik sirasi hatasi")

    return {
        str(c): round(p * 100, 2)
        for c, p in zip(LINES, sonuc)
    }


def aktar():
    veri = hazirla()
    simdi = datetime.now(timezone.utc)
    kayitlar = []
    gorulen = set()

    for mac in veri["fikstur"]:
        baslangic = datetime.fromisoformat(
            mac["tarih"].replace("Z", "+00:00")
        )

        if baslangic <= simdi or not izin_var("MERSIN", mac.get("lig")):
            continue

        kimlik = (mac["lig"], str(mac["id"]))

        if kimlik in gorulen:
            continue

        gorulen.add(kimlik)

        lig = mac["lig"]

        gecmis = veri["ligler"].get(lig, [])

        ev = veri["takimlar"].get(
            (lig, "h", team_key(lig, mac["ev"])),
            []
        )

        dep = veri["takimlar"].get(
            (lig, "a", team_key(lig, mac["dep"])),
            []
        )

        owner = sahip(lig)
        # Ensemble components are local calculations for this fixture, not borrowed picks.
        ensemble = izin_var("MERSIN", lig) or owner == "MATRIX X"
        errors = {}
        def safe(name, fn, *args):
            try:
                value = fn(*args)
                if name != "RADAR X":
                    yuzdeler(value)
                return value
            except Exception as exc:
                errors[name] = str(exc)
                return None
        p = safe("PUSULA X", pusula, gecmis) if ensemble or owner == "PUSULA X" else None
        a = safe("ATLAS X", atlas, gecmis, ev, dep) if ensemble or owner == "ATLAS X" else None
        r = safe("RADAR X", radar, gecmis, ev, dep) if owner == "RADAR X" else None
        t = safe("TEMPO X", tempo, gecmis) if ensemble or owner == "TEMPO X" else None
        mx = safe("MATRIX X", matrix, [p, a, t]) if owner == "MATRIX X" else None
        ms = safe("MERSIN", mersin, [p, a, t]) if izin_var("MERSIN", lig) else None
        outputs = {name: (value if name == "RADAR X" else yuzdeler(value))
                   if izin_var(name, lig) else None
                   for name, value in (("PUSULA X", p), ("ATLAS X", a), ("RADAR X", r),
                                       ("TEMPO X", t), ("MATRIX X", mx), ("MERSIN", ms))}
        selected_motor = owner if outputs.get(owner) is not None else "MERSIN"
        selected = outputs.get(selected_motor)
        # Keep MIX coverage separate from the assigned engine's coverage.
        motor_durumlari = {}
        for name, value in outputs.items():
            if not izin_var(name, lig):
                motor_durumlari[name] = "KAPSAM_DISI"
            elif value is not None:
                motor_durumlari[name] = "HESAPLANDI"
            elif name in errors:
                motor_durumlari[name] = "MOTOR_HATASI"
            else:
                motor_durumlari[name] = "YETERSIZ_VERI"
        if selected is None:
            selected_motor = None

        kayitlar.append({
            "id": mac["id"],
            "lig": lig,
            "tarih": mac["tarih"],
            "ev_sahibi": mac["ev"],
            "deplasman": mac["dep"],
            "hesaplama_zamani": simdi.isoformat(),
            "motor_hatalari": errors,
            "motor_durumlari": motor_durumlari,
            "durum": "DENEYSEL" if selected is not None
                     else "MOTOR_HATASI" if errors
                     else "YETERSIZ_VERI" if owner in outputs and owner != "RADAR X"
                     else "KAPSAM_DISI",
            "lig_gecmis_mac": len(gecmis),
            "ev_gecmis_mac": len(ev),
            "dep_gecmis_mac": len(dep),
            "motorlar": outputs,
            "yetkili_motor": owner,
            "gosterilen_motor": selected_motor,
            "olasiliklar": selected
        })

    aktif = sum(
        m["olasiliklar"] is not None
        for m in kayitlar
    )

    if not kayitlar or not aktif:
        raise RuntimeError(
            "Gecerli cikti yok. Eski dosya korundu."
        )

    motor_kapsami = {}
    for row in kayitlar:
        for name, status in row["motor_durumlari"].items():
            if status == "KAPSAM_DISI":
                continue
            counts = motor_kapsami.setdefault(name, {"uygun_mac": 0, "hesaplandi": 0,
                                                       "yetersiz_veri": 0, "motor_hatasi": 0})
            counts["uygun_mac"] += 1
            counts[status.lower()] += 1
    rapor = {
        "sistem": "MERSIN LAB V15",
        "mod": "DENEYSEL ARASTIRMA",
        "guncelleme": simdi.isoformat(),
        "gecmis_mac": veri["mac_sayisi"],
        "toplam_lig": len(veri["ligler"]),
        "toplam_fikstur": len(kayitlar),
        "aktif_mac": aktif,
        "yetersiz_veri": len(kayitlar) - aktif,
        "motor_kapsami": motor_kapsami,
        "maclar": kayitlar
    }

    gecici = CIKTI.with_suffix(".tmp")

    gecici.write_text(
        json.dumps(
            rapor,
            ensure_ascii=False,
            indent=2,
            allow_nan=False
        ),
        encoding="utf-8"
    )

    gecici.replace(CIKTI)

    print("MERSIN LAB V15 PANEL AKTARIM")
    print("TOPLAM FIKSTUR:", len(kayitlar))
    print("AKTIF MAC:", aktif)
    print("YETERSIZ VERI:", len(kayitlar) - aktif)
    print("DOSYA:", CIKTI.name)


if __name__ == "__main__":
    aktar()
