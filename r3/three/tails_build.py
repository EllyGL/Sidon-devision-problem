"""Generate diagnostic (not production) C++ or C# copies with the same binary evidence format.
Record = uint32 three sorted eleven indexes followed by 5 * (<u64 low, u32 high>).
First four masks are the chosen ten-sets, last is the complement. 72 B exactly.
C++ input is the immutable audited original. Both writers fail closed on errors.
"""
import argparse
import hashlib
from pathlib import Path


def patch(s, old, new):
    if s.count(old)!=1: raise ValueError('upstream changed: '+old)
    return s.replace(old,new)

p=argparse.ArgumentParser(description=__doc__);p.add_argument('language',choices=['cpp','cs']);p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
raw=a.source.read_bytes();s=raw.decode('utf-8-sig')
if a.language=='cpp':
    if hashlib.sha256(raw).hexdigest()!='835eea18169fb501c4ee7abd25fa327478713458a9a9876778bfd3fc1fe947b8': raise ValueError('unexpected original solver hash')
    s=patch(s,'struct Group{',r'''static ofstream stream_tails; static array<u32,3> tid;
void writetail(B a,B b,B c,B d,B e){
 stream_tails.write((const char*)tid.data(),12);
 for(B v:array<B,5>{a,b,c,d,e}){stream_tails.write((const char*)&v.l,8);stream_tails.write((const char*)&v.h,4);}
 need(bool(stream_tails),"tail stream write failed");
}
struct Group{''')
    s=patch(s,'if(sidon(tail)){ans=', 'writetail(restore(A.edge,a),restore(B0.edge,b),restore(C.edge,c),restore(D.edge,d),tail);if(sidon(tail)){ans=')
    s=patch(s,'need(argc==8,','need(argc==9,')
    s=patch(s,'T::time_point t=T::now();Catalog c;', 'need(!ifstream(v[8]),"new tails.bin path required");stream_tails.open(v[8],ios::binary);need(bool(stream_tails),"tail open");T::time_point t=T::now();Catalog c;')
    s=patch(s,'auto ts=T::now();Case a;', 'tid={u32(i),u32(j),u32(k)};auto ts=T::now();Case a;')
    s=patch(s,'if(!stop){u64 expected=', 'stream_tails.close();need(bool(stream_tails),"tail flush failure");if(!stop){u64 expected=')
    # Standard solver --selftest uses the same leaf but no stream; skip inspection only there.
    s=patch(s,'stream_tails.write((const char*)tid.data(),12);','if(!stream_tails.is_open())return;stream_tails.write((const char*)tid.data(),12);')
else:
    s=patch(s,'class Batch {',r'''class Batch {
 static BinaryWriter emit; static int[] triple;
 static void WriteTail(PairBits rest){foreach(int i in triple)emit.Write((uint)i);for(int i=0;i<5;i++){PairBits b=i<4?chosen[i]:rest;emit.Write(b.low);emit.Write(b.high);}}
''')
    s=patch(s,'if(depth+1==depthMax){if(!tail', 'if(depth+1==depthMax){if(emit!=null)WriteTail(rest);if(!tail')
    s=patch(s,'if(a.Length!=7||', 'if(a.Length!=8||')
    s=patch(s,'Build(a[1]);','emit=new BinaryWriter(new BufferedStream(new FileStream(a[7],FileMode.CreateNew,FileAccess.Write)));Build(a[1]);')
    s=patch(s,'int[] p=fields[2]', 'triple=fields[0].Split(\'-\').Skip(1).Select(int.Parse).OrderBy(x=>x).ToArray();if(triple.Length!=3)throw new InvalidDataException();int[] p=fields[2]')
    s=patch(s,'var pr=Process.GetCurrentProcess();','emit.Close();var pr=Process.GetCurrentProcess();')
with a.out.open('x',encoding='utf-8') as f:f.write(s)
