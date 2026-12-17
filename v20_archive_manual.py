"""Manual research-only intake from a single downloaded archive."""
import argparse, json, urllib.request, urllib.error
from datetime import date
from pathlib import Path
from v20_open_archive import URL, LIMIT, inspect
from v20_archive_mixed import intake_mixed

def run(data, mapping, start, end):
    # Mapping uses paths relative to the changing GitHub archive root.
    if not isinstance(mapping, dict): raise ValueError('mapping must be an object')
    found = inspect(data)
    if not found: raise ValueError('no target files')
    mapped = {f['path']: mapping[f['path'].split('/',1)[1]] for f in found if f['path'].split('/',1)[1] in mapping}
    result = intake_mixed(data, mapped, start, end)
    result['discovery'] = found
    result['mapped_files'] = len(mapped)
    result['unmatched_mapping'] = sorted(set(mapping)-{p.split('/',1)[1] for p in mapped})
    result['status'] = 'blocked' if result['blocked'] or result['cross_file_conflicts'] else 'research_ready' if result['records'] else 'no_records'
    if result['status']=='blocked': result['records']=[]
    return result

def load_mapping(value):
    if value == "verified":
        return json.loads((Path(__file__).resolve().parent / "v20_data/open_europe_verified_mapping.json").read_text(encoding="utf-8"))
    return json.loads(value)

def exit_code(result, mapping):
    if result["status"] == "blocked": return 2
    if mapping and result["status"] != "research_ready": return 3
    return 0

def download_archive(mode):
    if mode == "pinned":
        from v20_archive_pinned import pinned_archive
        return pinned_archive(load_mapping("verified")), "pinned_blobs"
    req=urllib.request.Request(URL,headers={"User-Agent":"V20-research","Accept":"application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req,timeout=60) as r: data=r.read(LIMIT+1)
    except (urllib.error.URLError, TimeoutError):
        if mode != "verified": raise
        from v20_archive_pinned import pinned_archive
        return pinned_archive(load_mapping("verified")), "pinned_blobs"
    if len(data)>LIMIT: raise ValueError("download too large")
    return data, "full_archive"

def main():
    p=argparse.ArgumentParser(); p.add_argument('--mapping',default='verified'); p.add_argument('--start',required=True); p.add_argument('--end',required=True); a=p.parse_args()
    start,end=date.fromisoformat(a.start),date.fromisoformat(a.end)
    if start>end: raise ValueError('invalid date range')
    mapping=load_mapping("verified" if a.mapping=="pinned" else a.mapping)
    data, transport=download_archive(a.mapping)
    from v20_archive_mapping_guard import guarded_run
    result=guarded_run(data,mapping,start,end)
    result["source_transport"]=transport
    out=Path('v20_archive_research');out.mkdir(exist_ok=True)
    (out/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(result['status'],len(result['records']))
    raise SystemExit(exit_code(result, mapping))
if __name__=='__main__': main()
