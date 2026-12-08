"""Produce a diagnostic C# Batch copy with one extra counter; original unmodified.
A one-line patch counts every quartet giving a 9-point remainder just before
it is tested as Sidon. Confirm counts vs the C++ edge-first implementation.
"""
import argparse
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
s=a.source.read_text(encoding='utf-8-sig')
for old,new in [('class Batch {','class Batch { static long crossTails;'),('if(depth+1==depthMax){if(!tail','if(depth+1==depthMax){crossTails++;if(!tail'),('status="exhausted";nodes=queries=comparisons=0;', 'status="exhausted";crossTails=nodes=queries=comparisons=0;'),('index_tests\\twall_s','index_tests\\ttails\\twall_s'),('nodes,comparisons,queries,((sw.Elapsed','nodes,comparisons,queries,crossTails,((sw.Elapsed')]:
    if s.count(old)!=1:raise ValueError(f'unexpected Batch source at {old}')
    s=s.replace(old,new)
with a.out.open('x',encoding='utf-8') as f:f.write(s)
