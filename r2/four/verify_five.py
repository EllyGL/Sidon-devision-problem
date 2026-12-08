"""Independent five-/six-ruler audit using the compact quadruple and ruler archives."""
from pathlib import Path
from itertools import combinations
from collections import defaultdict
import gzip,struct,json
HERE=Path(__file__).resolve().parent

def extend(tuples,rulers):
    by_prefix=defaultdict(list)
    for t in tuples:by_prefix[t[:-1]].append(t[-1])
    return {prefix+(min(a,b),max(a,b)) for prefix,last in by_prefix.items() for a,b in combinations(last,2) if not (rulers[a]&rulers[b])}

def classes(pool):
    nine=[];ten=0
    def generate(i,marks,sums,depth):
        nonlocal ten
        if depth==9:nine.append(marks)
        if depth==10:ten+=1;return
        for j in range(i,len(pool)-max(0,8-depth)):
            p=pool[j];bit=1<<p;new=(marks|bit)<<p
            if new&sums==0:generate(j+1,marks|bit,sums|new,depth+1)
    generate(0,0,0,0);return nine,ten

def main():
    read=lambda path:gzip.decompress((HERE/path).read_bytes())
    rulers=[a+(b<<64) for a,b in struct.iter_unpack('<QI',read('rulers82.gz'))];idx={m:i for i,m in enumerate(rulers)}
    ref=[idx[int(f'{m:082b}'[::-1],2)] for m in rulers];q=set(struct.iter_unpack('<4i',read('quads82.gz')));q|={tuple(sorted(ref[i] for i in t)) for t in q}
    assert len(q)==516227; five=extend(q,rulers);assert len(five)==10 and not extend(five,rulers)
    for ids in sorted(five):
        mask=(1<<82)-1
        for j in ids:mask^=rulers[j]
        pts=[j for j in range(82) if mask>>j&1];assert len(pts)==27
        nine,ten=classes(pts);rows=set(nine);assert len(rows)==len(nine) and ten==0
        covers=sum((mask^a^b) in rows for a,b in combinations(nine,2) if not(a&b));assert covers==0
        print(f'{ids} n9={len(nine)} n10={ten} n9x3={covers}')
    print('10 five-ruler choices; zero six-ruler choices, compatible tens, or three-nine completions')
if __name__=='__main__':main()
