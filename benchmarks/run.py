"""Warm-cache command benchmark on macOS. Run from the bloc root."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics as st
import subprocess as sp
import sys
import time

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--repos', type=Path, default=Path('..'))
parser.add_argument('--output', type=Path, default=Path('benchmarks/results'))
parser.add_argument('--pairs', type=int, default=8)
parser.add_argument('--check-only', action='store_true')
args = parser.parse_args()
if sys.platform != 'darwin' or args.pairs < 2 or args.pairs % 2:
    parser.error('Use macOS and an even number of pairs >= 2')
out = args.output
out.mkdir(parents=True, exist_ok=True)
cache = Path('.toolchain/bench-inputs')
cloc = Path('.toolchain/cloc')
tools = {'bloc':'./bloc', 'cloc':str(cloc/'cloc')}
refs = {'flutter':'3b62efc2a3da49882f43c372e0bc53daef7295a6',
        'facefusion':'5b7d145aa7659a5997f304dc059bce5005270c1d',
        'cloc':'c06fce0ed268ec2a497e7997b5bd33422445cf62'}

def get(*cmd):
    return sp.check_output(cmd, text=True).strip()

def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def snapshot(repo, suffix):
    """Copy only ordinary Git blobs, ignoring local edits and build products."""
    dest = cache / refs[repo]
    git = ['git','-C',str(args.repos/repo)]
    tree = sp.check_output([*git,'ls-tree','-rz',refs[repo]])
    members = {}
    for item in tree.split(b'\0'):
        if not item or not item.startswith(b'100'):
            continue
        meta, name = item.split(b'\t',1)
        if name.endswith(suffix):
            members[dest / name.decode()] = meta.split()[2]
    if not members:
        raise RuntimeError(repo)
    with sp.Popen([*git,'cat-file','--batch'],stdin=sp.PIPE,stdout=sp.PIPE) as proc:
        for path, oid in members.items():
            proc.stdin.write(oid+b'\n')
            proc.stdin.flush()
            obj, typ, size = proc.stdout.readline().split()
            assert obj == oid and typ == b'blob'
            data = proc.stdout.read(int(size))
            assert proc.stdout.read(1) == b'\n'
            if path.exists():
                if path.is_symlink() or path.read_bytes() != data:
                    raise RuntimeError(f'Unexpected local file {path}')
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(data)
        proc.stdin.close()
        proc.wait()
        if proc.returncode:
            raise RuntimeError(repo)
    if set(p for p in dest.rglob('*') if p.is_file()) != members.keys():
        raise RuntimeError(f'Unexpected files in {dest}')
    return dest

def check(folder):
    reports = []
    for exe in tools.values():
        data = json.loads(sp.check_output([exe,'--json','--by-file',str(folder)]))
        data.pop('header')
        totals = data.pop('SUM')
        assert data and len(data) == totals['nFiles']
        reports.append((totals,data))
    (a, left), (b, right) = reports
    delta = {str(Path(p).relative_to(folder)):[left.get(p), right.get(p)]
             for p in sorted(left.keys() | right.keys()) if left.get(p) != right.get(p)}
    return dict(bloc=a, cloc=b, exact=len(left.keys() & right.keys())-
                sum(left[p]!=right[p] for p in left.keys() & right.keys()), differences=delta)

def measure(exe,folder):
    with open(os.devnull,'wb') as sink:
        start = time.perf_counter_ns()
        p = sp.Popen([exe,'--json',str(folder)], stdout=sink)
        _, status, usage = os.wait4(p.pid,0)
        elapsed = time.perf_counter_ns()-start
        p.returncode = os.waitstatus_to_exitcode(status)
        if p.returncode:
            raise RuntimeError((exe,p.returncode))
    return dict(wall_ms=elapsed/1e6, user_ms=usage.ru_utime*1000,
                system_ms=usage.ru_stime*1000, peak_rss_bytes=usage.ru_maxrss)

def main():
    if get('git','-C',cloc,'rev-parse','HEAD') != refs['cloc'] or get('git','-C',cloc,'status','--porcelain','--','tests/inputs','cloc'):
        raise RuntimeError('Expected clean pinned cloc checkout')
    flutter = snapshot('flutter',b'.dart')
    face = snapshot('facefusion',b'.py')
    folders = {'animation':flutter/'packages/flutter/lib/src/animation',
               'facefusion':face, 'cloc-tests':cloc/'tests/inputs',
               'framework':flutter/'packages/flutter/lib', 'flutter':flutter}
    meta = dict(refs=refs, machine=get('sysctl','-n','machdep.cpu.brand_string'),
        memory_bytes=int(get('sysctl','-n','hw.memsize')), cores=int(get('sysctl','-n','hw.ncpu')),
        os=platform.platform(), macOS=get('sw_vers','-productVersion'),
        python=platform.python_version(), perl=get('perl','-e','print "$^V"'),
        blood=get('.toolchain/blood','-V'), pairs=args.pairs,
        tools={k:dict(version=get(v,'--version'),sha256=digest(v)) for k,v in tools.items()},
        source={str(p):digest(p) for p in sorted(Path('.').glob('*.blood'))},
        folders={k:str(v) for k,v in folders.items()})
    (out/'environment.json').write_text(json.dumps(meta,indent=2)+'\n')
    checks = {}
    for name,folder in folders.items():
        checks[name]=c=check(folder)
        print(name,c['bloc'],c['cloc'],'mismatches',len(c['differences']),flush=True)
        (out/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
    if args.check_only:
        return
    with (out/'runs.csv').open('w',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=['case','pair','position','tool','wall_ms','user_ms','system_ms','peak_rss_bytes'])
        writer.writeheader()
        for name,folder in folders.items():
            for k,exe in tools.items():
                data=json.loads(sp.check_output([exe,'--json',str(folder)]))
                assert data['SUM']==checks[name][k]
            for i in range(args.pairs):
                order=list(tools) if i%2==0 else list(reversed(tools))
                results={}
                for pos,k in enumerate(order,1):
                    row=measure(tools[k],folder)
                    results[k]=round(row['wall_ms'],2)
                    writer.writerow(dict(case=name,pair=i+1,position=pos,tool=k,**row))
                    stream.flush()
                print(name,i+1,results,flush=True)

if __name__ == '__main__':
    main()
