"""Make a separate cut-checker variant that exports complete 40-point leaves.
Original checker and running CPU solver are never edited. Host compiles generated C++.
Input certificates must have split depth 2 and validate exactly as in the checker.
"""
import argparse,hashlib
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();raw=a.source.read_bytes();s=raw.decode('utf-8-sig')

def patch(x,y):
 global s
 if s.count(x)!=1:raise ValueError('unexpected upstream text '+x)
 s=s.replace(x,y)
patch('struct Checker{','''static ofstream frontier; static uint64_t nfr=0,nr=0;
static void emit(uint64_t free,const vector<Word>& rows){uint32_t n=rows.size();frontier.write((const char*)&free,8);frontier.write((const char*)&n,4);frontier.write((const char*)rows.data(),n*8);check(bool(frontier),"frontier write");++nfr;nr+=n;}
struct Checker{''')
patch('auto order=rows;sort(order.begin(),order.end());check(!direct(free,k,order),"counterexample in independently explored leaf");return;', 'check(k==4 && bits(free)==40,"only depth-2 frontiers supported");emit(free,rows);return;')
patch('Index ix(argv[1]);', 'check(argc==5&&!ifstream(argv[4]),"fresh frontier output required");frontier.open(argv[4],ios::binary);frontier.write("T2FRONT1",8);Index ix(argv[1]);')
patch('if(argc>4&&string(argv[4])=="--full-manifest")check(', 'frontier.close();check(bool(frontier),"frontier flush");cout<<"exported="<<nfr<<" masks="<<nr<<"\\n";check(')
patch('<<" verified "','<<" prefix-validated (not full) "')
with a.out.open('x',encoding='utf-8') as f:f.write(s)
print('input check.cpp SHA-256:', hashlib.sha256(raw).hexdigest())
