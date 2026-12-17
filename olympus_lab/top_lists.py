"""OLYMPUS LAB - Independent TOP lists."""

from datetime import datetime, timedelta, timezone
from math import isfinite

from .config import ENGINES, TOP_LINES, TOP_LISTS, TIMEZONE
from motor_ulke_filtresi import izin_var


def build_top_lists(archive, now=None):
    now = now or datetime.now(timezone.utc)

    if now.tzinfo is None:
        raise ValueError("Timezone required")

    today = now.astimezone(TIMEZONE).date()
    output = {}

    for engine in ENGINES:
        candidates = []

        for record in archive.values():
            if record["engine"] != engine or not izin_var(engine, record.get("league")):
                continue

            if record["status"] != "BEKLIYOR":
                continue

            try:
                kickoff = datetime.fromisoformat(record["kickoff"])
            except (KeyError, TypeError, ValueError):
                continue

            if kickoff.tzinfo is None:
                continue

            if kickoff <= now:
                continue

            local_date = kickoff.astimezone(
                TIMEZONE
            ).date()

            probabilities = record.get("probabilities")
            if not isinstance(probabilities, dict):
                continue
            for line in TOP_LINES:
                probability = probabilities.get(str(line))
                if (type(probability) not in (int, float)
                        or not 0 <= probability <= 1
                        or not isfinite(probability)):
                    continue

                candidates.append({
                    "match_id": record["match_id"],
                    "engine": engine,
                    "league": record["league"],
                    "home": record["home"],
                    "away": record["away"],
                    "date": local_date.isoformat(),
                    "kickoff": record["kickoff"],
                    "line": line,
                    "probability": probability,
                })

        output[engine] = {}

        for name, (limit, days) in TOP_LISTS.items():
            end = today + timedelta(days=days)

            eligible = [
                r for r in candidates
                if today.isoformat() <= r["date"]
                < end.isoformat()
            ]

            if name != "TOP20_MIX":
                eligible.sort(
                    key=lambda r: (
                        -r["probability"],
                        -r["line"],
                        r["kickoff"],
                    )
                )
            else:
                eligible.sort(
                    key=lambda r: (
                        -(r["probability"]
                          * (r["line"] / 2.5) ** 0.35),
                        r["kickoff"],
                    )
                )

            selected = []
            used = set()

            for row in eligible:
                if row["match_id"] in used:
                    continue

                selected.append(row)
                used.add(row["match_id"])

                if len(selected) == limit:
                    break

            output[engine][name] = {
                "requested": limit,
                "available": len(selected),
                "predictions": selected,
            }

    return output
