"""Conditional endpoint filters from published [81] classification; check supplied seeds both ways."""
import argparse, json
from itertools import combinations_with_replacement
from pathlib import Path
from verify import check


def restricted(shape):
    """Possible colors to delete at the right endpoint, conditional on the published classification."""
    keep=set()
    for j,size in enumerate(shape):
        rem=list(shape); rem[j]-=1; rem.sort(reverse=True)
        if rem.count(11)>=4: continue
        if rem.count(11)==3 and tuple(rem)!=(11,11,11,10,10,10,9,9): continue
        keep.add(size)
    return sorted(keep)


def arithmetic_profiles():
    # 8*11 - 82 = 6: enumerate gaps in nondecreasing order.
    for d in combinations_with_replacement(range(7),8):
        if sum(d)==6: yield tuple(11-x for x in d)


def probe(groups):
    if not check(groups,81)['valid']: raise ValueError('not a valid [81] seed')
    for reflected in (False,True):
        template=[[82-x if reflected else x for x in g] for g in groups]
        for j in range(8):
            candidate=[sorted(g + ([82] if c==j else [])) for c,g in enumerate(template)]
            report=check(candidate,82)
            yield {'reflected':reflected,'append_to_group':j+1,'point_count':82,'collision_count':report['collision_count'],'valid':report['valid'], **({'candidate':candidate} if report['valid'] else {})}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('seeds',type=Path,nargs='*'); a=p.parse_args()
    profiles=list(arithmetic_profiles()); good=[(s,restricted(s)) for s in profiles if restricted(s)]
    print(json.dumps({'arithmetic_profiles':len(profiles),'survivors_conditional_on_paper':good,'second_column':'possible size of the class of either endpoint'}))
    for path in a.seeds:
        print(json.dumps({'file':str(path),'checks': list(probe(json.loads(path.read_text(encoding='utf-8-sig'))))}))
