"""V20 league coverage registry. No automatic activation or network access."""
from collections import Counter
from datetime import datetime, timezone
from v20_kabul import snapshot_now, read, write, OUT, ROOT, utc
from v18_lig_kapsam_denetimi import read_league_registry, COUNTRIES
from v20_dvm_audit import inspect
from v20_dvm_gate import eligible_fixtures


def build(base, catalog, mapping, history, bank, now):
    names = {x['kod']: x['ad'] for x in catalog['adaylar']}
    names.update({x['kod']: x['lig'] for x in mapping['ligler']})
    names.update(base)
    sources = mapping['kaynak_eslestirmeleri']
    hist = Counter(r['lig'] for r in history if utc(r['tarih']) < now)
    recent = Counter(r['lig'] for r in history if 0 < (now-utc(r['tarih'])).total_seconds() <= 180*86400)
    snapshot = inspect(bank, now)
    fixtures=eligible_fixtures(bank,now)
    fixture_counts=Counter(r["lig_kodu"] for r in fixtures.values())
    countries={x["kod"]:x["ulke"] for x in mapping["ligler"] if x.get("ulke")}
    prefixes = dict(COUNTRIES, cze='Çekya', cro='Hırvatistan', hun='Macaristan', rou='Romanya')
    rows=[]
    for code in sorted(set(names)|set(sources)|set(hist)|set(snapshot['leagues'])|set(fixture_counts)):
        d=snapshot['leagues'].get(code,{})
        rows.append(dict(kod=code,lig=names.get(code,code),ulke=countries.get(code,prefixes.get(code.split('.')[0],code.split('.')[0])),
            v18_temel=code in base, dvm_kaynak_sayisi=len(sources.get(code,[])),
            gecmis=hist[code], gecmis_180=recent[code], dvm_gecmis=d.get('exact_history',0),
            fikstur_anlik=fixture_counts[code], kaynak_aktif_sayisi=sum(x.get("aktif") is True for x in sources.get(code,[])), pasif_arsiv=code in mapping.get('pasif_arsiv_ligleri',[]),
            canli='DOGRULANMADI', aktif=False, tahmin_uygun=False))
    return dict(as_of=now.isoformat(), snapshot_stale=snapshot['snapshot_stale'], live_verified=False, eligible_fixture_ids=sorted(fixtures),
        summary=dict(total=len(rows),v18_base=sum(r['v18_temel'] for r in rows), mapped=sum(r['dvm_kaynak_sayisi']>0 for r in rows),
        history=sum(r['gecmis']>0 for r in rows),recent=sum(r['gecmis_180']>0 for r in rows),fixture_snapshot=sum(r['fikstur_anlik']>0 for r in rows),active=0), leagues=rows)


def main():
    report=build(read_league_registry(ROOT/'fikstur_yeni.py'),read('dvm_world_catalog_v1.json'),read('dunya_veri_merkezi/lig_haritasi.json'),read('v20_data/history.json'),read('dunya_veri_merkezi/veri_bankasi.json'),snapshot_now())
    write(OUT/'league_stage4.json',report)
    print(report['summary'])
if __name__=='__main__': main()
