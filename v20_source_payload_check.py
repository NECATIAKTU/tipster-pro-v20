import csv, io, json

def validate(source, body):
    try:
        if source == 'football_data':
            rows = csv.DictReader(io.StringIO(body.decode('utf-8-sig')))
            required = {'Date','HomeTeam','AwayTeam','FTHG','FTAG'}
            if not required.issubset(rows.fieldnames or []): return 'invalid_schema'
            return 'valid_payload' if any(r['HomeTeam'] and r['AwayTeam'] and r['FTHG'].isdigit() and r['FTAG'].isdigit() for r in rows) else 'no_results'
        if source == 'github_raw':
            return 'readme_only' if b'football' in body.lower() and not body.lstrip().startswith(b'<') else 'invalid_schema'
        data=json.loads(body)
        if not isinstance(data,dict): return 'invalid_schema'
        if source == 'github_api': return 'metadata_only' if data.get('full_name')=='openfootball/football.json' else 'invalid_schema'
        if source == 'espn':
            events=data.get('events')
            if not isinstance(events,list): return 'invalid_schema'
            return 'valid_payload' if any(isinstance(e,dict) and e.get('id') and e.get('competitions') for e in events) else 'no_events'
        return 'unknown_source'
    except (ValueError, UnicodeError, TypeError, KeyError, AttributeError): return 'invalid_payload'

if __name__ == '__main__':
    assert validate('espn', b'<html>error</html>') == 'invalid_payload'
    assert validate('espn', b'{"events":[]}') == 'no_events'
    assert validate('espn', b'{"events":[{"id":"1","competitions":[{}]}]}') == 'valid_payload'
    assert validate('football_data', b'Date,HomeTeam,AwayTeam,FTHG,FTAG\n1/1/26,A,B,2,1') == 'valid_payload'
    assert validate('football_data', b'error') == 'invalid_schema'
    assert validate('github_api', b'{"full_name":"openfootball/football.json"}') == 'metadata_only'
    assert validate('github_raw', b'# football') == 'readme_only'
    print('7/7 passed')
