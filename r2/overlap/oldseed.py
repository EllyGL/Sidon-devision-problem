"""Extend Xiu-Fan-Liang Table I [80] into [82] using per-original-class overlap and exact cover."""
import argparse,json,platform,sys,time
from pathlib import Path
from overlap import check,rows,peak_mib
from rare import solve

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--radius',type=int,default=4);p.add_argument('--seconds-per-type',type=int,default=30);p.add_argument('--cap-per-type',type=int,default=125000);p.add_argument('--out',type=Path,required=True);a=p.parse_args(); path=Path(__file__).with_name('xiu80.json');groups=json.loads(path.read_text());assert check(groups,80)['valid'];start=time.perf_counter();cpu=time.process_time();log={'input':'Xiu, Fan & Liang arXiv:1405.4535, Table I, I=8','python':sys.version,'command':[sys.executable]+sys.argv,'platform':platform.platform(),'radius':a.radius,'embeddings':[]};found=False
 for shift in (0,2,1):
    t=time.perf_counter();q=[rows(82,[x+shift for x in g],a.radius,9,11) for g in groups];u={'shift':shift,'rows':[len(v) for v in q],'generator_s':time.perf_counter()-t,'cases':[]};log['embeddings'].append(u)
    for large in (4,3,2):
        st=time.perf_counter();v=solve(q,large,[11]*large+[10]*(10-2*large)+[9]*(large-2),st+a.seconds_per_type,a.cap_per_type);v['wall_s']=time.perf_counter()-st;u['cases'].append(v);print(shift,large,v['status'],v['nodes'],v['wall_s'],flush=True)
        if v['solution']:
            assert check(v['solution'],82)['valid'];a.out.with_suffix('.witness.json').write_text(json.dumps(v['solution']));found=True;break
    if found:break
 log.update({'cpu_s':time.process_time()-cpu,'wall_s':time.perf_counter()-start,'peak_MiB':peak_mib()});a.out.write_text(json.dumps(log,indent=2))
