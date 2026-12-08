using System;
using System.IO;
using System.Collections.Generic;
using System.Diagnostics;
class Search
{
    struct Mask
    {
        public ulong l;
        public uint h;
        public Mask(ulong a,uint b)
        {
            l=a;
            h=b;
        }
        public static Mask operator |(Mask a,Mask b)
        {
            return new Mask(a.l|b.l,a.h|b.h);
        }
        public bool dis(Mask b)
        {
            return ((l&b.l)|(h&b.h))==0;
        }
        public int edge()
        {
            return (int)(l&16383)|((int)(h>>4)<<14);
        }
        public bool on(int i)
        {
            return i<64?((l>>i)&1)!=0:((h>>(i-64))&1)!=0;
        }
    }
    static Mask[] rulers,ten;
    static Dictionary<int,int> starts=new Dictionary<int,int>();
    static int[] order,ends;
    static List<Mask> sets=new List<Mask>();
    static int[] pts=new int[18];
    static System.IO.BinaryWriter ledger,resid;
    static long pairs,tests,choices,inspected;
    static int hits;
    static int[] side=new int[18];
    static Mask[] large=new Mask[4];
    static Stopwatch timer=Stopwatch.StartNew();
    static Mask[] read(string path)
    {
        using(var b=new BinaryReader(new BufferedStream(File.OpenRead(path),1<<20)))
        {
            var a=new Mask[b.BaseStream.Length/12];
            for(int i=0;i<a.Length;i++)a[i]=new Mask(b.ReadUInt64(),b.ReadUInt32());
            return a;
        }
    }
    static void index()
    {
        ten=read("ten82.bin");
        int[] freq=new int[ten.Length+1];
        int bins=0;
        foreach(Mask m in ten)
        {
            int k=m.edge(),i;
            if(!starts.TryGetValue(k,out i))
            {
                i=bins++;
                starts.Add(k,i);
            }
            freq[i]++;
        }
        order=new int[ten.Length];
        ends=new int[bins+1];
        for(int i=0;i<bins;i++)
        {
            ends[i+1]=ends[i]+freq[i];
            freq[i]=ends[i];
        }
        for(int i=0;i<ten.Length;i++)order[freq[starts[ten[i].edge()]]++]=i;
        Console.WriteLine("indexed {0} bins in {1:f2}s",bins,timer.Elapsed.TotalSeconds);
    }
    static bool split(int i,int s,int t,ulong ra,uint ha,ulong rb,uint hb,ulong ua,uint va,ulong ub,uint vb)
    {
        if(i==18)return true;
        int d=i==0?1:pts[i]-pts[i-1];
        uint xa=d<64?(uint)((ha<<d)|(ra>>(64-d))):(uint)(ra<<(d-64));
        uint xb=d<64?(uint)((hb<<d)|(rb>>(64-d))):(uint)(rb<<(d-64));
        ulong ya=d<64?ra<<d:0,yb=d<64?rb<<d:0;
        side[i]=0;
        if(s<9&&((ya&ua)|(xa&va))==0&&split(i+1,s+1,t,ya|1,xa,yb,xb,ua|ya,va|xa,ub,vb))return true;
        side[i]=1;
        if(i!=0&&t<9&&((yb&ub)|(xb&vb))==0&&split(i+1,s,t+1,ya,xa,yb|1,xb,ua,va,ub|yb,vb|xb))return true;
        return false;
    }
    static string arr(Mask m)
    {
        var a=new List<int>();
        for(int i=0;i<82;i++)if(m.on(i))a.Add(i+1);
        return "["+string.Join(",",a)+"]";
    }
    static void report(Mask a,Mask b)
    {
        var parts=new List<string>();
        foreach(Mask m in large)parts.Add(arr(m));
        parts.Add(arr(a));
        parts.Add(arr(b));
        for(int j=0;j<=1;j++)
        {
            var t=new List<int>();
            for(int i=0;i<18;i++)if(side[i]==j)t.Add(pts[i]+1);
            parts.Add("["+string.Join(",",t)+"]");
        }
        Console.WriteLine("WITNESS ["+string.Join(",",parts)+"]");
        hits++;
    }
    static void solve(int q)
    {
        long pp=pairs,ss=tests;
        Mask occ=new Mask();
        foreach(Mask m in large)occ=occ|m;
        int e=(~occ.edge())&0xfffffff;
        sets.Clear();
        for(int z=e;;z=(z-1)&e)
        {
            int idx;
            if(starts.TryGetValue(z,out idx))
            {
                for(int k=ends[idx];k<ends[idx+1];k++)
                {
                    Mask m=ten[order[k]];
                    if(m.dis(occ))sets.Add(m);
                }
                inspected+=ends[idx+1]-ends[idx];
            }
            if(z==0)break;
        }
        choices+=sets.Count;
        for(int i=0;i<sets.Count;i++)
        {
            Mask a=sets[i];
            for(int j=0;j<i;j++)
            {
                Mask b=sets[j];
                if(!a.dis(b))continue;
                pairs++;
                Mask o=occ|a|b;
                if(resid!=null)
                {
                    resid.Write(~o.l);
                    resid.Write((~o.h)&262143);
                }
                int t=0;
                for(int k=0;k<82;k++)if(!o.on(k))pts[t++]=k;
                if(t!=18)throw new Exception();
                if(pts[17]-pts[1]<44||pts[16]-pts[0]<44)continue;
                tests++;
                if(split(0,0,0,0,0,0,0,0,0,0,0))report(a,b);
            }
        }
        if(ledger!=null)
        {
            ledger.Write(sets.Count);
            ledger.Write((int)(pairs-pp));
            ledger.Write((int)(tests-ss));
        }
    }
    static void Main(string[] args)
    {
        if(args[0]=="test")
        {
            var rnd=new Random(1);
            for(int k=0;k<100;k++)
            {
                var s=new SortedSet<int>();
                while(s.Count<18)s.Add(rnd.Next(82));
                s.CopyTo(pts);
                bool val=split(0,0,0,0,0,0,0,0,0,0,0);
                Console.WriteLine(string.Join(",",pts)+":"+(val?1:0));
            }
            return;
        }
        int start=int.Parse(args[0]),stop=int.Parse(args[1]);
        int seconds=args.Length>2?int.Parse(args[2]):1740;
        if(args.Length>4)
        {
            ledger=new BinaryWriter(new BufferedStream(File.Create(args[4]+".ledger")));
            resid=new BinaryWriter(new BufferedStream(File.Create(args[4]+".resid")));
        }
        index();
        rulers=read("r82.bin");
        using(var q=new BinaryReader(File.OpenRead(args.Length>3?args[3]:"q82.bin")))
        {
            q.BaseStream.Position=16L*start;
            if(stop>q.BaseStream.Length/16)throw new Exception();
            for(int i=start;i<stop;i++)
            {
                if(timer.Elapsed.TotalSeconds>seconds)
                {
                    Console.WriteLine("TIMEOUT first-unprocessed="+i);
                    return;
                }
                for(int k=0;k<4;k++)large[k]=rulers[q.ReadInt32()];
                solve(i);
                if((i+1)%5000==0) Console.WriteLine("at={0} seconds={1:f2} pairs={2}",i+1,timer.Elapsed.TotalSeconds,pairs);
            }
            if(ledger!=null)
            {
                ledger.Close();
                resid.Close();
            }
            Console.WriteLine("COMPLETE [{0},{1}) inspected={2} ten={3} pairs={4} split={5} hits={6} seconds={7:f3}",start,stop,inspected,choices,pairs,tests,hits,timer.Elapsed.TotalSeconds);
        }
    }
}
