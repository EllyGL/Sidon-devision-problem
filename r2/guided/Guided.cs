// One search thread; compatible with C# 5 / Mono. No numeric or solver dependencies.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;

struct Mask : IEquatable<Mask> {
    public ulong L, H;
    public Mask(ulong l, ulong h) { L=l; H=h; }
    public static Mask Bit(int x) { return x<64 ? new Mask(1UL<<x,0) : new Mask(0,1UL<<(x-64)); }
    public static Mask operator |(Mask a, Mask b) {return new Mask(a.L|b.L,a.H|b.H);}
    public static Mask operator ^(Mask a, Mask b) {return new Mask(a.L^b.L,a.H^b.H);}
    public static Mask operator &(Mask a, Mask b) {return new Mask(a.L&b.L,a.H&b.H);}
    public bool Empty {get {return (L|H)==0;}}
    public bool Equals(Mask b) {return L==b.L && H==b.H;}
    public override bool Equals(object b) {return b is Mask && Equals((Mask)b);}
    public override int GetHashCode() {unchecked {return (int)(L^(L>>32)^H^(H>>32));}}
    public bool Has(int x) {return !(this & Bit(x)).Empty;}
    public int Count {get {return Pop(L)+Pop(H);}}
    public static int Pop(ulong x) {
        unchecked {
            x -= (x>>1)&0x5555555555555555UL;
            x = (x&0x3333333333333333UL)+((x>>2)&0x3333333333333333UL);
            return (int)((((x+(x>>4))&0x0f0f0f0f0f0f0f0fUL)*0x0101010101010101UL)>>56);
        }
    }
    static readonly int[] DeBruijn={0,1,48,2,57,49,28,3,61,58,50,42,38,29,17,4,62,55,59,36,53,51,43,22,45,39,33,30,24,18,12,5,63,47,56,27,60,41,37,16,54,35,52,21,44,32,23,11,46,26,40,15,34,20,31,10,25,14,19,9,13,8,7,6};
    public static int Take(ref ulong x) {unchecked {int i=DeBruijn[((x & (0UL-x))*0x03f79d71b4cb0a89UL)>>58]; x&=x-1; return i;}}
    public int[] Points() { var p=new int[Count]; int j=0; ulong x=L; while(x!=0) p[j++]=Take(ref x); x=H; while(x!=0) p[j++]=64+Take(ref x); return p; }
}
sealed class Case {
    public string Id;
    public int N, End;
    public int[] Need;
    public Mask[] Fixed;
    public Mask Free;
    public static Case Parse(string line) {
        string[] cols=line.Split('\t');
        if(cols.Length!=5 || cols[0].Length==0 || cols[0].Any(c=> !char.IsLetterOrDigit(c) && c!='-' && c!='_')) throw new ArgumentException("bad case line: "+line);
        var cse=new Case{Id=cols[0],N=int.Parse(cols[1]),End=int.Parse(cols[4]),Need=new int[128]};
        if(cse.N<1 || cse.N>127 || cse.End<0 || cse.End>2) throw new ArgumentException("bad n or endpoint policy");
        int[] sizes=Ints(cols[2]);
        foreach(int size in sizes) {if(size<1 || size>cse.N) throw new ArgumentException("bad size"); cse.Need[size]++;}
        if(sizes.Sum()!=cse.N) throw new ArgumentException("wrong size sum");
        for(int x=1;x<=cse.N;x++) cse.Free |= Mask.Bit(x);
        cse.Fixed=cols[3]=="-" ? new Mask[0] : cols[3].Split('/').Select(s=> {
            var mask = new Mask();
            foreach(int x in Ints(s)) {
                if(x<1 || x>cse.N || !cse.Free.Has(x)) throw new ArgumentException("fixed sets intersect, repeat or out of range");
                mask |= Mask.Bit(x); cse.Free ^= Mask.Bit(x);
            }
            if(--cse.Need[mask.Count]<0 || !Sidon(mask) || !cse.Accept(mask)) throw new ArgumentException("invalid fixed set");
            return mask;
        }).ToArray();
        return cse;
    }
    static int[] Ints(string s) {return s.Split(',').Select(x=>int.Parse(x)).ToArray();}
    public bool Accept(Mask m) { return End==0 || (!m.Has(1) && !m.Has(N)) || m.Count>=(End==1 ? 10 : 11); }
    public static bool Sidon(Mask m) {
        int[] p=m.Points();
        var sums=new bool[255];
        for(int i=0;i<p.Length;i++) for(int j=0;j<=i;j++) {int s=p[i]+p[j]; if(sums[s]) return false; sums[s]=true;}
        return true;
    }
}
sealed class Stop : Exception { public Stop(string message):base(message){} }
sealed class Budget {
    public Stopwatch Time=Stopwatch.StartNew(); public long Work;
    readonly double seconds; readonly long limit;
    public Budget(double seconds, long limit) {this.seconds=seconds;this.limit=limit;}
    public void Tick() {
        if(++Work>limit) throw new Stop("work_limit");
        if((Work&4095)==0) Check();
    }
    public void Check() {if(Time.Elapsed.TotalSeconds>=seconds) throw new Stop("time_limit");}
}
struct Row {
    public Mask Set;
    public int Size;
    public Row(Mask s, int k) {Set=s;Size=k;}
}
// Shared immutable index for repeated scans of the [82] size-10 catalog.
// The first and last 14 points form a necessary subset key. Each actual row
// is checked against the whole allowed-point mask after probing that key.
sealed class TenCatalog {
    readonly Dictionary<int,int> bins=new Dictionary<int,int>();
    readonly int[] starts;
    readonly Mask[] entries;
    static int Edge(Mask row) {return (int)((row.L>>1)&16383UL) | ((int)(row.H>>5)<<14);}
    static Mask Read(BinaryReader reader) {
        ulong lo=reader.ReadUInt64(); ulong hi=reader.ReadUInt32();
        return new Mask(lo<<1,(hi<<1)|(lo>>63));
    }
    public TenCatalog(string path, Budget b) {
        var freq=new List<int>();
        using(var stream=new BufferedStream(File.OpenRead(path),1<<20)) using(var reader=new BinaryReader(stream)) {
            if(stream.Length != 17249580L*12)throw new ArgumentException("unexpected ten catalog byte count");
            entries=new Mask[(int)(stream.Length/12)];
            for(int i=0;i<entries.Length;i++) {
                if((i&4095)==0)b.Check();
                int edge=Edge(Read(reader)), bin;
                if(!bins.TryGetValue(edge,out bin)) {bin=freq.Count; bins.Add(edge,bin);freq.Add(0);}
                freq[bin]++;
            }
            starts=new int[freq.Count+1];
            for(int i=0;i<freq.Count;i++) {starts[i+1]=starts[i]+freq[i];freq[i]=starts[i];}
            stream.Position=0;
            for(int i=0;i<entries.Length;i++) {
                if((i&4095)==0)b.Check();
                var row=Read(reader);int bin=bins[Edge(row)];entries[freq[bin]++]=row;
            }
        }
        Console.WriteLine("ten_catalog_rows="+entries.Length+" buckets="+bins.Count+" index_s="+b.Time.Elapsed.TotalSeconds.ToString("0.000000",CultureInfo.InvariantCulture)+" sha256="+Program.Hash(path));
    }
    public void Scan(Mask allowed, Budget b, Action<Mask> add) {
        int e=Edge(allowed);
        for(int key=e;;key=(key-1)&e) {
            b.Tick();int bin;
            if(bins.TryGetValue(key,out bin)) for(int i=starts[bin];i<starts[bin+1];i++) {
                b.Tick();Mask row=entries[i];
                if((row&allowed).Equals(row))add(row);
            }
            if(key==0)break;
        }
    }
}
sealed class Engine {
    readonly Case c; readonly Budget b; readonly long coverLimit; readonly int rowLimit;
    readonly TenCatalog catalog;
    readonly int[] free, add, need, remainder=new int[128];
    public readonly List<Row> Rows=new List<Row>();
    public readonly long[] Counts=new long[128];
    public long EnumNodes, CoverNodes;
    public double EnumSeconds, CoverSeconds;
    List<Mask> selected = new List<Mask>();
    int words, types, max, min, deferred;
    ulong[][] point, size, stack;
    Dictionary<Mask,int> lookup;
    bool profilePossible=true;
    public Engine(Case c, Budget b, long coverLimit, int rowLimit, bool useDeferred=true, TenCatalog catalog=null) {
        this.catalog=catalog;
        this.c=c;this.b=b;this.coverLimit=coverLimit;this.rowLimit=rowLimit;
        free=c.Free.Points();add=new int[free.Length];need=(int[])c.Need.Clone();
        int first=Array.FindIndex(need,k=>k>0);
        if(useDeferred && first>=1 && need[first]==1 && need.Skip(first+1).Any(k=>k>0)) {
            deferred=first;
            need[first]=0;
        }
        for(int k=1;k<need.Length;k++) if(need[k]>0) {if(min==0) min=k;max=k;types+=need[k];}
    }
    // Iterating in increasing order: new positive differences are mutually distinct
    // and only need to be tested against the old difference mask.
    void Enum(int start, int count, Mask set, Mask diffs) {
        b.Tick(); EnumNodes++;
        if(count>=min && need[count]>0 && c.Accept(set)) {
            if(Rows.Count==rowLimit) throw new Stop("row_limit");
            Rows.Add(new Row(set,count));Counts[count]++;
        }
        if(count==max) return;
        int next=count+1; while(need[next]==0) next++;
        for(int j=start;j<=free.Length-(next-count);j++) {
            int x=free[j]; var updated=diffs; bool ok=true;
            for(int i=count-1;i>=0;i--) {
                var bit=Mask.Bit(x-add[i]);
                if(!(diffs&bit).Empty){ok=false;break;}
                updated|=bit;
            }
            if(ok) {add[count]=x;Enum(j+1,count+1,set|Mask.Bit(x),updated);}
        }
    }
    public void Enumerate() {
        var sw=Stopwatch.StartNew();
        try {
            if(catalog!=null && c.N==82 && min==10 && max==10) {
                catalog.Scan(c.Free,b,set=> {
                    if(Rows.Count==rowLimit)throw new Stop("row_limit");
                    Rows.Add(new Row(set,10));Counts[10]++;
                });
            } else if(types>0) Enum(0,0,new Mask(),new Mask());
        } finally {EnumSeconds=sw.Elapsed.TotalSeconds;}
    }
    void Index() {
        words=(Rows.Count+63)/64;
        point = new ulong[c.N+1][]; foreach(int v in free) point[v]=new ulong[words];
        size = new ulong[128][]; for(int k=1;k<need.Length;k++) if(need[k]>0) size[k]=new ulong[words];
        stack=new ulong[types][]; for(int i=0;i<types;i++) stack[i]=new ulong[words];
        lookup=new Dictionary<Mask,int>(Rows.Count);
        for(int k=1;k<need.Length;k++) if(Counts[k]<need[k]) { profilePossible=false;return; }
        for(int i=0;i<Rows.Count;i++) {
            b.Tick();
            var row=Rows[i]; ulong bit=1UL<<(i&63); int w=i>>6;
            ulong m=row.Set.L; while(m!=0) point[Mask.Take(ref m)][w] |= bit;
            m=row.Set.H; while(m!=0) point[64+Mask.Take(ref m)][w] |= bit;
            size[row.Size][w] |= bit; stack[0][w] |= bit; lookup.Add(row.Set,i);
        }
    }
    bool Solve(Mask remain, int depth, int first=0) {
        b.Tick(); if(CoverNodes==coverLimit) throw new Stop("cover_limit"); CoverNodes++;
        int left=types-depth;
        if(deferred!=0) {
            // A unique smallest class is fully determined by the others. Avoid
            // materializing its huge catalog. Order chosen row IDs to keep each
            // combination once, and check the literal complement at the leaf.
            if(left==0) {
                if(!SidonRemainder(remain)) return false;
                selected.Add(remain);return true;
            }
            var candidates=stack[depth];
            if(!EnoughRows(candidates,first)) return false;
            for(int w=first>>6;w<words;w++) {
                ulong options=candidates[w];
                if(w==(first>>6)) options&=ulong.MaxValue<<(first&63);
                while(options!=0) {
                    b.Tick(); int index=64*w+Mask.Take(ref options); Row row=Rows[index];
                    var rest=remain^row.Set;
                    if(left==1) {
                        if(!SidonRemainder(rest))continue;
                        selected.Add(rest);selected.Add(row.Set);return true;
                    }
                    Select(row, candidates, stack[depth+1]);
                    if(Solve(rest,depth+1,index+1)) {selected.Add(row.Set);return true;}
                    need[row.Size]++;
                }
            }
            return false;
        }
        if(left==1) {
            if(need[remain.Count]==0 || !lookup.ContainsKey(remain)) return false;
            selected.Add(remain); return true;
        }
        var alive=stack[depth]; int best=int.MaxValue, pivot=0;
        ulong ml=remain.L, mh=remain.H;
        while((ml|mh)!=0) {
            int x=ml!=0 ? Mask.Take(ref ml) : 64+Mask.Take(ref mh);
            int count=0; var col=point[x];
            for(int w=0;w<words && count<best;w++) count+=Mask.Pop(col[w]&alive[w]);
            if(count==0) return false;
            if(count<best) {best=count;pivot=x;}
        }
        var p=point[pivot];
        for(int w=0;w<words;w++) {
            ulong options=p[w]&alive[w];
            while(options!=0) {
                b.Tick(); int i=64*w+Mask.Take(ref options); Row row=Rows[i]; var rest=remain^row.Set;
                if(left==2) {
                    if(need[rest.Count]>(row.Size==rest.Count ? 1 : 0) && lookup.ContainsKey(rest)) {
                        selected.Add(row.Set);selected.Add(rest);return true;
                    }
                    continue;
                }
                Select(row, alive, stack[depth+1]);
                if(Solve(rest,depth+1)) {selected.Add(row.Set);return true;}
                need[row.Size]++;
            }
        }
        return false;
    }
    bool SidonRemainder(Mask m) {
        if(!c.Accept(m))return false;
        var differences=new Mask(); int count=0;
        ulong lo=m.L, hi=m.H;
        while((lo|hi)!=0) {
            int x=lo!=0 ? Mask.Take(ref lo) : 64+Mask.Take(ref hi);
            for(int i=count-1;i>=0;i--) {
                Mask d=Mask.Bit(x-remainder[i]);
                if(!(differences&d).Empty)return false;
                differences|=d;
            }
            remainder[count++]=x;
        }
        return true;
    }
    bool EnoughRows(ulong[] alive, int first) {
        int start=first>>6;
        for(int k=min;k<=max;k++) if(need[k]>0) {
            int count=0;
            for(int w=start;w<words && count<need[k];w++) {
                ulong bits=alive[w]&size[k][w];
                if(w==start) bits&=ulong.MaxValue<<(first&63);
                count+=Mask.Pop(bits);
            }
            if(count<need[k])return false;
        }
        return true;
    }
    void Select(Row row, ulong[] alive, ulong[] next) {
        int[] points=row.Set.Points();
        bool exhaust=--need[row.Size]==0;
        for(int w=0;w<words;w++) {
            ulong banned=exhaust ? size[row.Size][w] : 0UL;
            foreach(int x in points) banned|=point[x][w];
            next[w]=alive[w]&~banned;
        }
    }
    public Mask[] Complete() {
        var sw=Stopwatch.StartNew();
        try {
            if(types>0) { Index(); if(!profilePossible || !Solve(c.Free,0)) return null; }
            var parts=c.Fixed.Concat(selected).ToArray();
            var distinct=new Mask(); int[] counts=new int[128];
            foreach(var p in parts) {
                if(!(p&distinct).Empty || !Case.Sidon(p) || !c.Accept(p)) throw new InvalidOperationException("invalid output");
                distinct |= p; counts[p.Count]++;
            }
            int[] expected=(int[])c.Need.Clone();foreach(var p in c.Fixed)expected[p.Count]++;
            if(!expected.SequenceEqual(counts) || distinct.Count!=c.N || distinct.Has(0) || distinct.Points().Any(v=>v>c.N)) throw new InvalidOperationException("wrong output coverage or sizes");
            return parts;
        } finally {CoverSeconds=sw.Elapsed.TotalSeconds;}
    }
}
static class Program {
    static string Round(double n) {return n.ToString("0.000000",CultureInfo.InvariantCulture);}
    static string Json(Mask[] parts) {return "[\n  "+string.Join(",\n  ",parts.Select(p=>"["+string.Join(",",p.Points())+"]"))+"\n]\n";}
    public static string Hash(string path) {using(var f=File.OpenRead(path)) using(var h=SHA256.Create())return BitConverter.ToString(h.ComputeHash(f)).Replace("-","").ToLowerInvariant();}
    static void Selftest() {
        for(int x=0;x<128;x++) {var m=Mask.Bit(x); if(m.Count!=1 || m.Points()[0]!=x) throw new Exception("bit mask");}
        var b=new Budget(60,long.MaxValue);int tests=0, feasible=0;
        // Every possible size multiset with <=3 colors on [1..10], plus frozen
        // point 1 as a singleton when present. Check the full row catalog against
        // literal pair sums, then solve independently by assigning integer labels.
        for(int n=1;n<=10;n++) for(int a=1;a<=n;a++) for(int z=0;z<=n-a;z++) {
            int w=n-a-z;if(z!=0 && z<a || w!=0 && (z==0 ? w<a : w<z)) continue;
            var sizes=new[]{a,z,w}.Where(x=>x>0).OrderBy(x=>x).ToArray();
            if(z==0 && w!=0) continue; // avoid repeating 2-part profiles
            for(int pin=0;pin<=(sizes[0]==1?1:0);pin++) {
                var c=Case.Parse("toy\t"+n+"\t"+string.Join(",",sizes)+"\t"+(pin==0?"-":"1")+"\t0");
                bool[] catalog=new bool[1<<(n+1)];
                var en=new Engine(c,b,long.MaxValue,100000,false); en.Enumerate();
                foreach(var row in en.Rows) {if(catalog[(int)row.Set.L]) throw new Exception("duplicate row");catalog[(int)row.Set.L]=true;}
                for(int v=1;v<catalog.Length;v++) {var mask=new Mask((ulong)v,0);bool yes=(mask&c.Free).Equals(mask) && c.Need[mask.Count]>0 && Case.Sidon(mask);if(yes!=catalog[v])throw new Exception("enumeration");}
                int[] target=sizes.Skip(pin).ToArray();
                bool expect=Label(c.Free.Points(),0,target,new Mask[target.Length]);
                if(expect!=(en.Complete()!=null)) throw new Exception("cover feasibility");
                var deferred = new Engine(c,b,long.MaxValue,100000); deferred.Enumerate();
                if(expect!=(deferred.Complete()!=null)) throw new Exception("complement feasibility");
                tests++; if(expect)feasible++;
            }
        }
        Console.WriteLine("selftest=PASS small_profiles="+tests+" feasible="+feasible);
    }
    static bool Label(int[] free,int at,int[] sizes,Mask[] parts) {
        if(at==free.Length) return parts.All(Case.Sidon);
        for(int i=0;i<sizes.Length;i++) if(parts[i].Count<sizes[i]) {
            parts[i]|=Mask.Bit(free[at]);if(Label(free,at+1,sizes,parts))return true;parts[i]^=Mask.Bit(free[at]);
        }
        return false;
    }
    public static int Main(string[] a) {
        if(a.Length==1 && a[0]=="--selftest") {Selftest();return 0;}
        if(a.Length!=6 && a.Length!=7) {Console.Error.WriteLine("usage: Guided cases.tsv witness.json seconds work-limit cover-node-limit-per-case row-limit-per-case [ten82.bin]");return 2;}
        double sec=double.Parse(a[2],CultureInfo.InvariantCulture);long work=long.Parse(a[3]), nodes=long.Parse(a[4]);int rows=int.Parse(a[5]);
        if(!(sec>0 && sec<=1750) || work<1 || nodes<1 || rows<1 || rows>2000000 || File.Exists(a[1])) throw new ArgumentException("bad budget or non-fresh witness path");
        var b=new Budget(sec,work); var proc=Process.GetCurrentProcess();
        Console.WriteLine("manifest_sha256="+Hash(a[0])+" output="+a[1]+" seconds="+Round(sec)+" work_limit="+work+" cover_node_limit="+nodes+" row_limit="+rows+" clr="+Environment.Version);
        TenCatalog catalog=a.Length==7 ? new TenCatalog(a[6],b) : null;
        string overall="manifest_done";int tried=0, exhausted=0, capped=0;
        foreach(string line in File.ReadLines(a[0])) {
            if(line.Length==0 || line[0]=='#')continue;
            if(b.Time.Elapsed.TotalSeconds>=sec || b.Work>=work) {overall="budget";break;}
            var c=Case.Parse(line); var e=new Engine(c,b,nodes,rows,true,catalog); string status;
            Mask[] sol=null;tried++;
            try {e.Enumerate();sol=e.Complete(); status=sol==null ? "exhausted" : "witness";}
            catch(Stop s) {status=s.Message;}
            if(status=="exhausted")exhausted++;
            if(sol==null && status!="exhausted")capped++;
            Console.WriteLine("case="+c.Id+" free="+c.Free.Count+" fixed="+c.Fixed.Length+" status="+status+" rows="+string.Join(",",e.Counts.Select((v,k)=>new{v,k}).Where(x=>x.v>0).Select(x=>x.k+":"+x.v))+" enum_nodes="+e.EnumNodes+" cover_nodes="+e.CoverNodes+" enum_s="+Round(e.EnumSeconds)+" cover_s="+Round(e.CoverSeconds)+" wall_s="+Round(b.Time.Elapsed.TotalSeconds)+" work="+b.Work);
            if(sol!=null) {using(var f=new StreamWriter(new FileStream(a[1],FileMode.CreateNew)))f.Write(Json(sol));overall="witness";break;}
            if(status=="work_limit" || status=="time_limit") {overall="budget";break;}
        }
        proc.Refresh();
        Console.WriteLine("result="+overall+" tried="+tried+" exhausted="+exhausted+" capped="+capped+" wall_s="+Round(b.Time.Elapsed.TotalSeconds)+" cpu_s="+Round(proc.TotalProcessorTime.TotalSeconds)+" peak_bytes="+proc.PeakWorkingSet64+" work="+b.Work);
        return overall=="witness" ? 0 : 1;
    }
}
