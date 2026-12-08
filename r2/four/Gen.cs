using System;
using System.IO;
using System.Diagnostics;
// Increasing marks with leftmost mark 0; reversed mark mask gives new differences via one shift.
class Gen
{
    static int n,k;
    static int[] lb=
    {
        0,0,1,3,6,11,17,25,34,44,55,72,85
    };
    static int[] x=new int[16];
    static BinaryWriter w;
    static long ct;
    static long nodes;
    static Stopwatch sw=Stopwatch.StartNew();
    static void D(int s,ulong rev,ulong rh,ulong used,ulong uh,ulong p,ulong ph)
    {
        nodes++;
        if(s==k)
        {
            for(int t=0;t<n-x[s-1];t++)
            {
                ulong a=p<<t,b=ph<<t;
                if(t>=64)
                {
                    a=0;
                    b=p<<(t-64);
                }
                else if(t>0)b|=p>>(64-t);
                w.Write(a);
                w.Write((uint)b);
                ct++;
            }
            return;
        }
        int max=n-1-lb[k-s];
        for(int i=0;i<s;i++)if(x[i]+lb[k-i]>n-1)return;
        for(int y=x[s-1]+1;y<=max;y++)
        {
            int d=y-x[s-1];
            ulong l,h;
            if(d<64)
            {
                l=rev<<d;
                h=(rh<<d)|(rev>>(64-d));
            }
            else
            {
                l=0;
                h=rev<<(d-64);
            }
            if(((l&used)|(h&uh))!=0)continue;
            x[s]=y;
            D(s+1,l|1,h,used|l,uh|h,p|(y<64?1UL<<y:0),ph|(y>=64?1UL<<(y-64):0));
        }
    }
    static void Main(string[] a)
    {
        n=int.Parse(a[0]);
        k=int.Parse(a[1]);
        if(n<1||n>96||k<1||k>12)throw new Exception();
        using(w=new BinaryWriter(new BufferedStream(File.Create(a[2]),1<<20)))
        {
            D(1,1,0,0,0,1,0);
        }
        Console.WriteLine("n={0} k={1} rulers={2} nodes={3} seconds={4:f3}",n,k,ct,nodes,sw.Elapsed.TotalSeconds);
    }
}
