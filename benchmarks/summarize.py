"""Rebuild summary.csv from the original per-process measurements."""
import csv
import json
from pathlib import Path
from statistics import median
import sys

folder = Path(sys.argv[1] if len(sys.argv)>1 else 'benchmarks/results')
checks = json.loads((folder/'checks.json').read_text())
meta = json.loads((folder/'environment.json').read_text())
with (folder/'runs.csv').open() as stream:
    data = list(csv.DictReader(stream))
assert len(data) == len(checks)*meta['pairs']*2
summary = []
for case,check in checks.items():
    rows = [r for r in data if r['case']==case]
    entry = dict(case=case,files=check['bloc']['nFiles'],exact=check['exact'],
                 lines=sum(check['bloc'][k] for k in ('code','comment','blank')))
    for tool in ('bloc','cloc'):
        samples = [r for r in rows if r['tool']==tool]
        assert [int(r['pair']) for r in samples] == list(range(1,meta['pairs']+1))
        assert all(int(r['position']) == 1+(i+(tool=='cloc'))%2 for i,r in enumerate(samples))
        wall = [float(r['wall_ms']) for r in samples]
        rss = [int(r['peak_rss_bytes'])/2**20 for r in samples]
        assert min(wall)>0 and min(rss)>0
        for label,values in [('ms',wall), ('MiB',rss)]:
            for fun in (min,median,max):
                entry[f'{tool}_{fun.__name__}_{label}'] = fun(values)
    entry['speedup'] = entry['cloc_median_ms']/entry['bloc_median_ms']
    entry['peak_rss_reduction_pct'] = 100*(1-entry['bloc_median_MiB']/entry['cloc_median_MiB'])
    summary.append({k:round(v,4) if isinstance(v,float) else v for k,v in entry.items()})
with (folder/'summary.csv').open('w',newline='') as stream:
    writer=csv.DictWriter(stream,fieldnames=list(summary[0]))
    writer.writeheader()
    writer.writerows(summary)
