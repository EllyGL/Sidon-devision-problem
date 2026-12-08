using System;
using System.IO;
using System.Diagnostics;
using System.Text;
using System.Collections.Generic;
using System.Linq;
using System.Globalization;
using System.Web.Script.Serialization;

// All entries 1..N participate; color -1 denotes a hole only in the ejection walk.
sealed class Repair {
    const string Version="sr-repair-1.0";
    int n,k, w; int[] col, seedCol, bestCol, sz, pos, sums, pA, pB;
    int[][] mem; uint rng; int objective, best=int.MaxValue, bestAt, startBest;
    int maxDist, bestDist, minH=int.MaxValue, maxH, maxClass, restarts, singles, doubles, kickCount;
    long shifts, evaluations, statesAtOne; int[] moved; int changedPoints;
    int[] ban, banEvict, fill, hole, eMask; int[] primary = new int[120];
    int step, limit, seconds; string mode,outPath,inputPath;
    Stopwatch clock = new Stopwatch(); bool quiet=false;
    uint Next(){uint x=rng; x^=x<<13; x^=x>>17; x^=x<<5; return rng=x;}
    int R(int m){return (int)(((ulong)Next()*(uint)m)>>32);}
    void Shuffle(int[] a,int len){for(int i=len-1;i>0;i--){int j=R(i+1),t=a[i]; a[i]=a[j];a[j]=t;}}
    static int[][] Load(string path){return new JavaScriptSerializer().Deserialize<int[][]>(File.ReadAllText(path));}
    Repair(int[][] groups,uint rs){
        if(groups==null || groups.Length==0 || rs==0) throw new ArgumentException("empty seed");
        n=groups.Sum(g=>g.Length)+1; k=groups.Length; w=2*n+1;
        if(n<2 || n>120 || k>32) throw new ArgumentException("requires 2<=target<=120, <=32 colors");
        rng=rs; seedCol=Enumerable.Repeat(-1,n+1).ToArray();
        for(int c=0;c<k;c++) foreach(int x in groups[c]){
            if(x<=0||x>=n||seedCol[x]!=-1)throw new ArgumentException("input not a partition of 1..N-1"); seedCol[x]=c;}
        col=new int[n+1]; sz=new int[k]; pos=new int[n+1]; sums=new int[k*w]; pA=new int[k*w]; pB=new int[k*w];
        mem=new int[k][];for(int i=0;i<k;i++)mem[i]=new int[n+1];
        ban=new int[(n+1)*k]; banEvict=new int[n+1]; fill=new int[n+1];hole=new int[n+1];eMask=new int[n+1];moved=new int[n+1];
        Reset(seedCol); if(objective!=0)throw new ArgumentException("input seed violates distinct unordered pair sums, including diagonals");
    }
    void Reset(int[] a){Array.Clear(sz,0,k); Array.Clear(sums,0,sums.Length);Array.Clear(ban,0,ban.Length);Array.Clear(banEvict,0,banEvict.Length);objective=0;
        for(int x=1;x<=n;x++)col[x]=-1;
        for(int x=1;x<=n;x++)if(a[x]>=0)Add(x,a[x]);}
    void Make(int i,int x,int y){objective+=sums[i]++;pA[i]=x;pB[i]=y;}
    void Add(int x,int c){int b=c*w;for(int j=0;j<sz[c];j++){int y=mem[c][j];Make(b+x+y,x,y);} Make(b+2*x,x,x); col[x]=c;pos[x]=sz[c];mem[c][sz[c]++]=x;}
    void Del(int x){int c=col[x],b=c*w;for(int j=0;j<sz[c];j++) objective-=--sums[b+x+mem[c][j]];
        int last=mem[c][--sz[c]];mem[c][pos[x]]=last;pos[last]=pos[x];col[x]=-1;}
    int Gain(int x,int c){int b=c*w, cost=sums[b+2*x];for(int j=0;j<sz[c];j++)cost+=sums[b+x+mem[c][j]];return cost;}
    int Loss(int x){int c=col[x],b=c*w,cost=0;for(int j=0;j<sz[c];j++)cost+=sums[b+x+mem[c][j]]-1;return cost;}
    void Move(int x,int c){Del(x);Add(x,c);Mark(x);shifts++;}
    void Mark(int x){if(x<n && moved[x]==0){moved[x]=1;changedPoints++;}}
    static string Groups(int[] a,int k){return "["+string.Join(",",Enumerable.Range(0,k).Select(c=>"["+string.Join(",",Enumerable.Range(1,a.Length-1).Where(x=>a[x]==c))+"]"))+"]";}
    int Dist(int[] a){int d=0;for(int i=1;i<n;i++)if(a[i]!=seedCol[i])d++;return d;}
    void Save(int value,int[] a){if(value>=best)return;best=value;bestCol=(int[])a.Clone();bestAt=step;bestDist=Dist(a);
        if(outPath!=null)File.WriteAllText(outPath+".json",Groups(a,k)+Environment.NewLine);
        if(!quiet)Console.WriteLine("improvement step={0} collision_pairs={1} old_hamming={2} seconds={3:F3}",step,best,bestDist,clock.Elapsed.TotalSeconds);}
    int Greedy(int x){int bc=-1,low=int.MaxValue, ties=0;for(int c=0;c<k;c++){int v=Gain(x,c);if(v<low){low=v;bc=c;ties=1;}else if(v==low&&R(++ties)==0)bc=c;}return bc;}
    void Start(){Reset(seedCol);int[] start=new int[k];for(int c=0;c<k;c++){start[c]=Gain(n,c);}
        int bc=Greedy(n);Add(n,bc);startBest=objective;Save(objective,col);
        if(!quiet)Console.WriteLine("single_append_scores={0}",string.Join(",",start));}
    // Complete-color walk: exact removal/insertion energy; swaps are evaluated in a temporary reduced state.
    int episodeBest,lastBetter; int[] candX,canLoss;
    void FullStep(){
        int nc=0; for(int x=1;x<=n;x++){int v=Loss(x);canLoss[x]=v;if(v>0)candX[nc++]=x;}
        if(nc==0)throw new Exception("score invariant");
        int bx=0,bc=0,by=0;long low=long.MaxValue;int ties=0;
        bool sweep=(step%5==0);Shuffle(candX,nc); if(nc>9)nc=9;
        for(int i=0;i<nc;i++){
            int x=candX[i],a=col[x],baseLoss=canLoss[x];
            for(int c=0;c<k;c++)if(c!=a){int g=Gain(x,c);int d=g-baseLoss;evaluations++;
                long key=(long)d*100+(ban[x*k+c]>step && objective+d>=best ? 340:0);
                if(key<low){low=key;bx=x;bc=c;by=0;ties=1;}else if(key==low&&R(++ties)==0){bx=x;bc=c;by=0;}
            }
            if(sweep){Del(x);for(int y=1;y<=n;y++){int c=col[y];if(c<0||c==a)continue;int yl=canLoss[y];
                    Del(y);int d=Gain(y,a)+Gain(x,c)-baseLoss-yl;Add(y,c);evaluations++;
                    long key=(long)d*100+((ban[x*k+c]>step||ban[y*k+a]>step)&&objective+baseLoss+d>=best?340:0);
                    if(key<low){low=key;bx=x;bc=c;by=y;ties=1;}else if(key==low&&R(++ties)==0){bx=x;bc=c;by=y;}
                } Add(x,a);}
        }
        int old=col[bx];if(by>0){Move(by,old);ban[by*k+bc]=step+2+R(9);doubles++;}else singles++;
        Move(bx,bc);ban[bx*k+old]=step+2+R(9);Save(objective,col);
        if(objective<episodeBest){episodeBest=objective;lastBetter=step;}
        if(step-lastBetter>=180+step%23){restarts++;lastBetter=step;
            if(restarts%3!=0)Reset(bestCol);else if(restarts%2==0){Reset(seedCol);Add(n,R(k));}
            int kkick=1+R((n<9?2:6));for(int j=0;j<kkick;j++){int x=1+R(n),c=R(k-1);if(c>=col[x])c++;Move(x,c);kickCount++; Save(objective,col);if(best==0)break;}
            episodeBest=objective;
        }
    }
    // Hitting sets for inserting x into a conflict-free color: each equal-sum pair needs
    // eviction of the partner of x or an endpoint of the old pair. Hitting all is exact.
    int ex,ec,maskCount; long ejKey;int ejX,ejC,ejMask,ejTies,ejCount; bool relax;
    void Hit(int used,int cost,int tossed,int cap){
        int missing=0; for(int j=0;j<maskCount;j++)if((used&eMask[j])==0){missing=eMask[j];break;}
        if(missing==0){evaluations++;long key=100L*cost+((ban[ex*k+ec]>step)?(relax?15:121):0)+tossed*(relax?7:56);
            if(key<ejKey){ejKey=key;ejX=ex;ejC=ec;ejMask=used;ejCount=cost;ejTies=1;}
            else if(key==ejKey && R(++ejTies)==0){ejX=ex;ejC=ec;ejMask=used;ejCount=cost;} return;}
        if(cost==cap || 100L*(cost+1)>ejKey)return;
        for(int j=0;j<sz[ec];j++)if((missing&(1<<j))!=0)Hit(used|(1<<j),cost+1,tossed+(banEvict[mem[ec][j]]>step?1:0),cap);
    }
    void Insertions(int x,int c,int cap){ex=x;ec=c;int b=c*w;maskCount=0;
        // Under partial-state objective=0, pA/pB of an occupied slot are exact: deletions only empty a sum, never change its owner.
        for(int j=-1;j<sz[c];j++){int y=j<0?x:mem[c][j], i=b+x+y;if(sums[i]!=0){int m=(1<<pos[pA[i]])|(1<<pos[pB[i]]);if(j>=0)m|=1<<j;eMask[maskCount++]=m;}}
        Hit(0,0,0,cap);}
    int holeBest, walkBestLast;int[] holeArchive;int nearestH=int.MaxValue;int oneLast;
    void PartialStep(){
        int h=0;for(int x=1;x<=n;x++)if(col[x]<0)hole[h++]=x;
        if(objective!=0)throw new Exception("partial invariant");
        minH=Math.Min(minH,h);maxH=Math.Max(maxH,h);if(h==0){Save(0,col);return;}
        if(h==1)statesAtOne++;
        if(h<=3 || (step&127)==1){ // completely and reversibly materialize a full candidate for evaluation only.
            Array.Copy(col,fill,n+1);Shuffle(hole,h);int[] actual=new int[3]; // up to 3 insertions use the small buffer; else array of h
            if(h>3)actual=new int[h];for(int i=0;i<h;i++){int x=hole[i];actual[i]=Greedy(x);Add(x,actual[i]);}
            int full=objective;Save(full,col);
            // Full trial states have overlapping old pair sums: restore owner pointers by rebuilding
            // only touched classes (cheap for h small), not by attempting to invert stale pointers.
            for(int i=h-1;i>=0;i--)Del(hole[i]);
            for(int i=0;i<h;i++){int c=actual[i],b=c*w;for(int j=0;j<sz[c];j++)for(int l=0;l<=j;l++){int x=mem[c][j],y=mem[c][l];pA[b+x+y]=x;pB[b+x+y]=y;}}
            if(h<nearestH||(h==nearestH && full<holeBest)){holeBest=full;nearestH=h;holeArchive=(int[])col.Clone();walkBestLast=step;}
            if(best==0)return;
        }
        if((step-oneLast>3200 && h>1)|| h>10 || step-walkBestLast>4200){
            if(R(3)==0)Reset(seedCol);else Reset(holeArchive==null?seedCol:holeArchive);
            restarts++;oneLast=walkBestLast=step;
            int count=1+R(3);for(int j=0;j<count;j++){int x=1+R(n);if(col[x]>=0){Del(x);Mark(x);kickCount++;}}return;}
        if(h==1)oneLast=step;
        if((step>1 && R(118)==0) && h<=4){int y=1+R(n);if(col[y]>=0){Del(y);Mark(y);kickCount++;return;}}
        ejKey=long.MaxValue;relax=R(5)==0;Shuffle(hole,h);
        bool limitColors=R(31)==0;int focus=R(k);int cap=(h>=3?2:3);
        for(int i=0;i<h;i++)for(int c=0;c<k;c++)if(!limitColors || c==focus)Insertions(hole[i],c,cap);
        if(ejKey==long.MaxValue){for(int i=0;i<h;i++)for(int c=0;c<k;c++)Insertions(hole[i],c,4);}
        if(ejKey==long.MaxValue){int y=1+R(n);if(col[y]>=0){Del(y);Mark(y);kickCount++;}return;}
        for(int j=sz[ejC]-1;j>=0;j--)if((ejMask&(1<<j))!=0){int y=mem[ejC][j];Del(y);ban[y*k+ejC]=step+3+R(12);Mark(y);shifts++;}
        Add(ejX,ejC);Mark(ejX);shifts++;banEvict[ejX]=step+2+R(9);
        if(ejCount==1)singles++;if(ejCount==2)doubles++;if(ejCount>maxClass)maxClass=ejCount;
        if(objective!=0)throw new Exception("invalid ejection");if(h==1&&ejCount==0)Save(0,col);
    }
    void Run(string target,string strategy,int steps,int secs,string output){if(strategy!="tabu"&&strategy!="eject")throw new ArgumentException("mode must be tabu or eject");
        if(steps<=0||secs<=0||secs>1800)throw new ArgumentException("positive steps and 1..1800 seconds required");
        mode=strategy;limit=steps;seconds=secs;outPath=output;inputPath=target;uint rs=rng;clock.Start();
        Console.WriteLine("version={0} mode={1} target={2} k={3} seed={4} step_cap={5} wall_cap_s={6} input={7} output_prefix={8} clr={9} os={10} is64={11} utc={12:o}",Version,mode,n,k,rs,limit,seconds,inputPath,outPath,Environment.Version,Environment.OSVersion.VersionString,Environment.Is64BitProcess,DateTime.UtcNow);
        Start(); episodeBest=objective;candX=new int[n+1];canLoss=new int[n+1];if(mode=="eject")Reset(seedCol);
        if(k==1){if(best!=0)Console.WriteLine("only_one_color no other complete colorings");}
        else for(step=1;step<=limit&&best>0;step++){
            if((step&255)==1 && clock.Elapsed.TotalSeconds>=seconds)break;
            if(mode=="eject")PartialStep();else FullStep();maxDist=Math.Max(maxDist,Dist(col));
        }
        clock.Stop(); Process p=Process.GetCurrentProcess();p.Refresh();
        Console.WriteLine("end mode={0} steps={1} best_collision_pairs={2} best_at={3} best_old_hamming={4} max_old_hamming={5} changed_distinct_old={6}/{7} evaluations={8} committed_point_changes={9} single_moves={10} double_moves={11} kick_changes={12} restarts={13} min_holes_seen={14} max_holes_seen={15} one_hole_states={16} max_eject={17} wall_seconds={18:F4} cpu_seconds={19:F4} peak_working_set_bytes={20} utc={21:o}",mode,Math.Max(0,step-1),best,bestAt,bestDist,maxDist,changedPoints,n-1,evaluations,shifts,singles,doubles,kickCount,restarts,minH==int.MaxValue?-1:minH,maxH,statesAtOne,maxClass,clock.Elapsed.TotalSeconds,p.TotalProcessorTime.TotalSeconds,p.PeakWorkingSet64,DateTime.UtcNow);
    }
    static int Independent(int[] a,int k){int cnt=0;for(int c=0;c<k;c++){var seen=new Dictionary<int,int>();for(int x=1;x<a.Length;x++)if(a[x]==c)for(int y=x;y<a.Length;y++)if(a[y]==c){int v;seen.TryGetValue(x+y,out v);cnt+=v;seen[x+y]=v+1;}}return cnt;}
    static void Self(){
        var z=new Repair(new int[][]{new int[]{1,4,5},new int[]{2,3},new int[]{6,7}},18931u);z.quiet=true;
        int trials=0;for(int mask=0;mask<6561;mask++){int v=mask;var a=(int[])z.seedCol.Clone();for(int x=1;x<=z.n;x++){a[x]=v%3;v/=3;}z.Reset(a);int b=Independent(a,3);if(z.objective!=b)throw new Exception("score");
            for(int x=1;x<=z.n;x++)for(int c=0;c<3;c++)if(a[x]!=c){int old=a[x],d=z.Gain(x,c)-z.Loss(x);a[x]=c;if(b+d!=Independent(a,3))throw new Exception("delta");a[x]=old;trials++;}}
        int hitTrials=0;for(int t=0;t<500;t++){z.Reset(z.seedCol);for(int i=0;i<4;i++){int x=1+z.R(z.n);if(z.col[x]>=0)z.Del(x);}
            for(int x=1;x<=z.n;x++)if(z.col[x]<0)for(int c=0;c<3;c++){
                z.ejKey=long.MaxValue;z.Insertions(x,c,4);int ideal=100;for(int m=0;m<(1<<z.sz[c]);m++){var a=(int[])z.col.Clone();a[x]=c;int bits=0;for(int j=0;j<z.sz[c];j++)if((m&(1<<j))!=0){a[z.mem[c][j]]=-1;bits++;}if(Independent(a,3)==0)ideal=Math.Min(ideal,bits);}
                if(z.ejCount!=ideal)throw new Exception("hit cardinality");hitTrials++;}}
        var bad=new Repair(new int[][]{new int[]{1,2}},2);bad.quiet=true;bad.Start();if(bad.best!=1)throw new Exception("1+3=2+2");
        bool rejected=false;try{new Repair(new int[][]{new int[]{1,2,3}},3);}catch(ArgumentException){rejected=true;}if(!rejected)throw new Exception("bad seed");
        Console.WriteLine("PASS exhaustive complete 3-colorings n=8: 6561; one-move deltas={0}; minimum eviction vs brute subset={1}; diagonal collision and invalid seed",trials,hitTrials);
    }
    static int Main(string[] a){CultureInfo.DefaultThreadCurrentCulture=CultureInfo.InvariantCulture;try{if(a.Length==1&&a[0]=="--selftest"){Self();return 0;}if(a.Length!=6 && !(a.Length==7 && a[6]=="--reflect"))throw new ArgumentException("Repair INPUT MODE SEED STEP_CAP WALL_SECONDS OUT_PREFIX [--reflect] | --selftest");var groups=Load(a[0]);bool reflect=(a.Length==7);if(reflect){int top=1+groups.Sum(g=>g.Length);groups=groups.Select(g=>g.Select(x=>top-x).OrderBy(x=>x).ToArray()).ToArray();}Console.WriteLine("reflect_81_or_seed={0}",reflect);var r=new Repair(groups,uint.Parse(a[2]));r.Run(a[0],a[1],int.Parse(a[3]),int.Parse(a[4]),a[5]);return 0;}catch(Exception e){Console.Error.WriteLine(e);return 2;}}
}
