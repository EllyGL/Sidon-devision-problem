using System;
using System.Collections.Generic;
using System.IO;
using System.Diagnostics;
// Second exhaustive solver: no reflection, no endpoint assumption, no Golomb span filter in completion.
class IndCheck
{
    struct M:IComparable<M>
    {
        public ulong a;
        public uint b;
        public M(ulong x,uint y)
        {
            a=x;
            b=y;
        }
        public int CompareTo(M o)
        {
            int c=b.CompareTo(o.b);
            return c==0?a.CompareTo(o.a):c;
        }
        public static M operator|(M x,M y)
        {
            return new M(x.a|y.a,x.b|y.b);
        }
        public bool ok(M y)
        {
            return (a&y.a)==0&&(b&y.b)==0;
        }
        public int key()
        {
            return (int)(a&4095)|((int)(b>>6)<<12);
        }
        public bool on(int i)
        {
            return i<64?((a>>i)&1)!=0:((b>>(i-64))&1)!=0;
        }
    }
    static M[] read(string file)
    {
        using(var r=new BinaryReader(new BufferedStream(File.OpenRead(file),1<<20)))
        {
            var v=new M[r.BaseStream.Length/12];
            for(int i=0;i<v.Length;i++)v[i]=new M(r.ReadUInt64(),r.ReadUInt32());
            return v;
        }
    }
    static M[] big;
    static Dictionary<int,List<M>> bykey=new Dictionary<int,List<M>>();
    static int[][] neighbor;
    static int[] res=new int[38];
    static List<M> ten=new List<M>();
    static M[] chosen=new M[12];
    static int[] assignment=new int[40];
    static int[] quotas=new int[4],left=new int[4],color=new int[40];
    static bool[,] used=new bool[4,164];
    static int colors,total;
    static long[] unions=new long[9];
    static long[, ] counts=new long[9,6],hits=new long[9,6];
    static long compatible,pairs;
    static BinaryWriter residual;
    static int[] idx=new int[8];
    static bool assign(int i)
    {
        if(i==total)return true;
        for(int c=0;c<colors;c++)
        {
            if(left[c]==0)continue;
            bool eq=false;
            for(int d=0;d<c;d++)if(quotas[d]==quotas[c]&&left[d]==quotas[d]&&left[c]==quotas[c])eq=true;
            if(eq)continue;
            int p=res[i];
            if(used[c,2*p])continue;
            bool ok=true;
            for(int j=0;j<i;j++)if(color[j]==c&&used[c,p+res[j]])
            {
                ok=false;
                break;
            }
            if(!ok)continue;
            color[i]=c;
            used[c,2*p]=true;
            for(int j=0;j<i;j++)if(color[j]==c)used[c,p+res[j]]=true;
            left[c]--;
            if(assign(i+1))
            {
                assignment[i]=c;
                left[c]++;
                for(int j=0;j<i;j++)if(color[j]==c)used[c,p+res[j]]=false;
                used[c,2*p]=false;
                return true;
            }
            left[c]++;
            for(int j=0;j<i;j++)if(color[j]==c)used[c,p+res[j]]=false;
            used[c,2*p]=false;
        }
        return false;
    }
    static void witness(int t,int k)
    {
        Console.Write("WITNESS ");
        for(int j=0;j<t+k;j++)
        {
            var nums=new List<int>();
            for(int s=0;s<82;s++)if(chosen[j].on(s))nums.Add(s+1);
            Console.Write("["+string.Join(",",nums)+"] ");
        }
        for(int j=0;j<colors;j++)
        {
            var nums=new List<int>();
            for(int s=0;s<total;s++)if(assignment[s]==j)nums.Add(res[s]+1);
            Console.Write("["+string.Join(",",nums)+"] ");
        }
        Console.WriteLine();
    }
    static void endcase(int t,int k,M occ,int[] small)
    {
        counts[t,k]++;
        colors=small.Length;
        total=0;
        for(int p=0;p<82;p++)if(!occ.on(p))res[total++]=p;
        int sum=0;
        for(int c=0;c<colors;c++)
        {
            left[c]=quotas[c]=small[c];
            sum+=small[c];
        }
        if(sum!=total)throw new Exception();
        if(assign(0))
        {
            hits[t,k]++;
            witness(t,k);
        }
    }
    static readonly int[] n99=
    {
        9,9
    }
    ,n8=
    {
        8
    }
    ,n999=
    {
        9,9,9
    }
    ,n98=
    {
        9,8
    }
    ,n7=
    {
        7
    }
    ,n88=
    {
        8,8
    }
    ,n97=
    {
        9,7
    }
    ,n6=
    {
        6
    }
    ,n5=
    {
        5
    };
    static void doTen(int t,int k,int start,M occ)
    {
        if(t==4)
        {
            if(k==2)
            {
                pairs++;
                if(residual!=null)
                {
                    residual.Write(~occ.a);
                    residual.Write((~occ.b)&262143);
                }
                endcase(t,k,occ,n99);
            }
            if(k==3)
            {
                endcase(t,k,occ,n8);
                return;
            }
        }
        if(t==5)
        {
            if(k==0)endcase(t,k,occ,n999);
            if(k==1)endcase(t,k,occ,n98);
            if(k==2)
            {
                endcase(t,k,occ,n7);
                return;
            }
        }
        if(t==6)
        {
            if(k==0)
            {
                endcase(t,k,occ,n88);
                endcase(t,k,occ,n97);
            }
            if(k==1)
            {
                endcase(t,k,occ,n6);
                return;
            }
        }
        if(t==7)
        {
            endcase(t,k,occ,n5);
            return;
        }
        for(int i=start;i<ten.Count;i++)
        {
            M m=ten[i];
            if(!m.ok(occ))continue;
            chosen[t+k]=m;
            doTen(t,k+1,i+1,occ|m);
        }
    }
    static void visit(int t,int last,M occ)
    {
        if(t>=4)
        {
            unions[t]++;
            ten.Clear();
            int e=0xffffff^occ.key();
            for(int k=e;;k=(k-1)&e)
            {
                List<M> bucket;
                if(bykey.TryGetValue(k,out bucket))foreach(M m in bucket)if(m.ok(occ))ten.Add(m);
                if(k==0)break;
            }
            if(t==4)compatible+=ten.Count;
            doTen(t,0,0,occ);
        }
        if(t==7)return;
        foreach(int i in neighbor[last])
        {
            if(!big[i].ok(occ))continue;
            idx[t]=i;
            chosen[t]=big[i];
            visit(t+1,i,occ|big[i]);
        }
    }
    static Stopwatch sw=Stopwatch.StartNew();
    static void Main(string[] args)
    {
        if(args.Length>2)residual=new BinaryWriter(new BufferedStream(File.Create(args[2])));
        big=read("ind11.bin");
        Array.Sort(big);
        var a=read("ind10.bin");
        foreach(M m in a)
        {
            List<M> bs;
            int k=m.key();
            if(!bykey.TryGetValue(k,out bs))
            {
                bs=new List<M>();
                bykey.Add(k,bs);
            }
            bs.Add(m);
        }
        a=null;
        neighbor=new int[big.Length][];
        for(int i=0;i<big.Length;i++)
        {
            var n=new List<int>();
            for(int j=i+1;j<big.Length;j++)if(big[i].ok(big[j]))n.Add(j);
            neighbor[i]=n.ToArray();
        }
        Console.WriteLine("index ready seconds="+sw.Elapsed.TotalSeconds);
        int lo=int.Parse(args[0]),hi=int.Parse(args[1]);
        for(int i=lo;i<hi;i++)
        {
            if(sw.Elapsed.TotalSeconds>1730)
            {
                Console.WriteLine("TIMEOUT first unprocessed "+i);
                return;
            }
            idx[0]=i;
            chosen[0]=big[i];
            visit(1,i,big[i]);
            if((i+1)%1000==0)Console.WriteLine("at={0} four={1} five={2} seconds={3:f2}",i+1,unions[4],unions[5],sw.Elapsed.TotalSeconds);
        }
        for(int t=4;t<=7;t++)
        {
            Console.WriteLine("large={0} unions={1}",t,unions[t]);
            for(int k=0;k<4;k++)if(counts[t,k]>0)Console.WriteLine("large={0} ten={1} exact_calls={2} hits={3}",t,k,counts[t,k],hits[t,k]);
        }
        if(residual!=null)residual.Close();
        Console.WriteLine("COMPLETE [{0},{1}) compatible4={2} pairs4={3} seconds={4:f3}",lo,hi,compatible,pairs,sw.Elapsed.TotalSeconds);
    }
}
