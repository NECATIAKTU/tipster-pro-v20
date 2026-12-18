"""Stage only the read-only mobile site, never the durable state or raw proof."""
import argparse, json, shutil, tempfile
from datetime import datetime, timezone
from pathlib import Path
from v20_current_panel193 import build_panel
from v20_durable_state import load_state
from v20_kabul import utc
from v20_receipt_recompute import verify_calculation
from v20_security import ROOT, guard

# Explicit browser-facing files only. No engine sources, logs, review, state, ZIPs or credentials.
FILES = tuple("""
V20_27_KABUL.md
index.html
mersin_lab/mersin_panel.json
mersin_lab/mersin_performans.json
mersin_lab/mersin_tahmin_arsivi.json
motor_ulke_dagilimi.json
olympus_lab/reports/performance.json
olympus_lab/reports/top_lists.json
v20.html
v20_archive182.css
v20_archive182.html
v20_archive182.js
v20_archive182_ui.js
v20_audit193.html
v20_banko171.html
v20_banko171.js
v20_coupon_source183.js
v20_current_panel193.js
v20_daily_source188.html
v20_daily_source188_ui.js
v20_data/audit.json
v20_data/banko171.json
v20_data/daily_coupons183.json
v20_data/daily_source188_report.json
v20_data/e2e186_report.json
v20_data/fixture_binding185_report.json
v20_data/foryou173.json
v20_data/live180.json
v20_data/locks.json
v20_data/offline_motor_outputs_180.json
v20_data/olympus_panel_archive179.json
v20_data/owner_review187_report.json
v20_data/owner_review187_source_probe.json
v20_data/package_panel.json
v20_data/power172.json
v20_data/power_panel.json
v20_data/replay.json
v20_data/result_fixture_bindings184.json
v20_data/top_panel.json
v20_data/verified_results170.json
v20_e2e186.html
v20_e2e186_ui.js
v20_fixture185.html
v20_fixture185_ui.js
v20_foryou173.html
v20_foryou173.js
v20_home193.js
v20_lab177.html
v20_lab177.js
v20_live180.html
v20_live180.js
v20_match181.css
v20_match181.html
v20_match181.js
v20_match181_ui.js
v20_merkez205.html
v20_mobile168.css
v20_mobile168.html
v20_motor_mobile169.html
v20_motor_mobile169.js
v20_motor_panel.js
v20_owner_review187.html
v20_owner_review187_ui.js
v20_package_panel.js
v20_panel.js
v20_percent176.html
v20_percent176.js
v20_performance170.js
v20_power172.html
v20_power172.js
v20_power_panel.js
v20_prematch193.js
v20_research174.html
v20_research174.js
v20_result184.js
v20_top_panel.js
""".split())
FEED = 'v20_data/current_panel193.json'

def safe_file(path, root=None):
    path = Path(path)
    if not path.is_file() or path.is_symlink():
        raise ValueError('Missing or unsafe file: '+str(path))
    if root is not None:
        if not path.resolve().is_relative_to(root.resolve()) or any(p.is_symlink() for p in path.parents if p != root and p.is_relative_to(root)):
            raise ValueError('Unsafe static path: '+str(path))
    return path

def stage(state_path, feed_path, destination, now=None, root=ROOT, *, daily_research=False):
    guard(root)
    root = Path(root)
    destination = Path(destination)

    if destination.exists() or destination.is_symlink():
        raise ValueError('Publication staging destination must not exist')

    now = now or datetime.now(timezone.utc)

    if now.tzinfo is None:
        raise ValueError('Timezone required')

    state = load_state(safe_file(state_path))
    feed_file = safe_file(feed_path)
    feed = json.loads(feed_file.read_text(encoding='utf-8'))

    expected = build_panel(state['receipt'], verify_calculation(state['receipt']))

    if feed != expected:
        raise ValueError('Panel differs from independently recalculated durable state')

    if not utc(feed['as_of']) <= now < utc(feed['valid_until']):
        raise ValueError('Read-only panel data is stale or future dated')

    files = {rel: safe_file(root/rel, root) for rel in FILES}
    files[FEED] = feed_file

    live = json.loads(files['v20_data/live180.json'].read_text(encoding='utf-8'))

    if live.get('connected') is not False or live.get('predictions') != []:
        raise ValueError('Unexpected live data; read-only publication refused')

    destination.parent.mkdir(parents=True,exist_ok=True)

    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        site = Path(tmp)/'site'
        site.mkdir()

        for rel, path in files.items():
            target = site/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(path,target)

        if daily_research:
            from v20_daily_research203 import build_daily
            report = json.loads(files['v20_data/fixture_binding185_report.json'].read_text(encoding='utf-8'))
            daily = build_daily(state['receipt'], report, now)
            (site/'v20_data/daily_research203.json').write_text(json.dumps(daily, ensure_ascii=False), encoding='utf-8')

        (site/'.nojekyll').touch()

        if destination.exists() or destination.is_symlink():
            raise ValueError('Publication staging destination changed')

        site.rename(destination)

    return {
        'files':len(files)+1+int(daily_research),
        'fixture_count':feed['fixture_count'],
        'as_of':feed['as_of'],
        'receipt_sha256':feed['receipt_sha256'],
        'production':False,
        'publication_blocked':True
    }

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--state',required=True)
    p.add_argument('--feed',required=True)
    p.add_argument('--output',required=True)
    args=p.parse_args()
    print(json.dumps(stage(args.state,args.feed,args.output,daily_research=True),indent=2))
