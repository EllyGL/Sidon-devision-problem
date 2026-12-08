using System;
using System.IO;
using System.Diagnostics;
using System.Security.Cryptography;
// Canonically sort masks (numeric high bits, then low bits); compare entry by entry.
class Compare
{
    struct R:IComparable<R>
    {
        public ulong l;
        public uint h;
        public int CompareTo(R b)
        {
            int t=h.CompareTo(b.h);
            return t!=0?t:l.CompareTo(b.l);
        }
    }
    static R[] get(string f)
    {
        using(var b=new BinaryReader(new BufferedStream(File.OpenRead(f),1<<20)))
        {
            var x=new R[b.BaseStream.Length/12];
            for(int i=0;i<x.Length;i++)
            {
                x[i].l=b.ReadUInt64();
                x[i].h=b.ReadUInt32();
            }
            Array.Sort(x);
            return x;
        }
    }
    static void Main(string[] a)
    {
        var s=Stopwatch.StartNew();
        var x=get(a[0]);
        var y=get(a[1]);
        if(x.Length!=y.Length)throw new Exception();
        using(var sha=SHA256.Create())using(var c=new CryptoStream(Stream.Null,sha,CryptoStreamMode.Write))using(var w=new BinaryWriter(new BufferedStream(c,1<<20)))
        {
            for(int i=0;i<x.Length;i++)
            {
                if(x[i].CompareTo(y[i])!=0 || (i>0&&x[i].CompareTo(x[i-1])<=0))throw new Exception();
                w.Write(x[i].l);
                w.Write(x[i].h);
            }
            w.Flush();
            c.FlushFinalBlock();
            Console.WriteLine("catalog_match size={0} sorted_sha256={1} seconds={2:f3}",x.Length,BitConverter.ToString(sha.Hash).Replace("-","").ToLower(),s.Elapsed.TotalSeconds);
        }
    }
}
