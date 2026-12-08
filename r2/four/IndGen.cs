using System;
using System.IO;
using System.Diagnostics;
// Independent list generator. Fix BOTH endpoints, and encode every marked difference in a Boolean table.
class IndGen
{
    static int size,n,end;
    static int[] pts=new int[16],lb=
    {
        0,0,1,3,6,11,17,25,34,44,55,72,85
    };
    static bool[] seen=new bool[100];
    static BinaryWriter w;
    static long count;
    static void visit(int depth)
    {
        if(depth==size-1)
        {
            ulong a=0;
            uint b=0;
            for(int j=0;j<size;j++)if(pts[j]<64)a|=1UL<<pts[j];
            else b|=1U<<(pts[j]-64);
            for(int j=0;j<n-end;j++)
            {
                w.Write(a);
                w.Write(b);
                b=(b<<1)|(uint)(a>>63);
                a<<=1;
                count++;
            }
            return;
        }
        int lower=pts[depth-1]+1;
        for(int j=0;j<depth;j++)lower=Math.Max(lower,pts[j]+lb[depth-j+1]);
        for(int v=lower;v<=end-lb[size-depth];v++)
        {
            int f=end-v;
            if(seen[f])continue;
            seen[f]=true;
            int i=0;
            for(;i<depth;i++)
            {
                int d=v-pts[i];
                if(seen[d])break;
                seen[d]=true;
            }
            if(i==depth)
            {
                pts[depth]=v;
                visit(depth+1);
            }
            while(i>0)seen[v-pts[--i]]=false;
            seen[f]=false;
        }
    }
    static void Main(string[] a)
    {
        n=int.Parse(a[0]);
        size=int.Parse(a[1]);
        if(size<2||size>12||n<2||n>96)throw new Exception();
        var sw=Stopwatch.StartNew();
        using(w=new BinaryWriter(new BufferedStream(File.Create(a[2]),1<<20)))
        {
            for(end=lb[size];end<n;end++)
            {
                pts[size-1]=end;
                seen[end]=true;
                visit(1);
                seen[end]=false;
            }
        }
        Console.WriteLine("independent fixed endpoints n={0} k={1} count={2} seconds={3:f3}",n,size,count,sw.Elapsed.TotalSeconds);
    }
}
