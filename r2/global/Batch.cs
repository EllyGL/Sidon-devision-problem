// Complete a specified disjoint 11-ruler family with 10-rulers, optionally one final 9-ruler.
// Input catalogs from ../four/Gen.cs. CLI: Batch n ten.bin manifest.tsv log.tsv witness.json seconds node-limit-per-case
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Globalization;
struct PairBits : IEquatable<PairBits> {
 public ulong low; public uint high;
 public PairBits(ulong lo,uint hi){low=lo;high=hi;}
 public bool Equals(PairBits b){return low==b.low&&high==b.high;}
 public override int GetHashCode(){return (int)(low^(low>>32)^high);}
 public static PairBits operator |(PairBits a,PairBits b){return new PairBits(a.low|b.low,a.high|b.high);}
 public static PairBits operator ^(PairBits a,PairBits b){return new PairBits(a.low^b.low,a.high^b.high);}
 public bool Fits(PairBits free){return ((low&~free.low)|(high&~free.high))==0;}
 public bool Has(int i){return i<64?((low>>i)&1)!=0:((high>>(i-64))&1)!=0;}
 public int Edge(){return (int)(low&16383)|((int)(high>>4)<<14);}
 public static PairBits Of(int[] points){ulong l=0;uint h=0;foreach(int x in points){if(x<=64)l|=1UL<<(x-1);else h|=1u<<(x-65);}return new PairBits(l,h);}
 public int[] Points(){var b=this;return Enumerable.Range(1,82).Where(x=>b.Has(x-1)).ToArray();}
}
class Batch {
 static Stopwatch sw=Stopwatch.StartNew();static PairBits[] all;static int[] ord,index;static Dictionary<int,int> bins=new Dictionary<int,int>();static List<PairBits>[] stack;
 static int endPolicy, depthMax;static bool tail;static long nodes,limit,queries,comparisons,deadline;static PairBits[] chosen;static PairBits last;static int rootRows;static string status;
 static void Build(string filename){using(var r=new BinaryReader(new BufferedStream(File.OpenRead(filename),1048576))){all=new PairBits[r.BaseStream.Length/12];var freq=new int[all.Length];for(int i=0;i<all.Length;i++){all[i]=new PairBits(r.ReadUInt64(),r.ReadUInt32());int key=all[i].Edge(),pos;if(!bins.TryGetValue(key,out pos)){pos=bins.Count;bins.Add(key,pos);}freq[pos]++;}index=new int[bins.Count+1];for(int i=0;i<bins.Count;i++){index[i+1]=index[i]+freq[i];freq[i]=index[i];}ord=new int[all.Length];for(int i=0;i<all.Length;i++)ord[freq[bins[all[i].Edge()]]++]=i;}}
 static void Rows(PairBits free,List<PairBits> rows){rows.Clear();int key=free.Edge();for(int sub=key;;sub=(sub-1)&key){int pos;if(bins.TryGetValue(sub,out pos))for(int j=index[pos];j<index[pos+1];j++){queries++;var b=all[ord[j]];if(b.Fits(free))rows.Add(b);}if(sub==0)break;}}
 static bool Sidon(PairBits b){ulong seen=0;uint shi=0;ulong rev=0;uint rh=0;int prev=0;for(int i=0;i<82;i++)if(b.Has(i)){int d=i-prev;ulong lo=d>=64?0:rev<<d;uint hi=d==0?rh:d<64?(uint)((rh<<d)|(rev>>(64-d))):(uint)(rev<<(d-64));if(((lo&seen)|(hi&shi))!=0)return false;seen|=lo;shi|=hi;rev=lo|1;rh=hi;prev=i;}return true;}
 static int Pivot(PairBits free,List<PairBits> options){int count=1000000000,px=-1;for(int i=0;i<82;i++)if(free.Has(i)){int n=0;foreach(var b in options){if(b.Has(i)&&++n>=count)break;}if(n<count){count=n;px=i;if(count==0)break;}}return px;}
 static bool Cover(int depth,PairBits free,List<PairBits> options){nodes++;if(nodes>limit||((nodes&255)==1&&sw.ElapsedMilliseconds>=deadline)){status="budget";return false;}if(options.Count<depthMax-depth)return false;
   int pivot=tail?-1:Pivot(free,options);for(int i=0;i<options.Count;i++){PairBits row=options[i];if(pivot>=0&&!row.Has(pivot))continue;PairBits rest=free^row;chosen[depth]=row;
    if(depth+1==depthMax){if(!tail || ((endPolicy==0||(!rest.Has(0)&&!rest.Has(81)))&&Sidon(rest))){last=rest;return true;}continue;}
    var next=stack[depth+1];next.Clear();int begin=tail?i+1:0;for(int j=begin;j<options.Count;j++){comparisons++;if(options[j].Fits(rest))next.Add(options[j]);}
    if(Cover(depth+1,rest,next))return true;if(status=="budget")return false;
   }return false;}
 static int SelfTest(){var groups=new[]{new[]{2,26,27,29,35,47,58,63,73,77},new[]{4,14,18,21,33,34,39,61,70,72},new[]{10,24,32,41,44,45,51,69,74}};deadline=60000;limit=1000000;int success=0;for(int i=0;i<65536;i++){PairBits b=new PairBits((ulong)i<<50,(uint)i>>14);var xs=b.Points();var ss=new HashSet<int>();bool ok=true;for(int j=0;j<xs.Length;j++)for(int k=j;k<xs.Length;k++)if(!ss.Add(xs[j]+xs[k]))ok=false;if(Sidon(b)!=ok)throw new Exception("sum/diff mismatch");}for(int z=0;z<2;z++)for(int bad=0;bad<2;bad++){depthMax=2;tail=z!=0;endPolicy=0;nodes=0;stack=new[]{new List<PairBits>(),new List<PairBits>()};var f=PairBits.Of(groups[0])|PairBits.Of(groups[1]);if(tail)f=f|PairBits.Of(groups[2]);stack[0].Add(PairBits.Of(groups[0]));if(bad==0)stack[0].Add(PairBits.Of(groups[1]));chosen=new PairBits[2];if(Cover(0,f,stack[0])!=(bad==0))throw new Exception("fixture mismatch");success++;}Console.WriteLine("PASS sum/difference 65536 masks; known-cover and missing-row cases: "+success);return 0;}
 public static int Main(string[] a){if(a.Length==1&&a[0]=="--selftest")return SelfTest();if(a.Length!=7||a[0]!="82"){Console.Error.WriteLine("Batch 82 ten.bin cases.tsv log.tsv witness.json seconds node_limit_per_case");return 2;}if(File.Exists(a[4])||File.Exists(a[3]))throw new IOException("new paths required");deadline=1000L*int.Parse(a[5]);limit=long.Parse(a[6]);if(deadline<1000||deadline>1800000||limit<1)throw new ArgumentException();Build(a[1]);PairBits full=new PairBits(ulong.MaxValue,(1u<<18)-1);int ended=0,stopped=0,found=0;
  using(var f=new StreamWriter(a[3])){f.AutoFlush=true;f.WriteLine("id\tstatus\troot_tens\tnodes\tcompares\tindex_tests\twall_s");foreach(var line in File.ReadLines(a[2])){if(sw.ElapsedMilliseconds>=deadline)break;if(line.Length==0||line[0]=='#')continue;var fields=line.Split('\t');int[] p=fields[2].Split(',').Select(int.Parse).ToArray();int[][] large=fields[3].Split('/').Select(x=>x.Split(',').Select(int.Parse).ToArray()).ToArray();endPolicy=int.Parse(fields[4]);if(fields[1]!="82"||p.Length!=8||p.Sum()!=82||large.Length!=p.Count(x=>x==11)||!(endPolicy==0||endPolicy==1))throw new InvalidDataException();var occ=new PairBits();foreach(int[] g in large){if(g.Length!=11||g.Distinct().Count()!=11||g.Any(x=>x<1||x>82))throw new InvalidDataException();var m=PairBits.Of(g);if(!Sidon(m)||!m.Fits(occ^full))throw new InvalidDataException();occ=occ|m;}
   depthMax=p.Count(x=>x==10);tail=p.Count(x=>x==9)==1;if(depthMax+large.Length+(tail?1:0)!=8)throw new InvalidDataException();stack=Enumerable.Range(0,depthMax).Select(x=>new List<PairBits>()).ToArray();chosen=new PairBits[depthMax];status="exhausted";nodes=queries=comparisons=0;long ts=sw.ElapsedMilliseconds;var remain=full^occ;Rows(remain,stack[0]);rootRows=stack[0].Count;bool yes=Cover(0,remain,stack[0]);if(yes){status="witness";found++;var result=large.Concat(chosen.Select(b=>b.Points())).ToList();if(tail)result.Add(last.Points());File.WriteAllText(a[4],"["+string.Join(",",result.Select(g=>"["+string.Join(",",g)+"]"))+"]");}else if(status=="exhausted")ended++;else stopped++;f.WriteLine(string.Join("\t",new object[]{fields[0],status,rootRows,nodes,comparisons,queries,((sw.ElapsedMilliseconds-ts)/1000.0).ToString("F3",CultureInfo.InvariantCulture)}));if(yes)break;}}
  var pr=Process.GetCurrentProcess();Console.WriteLine("finished={0} capped={1} witness={2} total_wall_s={3:F3} cpu_s={4:F3} peak_bytes={5}",ended,stopped,found,sw.Elapsed.TotalSeconds,pr.TotalProcessorTime.TotalSeconds,pr.PeakWorkingSet64);return 0;}
}
