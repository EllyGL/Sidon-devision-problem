// Starting at 0 loses only translations. A prospective adjacent gap must be unused.
// Sum of r smallest unused positive differences bounds from below the next r adjacent gaps.
using System;using System.Diagnostics;
class Span {
 static long nodes,hits; static int k,max; static bool[] used; static int[] p;static Stopwatch sw=Stopwatch.StartNew();
 static void Visit(int n){nodes++;if(n==k){hits++;return;}int left=k-n,min=0,got=0;
  for(int d=1;d<=max&&got<left;d++)if(!used[d]){min+=d;got++;}if(got<left||p[n-1]+min>max)return;
  for(int x=p[n-1]+1;x<=max-(left-1)*left/2;x++){int j=0;for(;j<n;j++)if(used[x-p[j]])break;if(j<n)continue;for(j=0;j<n;j++)used[x-p[j]]=true;p[n]=x;Visit(n+1);for(j=0;j<n;j++)used[x-p[j]]=false;}
 }
 static void Main(string[] a){k=int.Parse(a[0]);max=int.Parse(a[1]);used=new bool[max+1];p=new int[k];Visit(1);Console.WriteLine("k={0} max_span={1} first_mark=0 count={2} nodes={3} wall_s={4:F3} peak_bytes={5}",k,max,hits,nodes,sw.Elapsed.TotalSeconds,Process.GetCurrentProcess().PeakWorkingSet64);}
}
