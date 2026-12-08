using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
class Quad
{
    static ulong[] lo;
    static uint[] hi;
    static int n,ct;
    static int[] mirrors;
    static int[][] adj;
    static Dictionary<string,int> dict=new Dictionary<string,int>();
    static string key(ulong l,uint h)
    {
        return l+","+h;
    }
    static void Main(string[] a)
    {
        n=int.Parse(a[0]);
        bool endpoints=int.Parse(a[1])!=0;
        using(var b=new BinaryReader(File.OpenRead(a[2])))
        {
            ct=(int)(b.BaseStream.Length/12);
            lo=new ulong[ct];
            hi=new uint[ct];
            for(int i=0;i<ct;i++)
            {
                lo[i]=b.ReadUInt64();
                hi[i]=b.ReadUInt32();
                dict.Add(key(lo[i],hi[i]),i);
            }
        }
        mirrors=new int[ct];
        adj=new int[ct][];
        for(int i=0;i<ct;i++)
        {
            ulong l=0;
            uint h=0;
            for(int j=0;j<n;j++)
            {
                bool on=j<64?((lo[i]>>j)&1)!=0:((hi[i]>>(j-64))&1)!=0;
                if(on)
                {
                    int k=n-1-j;
                    if(k<64)l|=1UL<<k;
                    else h|=1U<<(k-64);
                }
            }
            mirrors[i]=dict[key(l,h)];
            var ns=new List<int>();
            for(int j=i+1;j<ct;j++)if(((lo[i]&lo[j])|(hi[i]&hi[j]))==0)ns.Add(j);
            adj[i]=ns.ToArray();
        }
        long all=0,ends=0,canonical=0;
        int[] r=new int[4];
        using(var w=new BinaryWriter(File.Create(a[3])))
        {
            for(int i=0;i<ct;i++)foreach(int j in adj[i])foreach(int k in adj[j])
            {
                ulong l=lo[i]|lo[j]|lo[k];
                uint h=hi[i]|hi[j]|hi[k];
                if(((lo[i]&lo[k])|(hi[i]&hi[k]))!=0)continue;
                foreach(int m in adj[k])
                {
                    if(((l&lo[m])|(h&hi[m]))!=0)continue;
                    all++;
                    ulong v=l|lo[m];
                    uint z=h|hi[m];
                    if(endpoints&&((v&1)==0||(n>64?((z>>(n-65))&1)==0:((v>>(n-1))&1)==0)))continue;
                    ends++;
                    r[0]=mirrors[i];
                    r[1]=mirrors[j];
                    r[2]=mirrors[k];
                    r[3]=mirrors[m];
                    Array.Sort(r);
                    if(r[0]<i||(r[0]==i&&(r[1]<j||(r[1]==j&&(r[2]<k||(r[2]==k&&r[3]<m))))))continue;
                    canonical++;
                    w.Write(i);
                    w.Write(j);
                    w.Write(k);
                    w.Write(m);
                }
            }
        }
        Console.WriteLine("n={0} all={1} qualifying={2} canonical={3}",n,all,ends,canonical);
    }
}
