// Enumerate disjoint 11-set pairs/triples on [n], mod reflection, from Gen's catalog.
// Emit a uniform deterministic reservoir sample for two group-size profiles or a selected shard.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Diagnostics;
class Atlas {
 struct Bits : IEquatable<Bits> {
   public ulong lo; public uint hi;
   public Bits(ulong l,uint h){lo=l;hi=h;}
   public bool Equals(Bits q){return lo==q.lo && hi==q.hi;}
   public override int GetHashCode(){return lo.GetHashCode()^(int)hi;}
   public bool Disjoint(Bits q){return ((lo&q.lo)|(hi&q.hi))==0;}
   public bool Has(int x){return x<64?((lo>>x)&1)!=0:((hi>>(x-64))&1)!=0;}
 }
 static Bits[] rows; static int[] flip; static string[] text; static int n,t,shards,shard,sample;static long total,canonical,selected,both,fixedSym;
 static int[][] reservoir;static StreamWriter writer;static uint state;
 static uint Random32(){state^=state<<13;state^=state>>17;state^=state<<5;return state;}
 static uint Uniform(uint m){uint threshold=unchecked(0u-m)%m,v;do{v=Random32()-1;}while(v>=uint.MaxValue-uint.MaxValue%m);return v%m;}
 static bool Canon(int i,int j,int k,out bool tied){int a=flip[i],b=flip[j],c=k<0?Int32.MaxValue:flip[k];if(b<a){int z=a;a=b;b=z;}if(c<b){int z=b;b=c;c=z;}if(b<a){int z=a;a=b;b=z;}int d=k<0?Int32.MaxValue:k;tied=a==i&&b==j&&c==d;return a>i||a==i&&(b>j||b==j&&c>=d);}
 static void Output(int i,int j,int k){var sets=text[i]+"/"+text[j]+(k<0?"":"/"+text[k]);var prof=k<0?"11,11,10,10,10,10,10,10":"11,11,11,10,10,10,10,9";writer.WriteLine("t"+t+"-"+i+"-"+j+(k<0?"":"-"+k)+"\t"+n+"\t"+prof+"\t"+sets+"\t"+(k<0?0:1));}
 static void Visit(int i,int j,int k){total++; bool tied;if(!Canon(i,j,k,out tied))return;if(tied)fixedSym++;long id=canonical++;bool left=rows[i].Has(0)||rows[j].Has(0)||k>=0&&rows[k].Has(0);bool right=rows[i].Has(n-1)||rows[j].Has(n-1)||k>=0&&rows[k].Has(n-1);if(left&&right)both++;if(id%shards!=shard)return;selected++;
   if(sample<=0){Output(i,j,k);return;}long p=selected<=sample?selected-1:Uniform(checked((uint)selected));if(p<sample)reservoir[p]=new[]{i,j,k};}
 static List<int>[] Adjacency(){var g=new List<int>[rows.Length];for(int i=0;i<g.Length;i++){g[i]=new List<int>();for(int j=i+1;j<g.Length;j++)if(rows[i].Disjoint(rows[j]))g[i].Add(j);}return g;}
 public static int Main(string[] a){if(a.Length!=8){Console.WriteLine("Atlas n catalog.bin t shards shard sample seed cases.tsv");return 2;}n=int.Parse(a[0]);t=int.Parse(a[2]);shards=int.Parse(a[3]);shard=int.Parse(a[4]);sample=int.Parse(a[5]);state=uint.Parse(a[6]);if(n!=82||(t!=2&&t!=3)||shards<1||shard<0||shard>=shards||sample<0||state==0)throw new ArgumentException();var sw=Stopwatch.StartNew();var dd=new Dictionary<Bits,int>();using(var f=new BinaryReader(File.OpenRead(a[1]))){rows=new Bits[f.BaseStream.Length/12];if(rows.Length*12!=f.BaseStream.Length)throw new InvalidDataException();for(int i=0;i<rows.Length;i++){rows[i]=new Bits(f.ReadUInt64(),f.ReadUInt32());dd.Add(rows[i],i);}}
 flip=new int[rows.Length];text=new string[rows.Length];for(int i=0;i<rows.Length;i++){var xs=Enumerable.Range(0,n).Where(x=>rows[i].Has(x)).ToArray();if(xs.Length!=11||xs.SelectMany((x,u)=>xs.Skip(u+1).Select(y=>y-x)).Distinct().Count()!=55)throw new InvalidDataException();ulong l=0;uint h=0;foreach(var x in xs){int y=n-1-x;if(y<64)l|=1UL<<y;else h|=1U<<(y-64);}flip[i]=dd[new Bits(l,h)];text[i]=string.Join(",",xs.Select(x=>x+1));}
 var g=Adjacency();reservoir=new int[sample][];using(writer=new StreamWriter(a[7],false)){for(int i=0;i<g.Length;i++)foreach(int j in g[i]){if(t==2){Visit(i,j,-1);continue;}foreach(int k in g[j])if(rows[i].Disjoint(rows[k]))Visit(i,j,k);}foreach(var u in reservoir)if(u!=null)Output(u[0],u[1],u[2]);}
 if(2*canonical!=total+fixedSym)throw new Exception("orbit count mismatch");Console.WriteLine("t={0} all={1} canonical={2} self_reflections={3} canonical_cover_both_endpoints={4} shard_size={5} written={6} wall_s={7:F3} peak_bytes={8}",t,total,canonical,fixedSym,both,selected,sample==0?selected:Math.Min(selected,sample),sw.Elapsed.TotalSeconds,Process.GetCurrentProcess().PeakWorkingSet64);return 0;}
}
