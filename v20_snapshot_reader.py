"""Verified offline snapshot consumer. Never enables publishing."""
import hashlib
import json
import math
import stat
import zipfile
from pathlib import Path
from v20_motor_inputs import MotorInputs


def _strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('Duplicate JSON key: '+key)
            result[key] = value
        return result
    def invalid(value):
        raise ValueError('Non-finite JSON constant: '+value)
    def finite_float(value):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("Non-finite JSON number: " + value)
        return number
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid,
                      parse_float=finite_float)


def _validate_flags(obj, name):
    pending = [obj]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            if any(k in item and item[k] is not False for k in ('production', 'production_eligible', 'live_verified')):
                raise ValueError('Unsafe output: '+name)
            if 'publication_blocked' in item and item['publication_blocked'] is not True:
                raise ValueError('Unsafe publication flag: '+name)
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)


def load_snapshot(path, contracts):
    if not isinstance(contracts, dict) or not contracts:
        raise ValueError('Invalid snapshot contracts')
    expected = {}
    for outputs in contracts.values():
        if not isinstance(outputs, dict) or not outputs:
            raise ValueError('Invalid snapshot contract group')
        for name, kind in outputs.items():
            if (not isinstance(name, str) or not name or name in ('.', '..')
                    or '\\' in name or '\x00' in name or ':' in name
                    or kind not in (dict, list)
                    or name in expected or name == 'snapshot_manifest.json' or Path(name).name != name):
                raise ValueError('Invalid or duplicate snapshot contract entry')
            expected[name] = kind
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        for info in infos:
            mode = stat.S_IFMT(info.external_attr >> 16)
            if (info.is_dir() or mode not in (0, stat.S_IFREG)
                    or info.flag_bits & 1 or info.orig_filename != info.filename):
                raise ValueError('Unsafe snapshot entry: '+info.filename)
        names=z.namelist()
        if len(names)!=len(set(names)) or set(names)!=set(expected)|{'snapshot_manifest.json'}:
            raise ValueError('Unexpected snapshot entries')
        if sum(i.file_size for i in z.infolist())>128*1024*1024:
            raise ValueError('Snapshot exceeds size limit')
        manifest=_strict_json(z.read('snapshot_manifest.json'))
        if not isinstance(manifest,dict) or not isinstance(manifest.get('files'),dict):
            raise ValueError('Invalid snapshot manifest structure')
        if manifest.get('status')!='OFFLINE_ONLY' or manifest.get('production') is not False or manifest.get('live_verified') is not False or manifest.get('publication_blocked') is not True or not isinstance(manifest.get('run_id'), str) or not manifest['run_id'].strip():
            raise ValueError('Unsafe snapshot manifest')
        _validate_flags(manifest, 'snapshot_manifest.json')
        if set(manifest['files'])!=set(expected): raise ValueError('Incomplete snapshot manifest')
        data={}
        for name,kind in expected.items():
            raw=z.read(name)
            if hashlib.sha256(raw).hexdigest()!=manifest['files'][name]: raise ValueError('Snapshot digest mismatch: '+name)
            obj=_strict_json(raw)
            if not isinstance(obj,kind): raise ValueError('Invalid snapshot output: '+name)
            _validate_flags(obj, name)
            data[name]=obj
    return manifest,data


def motor_inputs_from_snapshot(path, contracts):
    manifest,data=load_snapshot(path,contracts)
    gate=MotorInputs(*(data[n] for n in ('history.json','team_stage5.json','dvm_stage3.json','league_stage4.json')))
    return manifest,gate

if __name__=='__main__':
    from v20_acceptance_runner import ROOT, CONTRACTS
    from v20_security import guard
    guard()
    manifest,gate=motor_inputs_from_snapshot(ROOT/'v20_data/offline_snapshot.zip',CONTRACTS)
    print(json.dumps({'run_id':manifest['run_id'],'fixtures':len(gate.fixtures),'production':False,'publication_blocked':True}))
