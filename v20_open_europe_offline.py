"""Offline, date-only research history; never inserts synthetic kickoff or publishes."""
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

DEFAULT = Path(__file__).resolve().parent / 'v20_data/open_europe_offline_stage7.json'

def load(path=DEFAULT):
    bank = json.loads(Path(path).read_text(encoding='utf-8'))
    rows = bank['records']
    digest = hashlib.sha256(json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()
    if bank.get('production') is not False or digest != bank['records_sha256'] or len(rows) != bank['count']:
        raise ValueError('research bank integrity failure')
    seen = set()
    provenance = {f['path']:(f['league'], f['source_blob_sha']) for f in bank['source_files']}
    for r in rows:
        key = (r['league'],r['match_date'],r['home'].casefold(),r['away'].casefold())
        d = date.fromisoformat(r['match_date'])
        ft = [r['home_goals'],r['away_goals']]; ht=r['half_time']
        if (key in seen or key[2] == key[3] or not key[2] or not key[3] or d.isoformat()!=r['match_date'] or
            not bank['window_start'] <= d.isoformat() <= bank['window_end'] or r.get('production') is not False or
            r.get('precision')!='date' or 'kickoff' in r or 'tarih' in r or
            provenance.get(r['source_path']) != (r['league'],r['source_blob_sha']) or
            any(type(x) is not int or not 0<=x<=30 for x in ft) or
            (ht is not None and (len(ht)!=2 or any(type(x) is not int or not 0<=x<=y for x,y in zip(ht,ft)))) or
            r['second_half'] != (None if ht is None else [x-y for x,y in zip(ft,ht)])):
            raise ValueError('invalid research match')
        seen.add(key)
    return bank

def history_before(bank, league, prediction_day, days):
    """Historical research only. Two calendar days of margin, never a fabricated timestamp."""
    if type(prediction_day) is not date or type(days) is not int or days<2 or days>1095:
        raise ValueError('invalid research window')
    if bank.get('production') is not False:
        raise ValueError('not a research bank')
    start = prediction_day-timedelta(days=days)
    end = prediction_day-timedelta(days=2)
    return [dict(lig=r['league'],ev=r['home'],dep=r['away'],match_date=r['match_date'],ev_gol=r['home_goals'],dep_gol=r['away_goals'],half_time=r['half_time'],second_half=r['second_half'],production=False) for r in bank['records'] if r['league']==league and r['research_eligible'] is True and start.isoformat()<=r['match_date']<=end.isoformat()]

def research_pusula(bank, league, prediction_day, days):
    from mersin_lab.motorlar import pusula
    rows=history_before(bank,league,prediction_day,days)
    return {'league':league,'sample':len(rows),'probabilities':pusula(rows),'production':False,'locked':False}
