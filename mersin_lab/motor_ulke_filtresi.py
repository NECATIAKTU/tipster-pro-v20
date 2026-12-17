"""Country ownership for new picks; research computations are not publication."""
import json
import re
from pathlib import Path

DOSYA = Path(__file__).resolve().parent / "motor_ulke_dagilimi.json"
if Path(__file__).resolve().parent.name == "mersin_lab":
    DOSYA = Path(__file__).resolve().parent.parent / "motor_ulke_dagilimi.json"

with DOSYA.open("r", encoding="utf-8") as f:
    DAGILIM = json.load(f)


def ulke_kodu(lig):
    if not isinstance(lig, str):
        return ""
    lig = lig.strip().lower()
    if not re.fullmatch(r"[a-z]{3}\.[a-z0-9]+(?:[._-][a-z0-9]+)*", lig):
        return ""
    return lig.split(".")[0]


def sahip(lig):
    country = ulke_kodu(lig)
    owners = [name for name, countries in DAGILIM.items()
              if country and isinstance(countries, list) and country in countries]
    return owners[0] if len(owners) == 1 else None


def izin_var(motor, lig):
    return isinstance(motor, str) and sahip(lig) is not None and (
        motor in {"CHAOS X", "MERSIN"} or sahip(lig) == motor
    )


def motor_maclari(motor, maclar):
    result = []
    for mac in maclar:
        if not isinstance(mac, dict):
            continue
        primary, secondary = mac.get("lig_kodu"), mac.get("lig")
        # Two explicit league codes must agree; never route an ambiguous fixture.
        if ulke_kodu(primary) and ulke_kodu(secondary) and primary.strip().lower() != secondary.strip().lower():
            continue
        if izin_var(motor, primary or secondary):
            result.append(mac)
    return result
