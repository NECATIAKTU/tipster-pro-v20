import json
from collections import defaultdict
from .history_bridge import identity, signature
from datetime import datetime, timezone
from pathlib import Path

from dunya_veri_merkezi.dogrulama import (
    normalize,
    tarih_dogrula,
    mac_anahtari,
    skor_dogrula,
    pasif_arsiv_ligi,
)

SOURCE = Path(__file__).resolve().parents[1] / "mersin_lab/mersin_kalici_arsiv.json"


def merge_mersin_history(history, blocked=None, now=None):
    now = now or datetime.now(timezone.utc)
    blocked = set(blocked or ())
    result = list(history)

    report = {
        "status": "NO_DATA",
        "added": 0,
        "leagues": {},
        "rejected": 0,
        "duplicates": 0,
        "conflicts": 0,
        "ambiguous": 0,
    }

    try:
        with SOURCE.open(encoding="utf-8") as response:
            data = json.load(response)

        records = data["maclar"]

        if not isinstance(records, list):
            raise ValueError("Invalid archive")

        existing = {r["id"] for r in history}
        known_matches = defaultdict(list)
        names = defaultdict(set)
        for r in history:
            known_matches[signature(r)].append(r)
            for field in ("home", "away"):
                names[(r["league"], identity(r["league"], r[field]))].add(r[field])
        candidates = {}
        conflicts = set()

        for raw in records:
            if not isinstance(raw, dict):
                continue

            league = str(raw.get("lig") or "").strip().lower()
            home = str(raw.get("ev") or "").strip()
            away = str(raw.get("dep") or "").strip()

            dt = tarih_dogrula(raw.get("tarih"))
            hg = raw.get("ev_gol")
            ag = raw.get("dep_gol")

            if (
                not league
                or pasif_arsiv_ligi(league)
                or dt is None
                or dt.date() >= now.date()
                or not normalize(home)
                or not normalize(away)
                or normalize(home) == normalize(away)
                or not skor_dogrula(hg)
                or not skor_dogrula(ag)
            ):
                report["rejected"] += 1
                continue

            # Resolve only unambiguous league-scoped identities.
            hnames = names.get((league, identity(league, home)), set())
            anames = names.get((league, identity(league, away)), set())
            if len(hnames) > 1 or len(anames) > 1:
                report["ambiguous"] += 1
                continue
            day = dt.date().isoformat()
            raw_key = mac_anahtari({"lig_kodu": league, "tarih": day,
                                    "ev_sahibi": home, "deplasman": away})
            if raw_key in blocked:
                continue
            home = next(iter(hnames), home)
            away = next(iter(anames), away)
            sig = (league, day, identity(league, home), identity(league, away))
            if sig in known_matches:
                if any((r["home_goals"], r["away_goals"]) != (hg, ag)
                       for r in known_matches[sig]):
                    report["conflicts"] += 1
                else:
                    report["duplicates"] += 1
                continue
            if sig[2] == sig[3]:
                report["rejected"] += 1
                continue

            key = mac_anahtari({
                "lig_kodu": league,
                "tarih": day,
                "ev_sahibi": home,
                "deplasman": away,
            })

            if key in existing or key in blocked:
                continue

            row = {
                "id": key,
                "league": league,
                "home": home,
                "away": away,
                "home_key": normalize(home),
                "away_key": normalize(away),
                "date": day,
                "kickoff": dt.isoformat(),
                "date_only": False,
                "home_goals": hg,
                "away_goals": ag,
                "source": "ESPN",
                "season": None,
                "status": "FINISHED",
            }

            if sig in candidates:
                if candidates[sig] != row:
                    conflicts.add(sig)
                continue

            candidates[sig] = row

        report["conflicts"] += len(conflicts)
        for sig, row in candidates.items():
            if sig in conflicts:
                continue

            result.append(row)
            league = row["league"]

            report["leagues"][league] = (
                report["leagues"].get(league, 0) + 1
            )

            report["added"] += 1

        report["status"] = (
            "UPDATED" if report["added"] else "NO_NEW_DATA"
        )

        return result, report

    except Exception as error:
        report["status"] = "ERROR"
        report["error"] = str(error)
        return history, report
