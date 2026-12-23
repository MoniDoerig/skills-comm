"""Score a bilateral cortical table. Report handling belongs to grade_wrapper."""
import argparse
import csv
import json
from pathlib import Path
import numpy as np

KEYS = ['hemisphere','region']
VALUES = ['thickness_mm','area_mm2','volume_mm3']


def parse(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError('missing_output')
    rows = {}
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader = csv.reader(f,delimiter='\t',strict=True)
        header = [x.strip() for x in next(reader,[])]
        if sorted(header)!=sorted(KEYS+VALUES):
            raise ValueError('columns')
        for fields in reader:
            if not fields:
                continue
            if len(fields)!=len(header):
                raise ValueError('row_length')
            row = dict(zip(header,(x.strip() for x in fields)))
            key = (row['hemisphere'].lower(),row['region'].lower())
            if key in rows:
                raise ValueError('duplicate_region')
            try:
                vals = [float(row[c]) for c in VALUES]
            except ValueError:
                raise ValueError('numeric') from None
            if not np.isfinite(vals).all() or min(vals)<=0:
                raise ValueError('finite_positive')
            rows[key]=vals
    return rows


def score(path,pack):
    ref=json.loads((pack/'reference/regions.json').read_text())
    policy=json.loads((pack/'rubrics/policy.json').read_text())
    expected={(h,k.lower()):v for h in ('lh','rh') for k,v in ref[h].items()}
    if len(expected)!=68 or set(ref['lh'])!=set(ref['rh']):
        raise RuntimeError('Invalid bilateral reference')
    values=np.array(list(expected.values()),float)
    if values.shape!=(68,3) or not np.isfinite(values).all() or values.min()<=0:
        raise RuntimeError('Invalid reference values')
    failed=[]
    metrics={}
    try:
        rows=parse(path)
        if rows.keys()!=expected.keys():
            raise ValueError('region_coverage')
    except (UnicodeError,csv.Error,OSError):
        failed.append('unreadable_table')
    except ValueError as e:
        failed.append(str(e))
    else:
        pred=np.array([rows[k] for k in expected])
        # Reject implausibly large errors before computing percentiles.
        with np.errstate(over='ignore'):
            errors=100*np.abs(pred/values-1)
        for j,name in enumerate(VALUES):
            if not np.isfinite(errors[:,j]).all():
                failed.append(name)
                continue
            stats=np.percentile(errors[:,j],[50,90,100])
            metrics[name]=dict(zip(policy['statistics'],stats.tolist()))
            if np.any(stats>policy['relative_error_percent'][name]):
                failed.append(name)
    return dict(verdict='invalid' if failed else 'acceptable',
                quality=0 if failed else 100,gate_failures=failed,metrics=metrics)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for flag in ('table','pack','json'):
        ap.add_argument('--'+flag,type=Path,required=True)
    args=ap.parse_args()
    result=score(args.table,args.pack)
    args.json.write_text(json.dumps(result,allow_nan=False,indent=2))
    raise SystemExit(int(bool(result['gate_failures'])))
