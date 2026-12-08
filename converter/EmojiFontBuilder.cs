// EmojiFontBuilder: turns a downloaded emoji image package into a color emoji
// font (CBDT/CBLC bitmaps, the format Noto Color Emoji uses).
//
// It is run by the installer on the user's PC, so the installer itself does
// not have to contain any emoji artwork. Inputs:
//   archive   the official image package (.tgz from npm or .zip from GitHub)
//   manifest  which image file belongs to which glyph, and the bitmap sizes
//   template  the font without bitmaps (cmap, ligatures, metrics, names)
//   output    path of the finished .ttf
//
// Plain C# 5 / .NET Framework 4.5, compiled with the csc.exe that ships with
// Windows. No network access, no registry access: it only reads the three
// input files and writes the output file.

using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Threading.Tasks;

static class EmojiFontBuilder
{
    static int Main(string[] args)
    {
        if (args.Length != 4)
        {
            Console.Error.WriteLine("usage: EmojiFontBuilder <archive.tgz|.zip> <manifest.txt> <template.ttf> <out.ttf>");
            return 2;
        }
        try
        {
            Run(args[0], args[1], args[2], args[3]);
            return 0;
        }
        catch (Exception e)
        {
            Console.Error.WriteLine(e.ToString());
            return 1;
        }
    }

    // ------------------------------------------------------------------ manifest

    class Manifest
    {
        public int[] Strikes;
        public int Upem, Ascent, Descent, RefPpem, RefDescentPx;
        public List<int> Gids = new List<int>();
        public List<string> Members = new List<string>();
    }

    static Manifest ReadManifest(string path)
    {
        var m = new Manifest();
        foreach (var raw in File.ReadAllLines(path, Encoding.UTF8))
        {
            var line = raw.Trim();
            if (line.Length == 0 || line.StartsWith("#")) continue;
            var parts = line.Split('\t');
            if (parts[0] == "strikes")
            {
                var s = parts[1].Split(' ');
                m.Strikes = new int[s.Length];
                for (int i = 0; i < s.Length; i++) m.Strikes[i] = int.Parse(s[i]);
            }
            else if (parts[0] == "metrics")
            {
                var s = parts[1].Split(' ');
                m.Upem = int.Parse(s[0]); m.Ascent = int.Parse(s[1]); m.Descent = int.Parse(s[2]);
                m.RefPpem = int.Parse(s[3]); m.RefDescentPx = int.Parse(s[4]);
            }
            else
            {
                m.Gids.Add(int.Parse(parts[0]));
                m.Members.Add(parts[1]);
            }
        }
        if (m.Strikes == null || m.Upem == 0) throw new Exception("manifest incomplete");
        return m;
    }

    // ------------------------------------------------------------------ archives

    static Dictionary<string, byte[]> ReadArchive(string path, HashSet<string> want)
    {
        if (path.EndsWith(".zip", StringComparison.OrdinalIgnoreCase))
        {
            var res = new Dictionary<string, byte[]>();
            using (var zip = ZipFile.OpenRead(path))
                foreach (var e in zip.Entries)
                    if (want.Contains(e.FullName))
                        using (var s = e.Open())
                            res[e.FullName] = ReadBytes(s, e.Length);
            return res;
        }
        return ReadTgz(path, want);
    }

    static Dictionary<string, byte[]> ReadTgz(string path, HashSet<string> want)
    {
        var res = new Dictionary<string, byte[]>();
        using (var fs = File.OpenRead(path))
        using (var gz = new GZipStream(fs, CompressionMode.Decompress))
        using (var bs = new BufferedStream(gz, 1 << 20))
        {
            var hdr = new byte[512];
            string longName = null;
            while (ReadFull(bs, hdr))
            {
                bool empty = true;
                for (int i = 0; i < 512; i++) if (hdr[i] != 0) { empty = false; break; }
                if (empty) break;

                string name = CStr(hdr, 0, 100);
                string prefix = CStr(hdr, 345, 155);
                if (prefix.Length > 0) name = prefix + "/" + name;
                if (longName != null) { name = longName; longName = null; }
                string sizeStr = CStr(hdr, 124, 12).Trim();
                long size = sizeStr.Length == 0 ? 0 : Convert.ToInt64(sizeStr, 8);
                long padded = (size + 511) / 512 * 512;
                char type = (char)hdr[156];

                if (type == 'L')                      // GNU long file name
                {
                    longName = Encoding.UTF8.GetString(ReadBytes(bs, size)).TrimEnd('\0');
                    Skip(bs, padded - size);
                }
                else if ((type == '0' || type == '\0') && want.Contains(name))
                {
                    res[name] = ReadBytes(bs, size);
                    Skip(bs, padded - size);
                }
                else Skip(bs, padded);
            }
        }
        return res;
    }

    static string CStr(byte[] b, int off, int len)
    {
        int end = off;
        while (end < off + len && b[end] != 0) end++;
        return Encoding.UTF8.GetString(b, off, end - off);
    }

    static bool ReadFull(Stream s, byte[] buf)
    {
        int got = 0;
        while (got < buf.Length)
        {
            int n = s.Read(buf, got, buf.Length - got);
            if (n <= 0) return false;
            got += n;
        }
        return true;
    }

    static byte[] ReadBytes(Stream s, long size)
    {
        var buf = new byte[size];
        if (!ReadFull(s, buf)) throw new EndOfStreamException();
        return buf;
    }

    static void Skip(Stream s, long n)
    {
        var buf = new byte[65536];
        while (n > 0)
        {
            int r = s.Read(buf, 0, (int)Math.Min(buf.Length, n));
            if (r <= 0) throw new EndOfStreamException();
            n -= r;
        }
    }

    // ------------------------------------------------------------------ images

    // Scale an emoji image to size x size (aspect kept, centered), high quality.
    static byte[] Scale(Bitmap src, int size)
    {
        using (var dst = new Bitmap(size, size, PixelFormat.Format32bppArgb))
        {
            using (var g = Graphics.FromImage(dst))
            using (var attr = new ImageAttributes())
            {
                g.Clear(Color.Transparent);
                g.CompositingMode = CompositingMode.SourceCopy;
                g.CompositingQuality = CompositingQuality.HighQuality;
                g.InterpolationMode = InterpolationMode.HighQualityBicubic;
                g.PixelOffsetMode = PixelOffsetMode.HighQuality;
                attr.SetWrapMode(WrapMode.TileFlipXY);     // no dark fringe at the edges
                double f = (double)size / Math.Max(src.Width, src.Height);
                int w = Math.Max(1, (int)Math.Round(src.Width * f));
                int h = Math.Max(1, (int)Math.Round(src.Height * f));
                g.DrawImage(src, new Rectangle((size - w) / 2, (size - h) / 2, w, h),
                            0, 0, src.Width, src.Height, GraphicsUnit.Pixel, attr);
            }
            return EncodePng(dst);
        }
    }

    // Small PNG encoder (RGBA, adaptive row filters, best deflate level).
    // Much smaller files than GDI+'s own PNG encoder.
    static byte[] EncodePng(Bitmap bmp)
    {
        int w = bmp.Width, h = bmp.Height, stride = w * 4;
        var bgra = new byte[stride * h];
        var bd = bmp.LockBits(new Rectangle(0, 0, w, h), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
        for (int y = 0; y < h; y++)
            System.Runtime.InteropServices.Marshal.Copy(bd.Scan0 + y * bd.Stride, bgra, y * stride, stride);
        bmp.UnlockBits(bd);

        var raw = new byte[stride * h];                  // BGRA -> RGBA, clear hidden colour
        for (int i = 0; i < raw.Length; i += 4)
        {
            if (bgra[i + 3] == 0) continue;
            raw[i] = bgra[i + 2]; raw[i + 1] = bgra[i + 1]; raw[i + 2] = bgra[i]; raw[i + 3] = bgra[i + 3];
        }

        var filtered = new byte[(stride + 1) * h];
        var prev = new byte[stride];
        var cand = new byte[5][];
        for (int f = 0; f < 5; f++) cand[f] = new byte[stride];
        for (int y = 0; y < h; y++)
        {
            int row = y * stride;
            long best = long.MaxValue; int bestF = 0;
            for (int f = 0; f < 5; f++)
            {
                long sum = 0;
                for (int x = 0; x < stride; x++)
                {
                    int a = x >= 4 ? raw[row + x - 4] : 0, b = prev[x], c = x >= 4 ? prev[x - 4] : 0;
                    int pred = f == 0 ? 0 : f == 1 ? a : f == 2 ? b : f == 3 ? (a + b) >> 1 : Paeth(a, b, c);
                    byte v = (byte)(raw[row + x] - pred);
                    cand[f][x] = v;
                    sum += v < 128 ? v : 256 - v;
                }
                if (sum < best) { best = sum; bestF = f; }
            }
            filtered[y * (stride + 1)] = (byte)bestF;
            Buffer.BlockCopy(cand[bestF], 0, filtered, y * (stride + 1) + 1, stride);
            Buffer.BlockCopy(raw, row, prev, 0, stride);
        }

        var png = new BE();
        png.Bytes(new byte[] { 0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A });
        var ihdr = new BE();
        ihdr.U32((uint)w); ihdr.U32((uint)h);
        ihdr.U8(8); ihdr.U8(6); ihdr.U8(0); ihdr.U8(0); ihdr.U8(0);   // 8-bit RGBA
        Chunk(png, "IHDR", ihdr.ToArray());
        Chunk(png, "IDAT", Zlib(filtered));
        Chunk(png, "IEND", new byte[0]);
        return png.ToArray();
    }

    static int Paeth(int a, int b, int c)
    {
        int p = a + b - c, pa = Math.Abs(p - a), pb = Math.Abs(p - b), pc = Math.Abs(p - c);
        return pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
    }

    static byte[] Zlib(byte[] data)
    {
        using (var ms = new MemoryStream())
        {
            ms.WriteByte(0x78); ms.WriteByte(0xDA);
            using (var d = new DeflateStream(ms, CompressionLevel.Optimal, true)) d.Write(data, 0, data.Length);
            uint a = 1, b = 0;                                 // adler32
            foreach (byte x in data) { a = (a + x) % 65521; b = (b + a) % 65521; }
            uint adler = (b << 16) | a;
            ms.WriteByte((byte)(adler >> 24)); ms.WriteByte((byte)(adler >> 16));
            ms.WriteByte((byte)(adler >> 8)); ms.WriteByte((byte)adler);
            return ms.ToArray();
        }
    }

    static readonly uint[] CrcTable = MakeCrcTable();
    static uint[] MakeCrcTable()
    {
        var t = new uint[256];
        for (uint n = 0; n < 256; n++)
        {
            uint c = n;
            for (int k = 0; k < 8; k++) c = (c & 1) != 0 ? 0xEDB88320 ^ (c >> 1) : c >> 1;
            t[n] = c;
        }
        return t;
    }

    static void Chunk(BE png, string type, byte[] data)
    {
        var t = Encoding.ASCII.GetBytes(type);
        png.U32((uint)data.Length);
        png.Bytes(t);
        png.Bytes(data);
        uint c = 0xFFFFFFFF;
        foreach (byte x in t) c = CrcTable[(c ^ x) & 0xFF] ^ (c >> 8);
        foreach (byte x in data) c = CrcTable[(c ^ x) & 0xFF] ^ (c >> 8);
        png.U32(c ^ 0xFFFFFFFF);
    }

    // ------------------------------------------------------------------ main

    static void Run(string archive, string manifestPath, string templatePath, string outPath)
    {
        var m = ReadManifest(manifestPath);
        int n = m.Gids.Count;
        for (int i = 1; i < n; i++)
            if (m.Gids[i] != m.Gids[i - 1] + 1) throw new Exception("manifest glyph ids must be contiguous");

        Console.WriteLine("Reading " + Path.GetFileName(archive) + " ...");
        var data = ReadArchive(archive, new HashSet<string>(m.Members));
        foreach (var mem in m.Members)
            if (!data.ContainsKey(mem)) throw new Exception("missing in archive: " + mem);

        Console.WriteLine("Scaling " + n + " emojis to " + m.Strikes.Length + " sizes ...");
        var pngs = new byte[n][][];
        Parallel.For(0, n, i =>
        {
            using (var ms = new MemoryStream(data[m.Members[i]]))
            using (var src = new Bitmap(ms))
            {
                var row = new byte[m.Strikes.Length][];
                for (int s = 0; s < m.Strikes.Length; s++) row[s] = Scale(src, m.Strikes[s]);
                pngs[i] = row;
            }
        });
        data = null;

        Console.WriteLine("Writing font ...");
        byte[] cbdt, cblc;
        BuildBitmapTables(m, pngs, out cbdt, out cblc);

        var tables = ReadSfnt(File.ReadAllBytes(templatePath));
        tables["CBDT"] = cbdt;
        tables["CBLC"] = cblc;
        File.WriteAllBytes(outPath, WriteSfnt(tables));
        Console.WriteLine("Done: " + outPath);
    }

    // ------------------------------------------------------------------ CBDT / CBLC

    static void BuildBitmapTables(Manifest m, byte[][][] pngs, out byte[] cbdtOut, out byte[] cblcOut)
    {
        int n = m.Gids.Count, first = m.Gids[0], last = m.Gids[n - 1];
        var cbdt = new BE();
        cbdt.U32(0x00030000);

        var cblc = new BE();
        int numSizes = m.Strikes.Length;
        cblc.U32(0x00030000);
        cblc.U32((uint)numSizes);

        int recordsEnd = 8 + 48 * numSizes;
        int subTableSize = 8 + 4 * (n + 1);
        int arraySize = 8 + subTableSize;          // one index sub-table per size

        for (int s = 0; s < numSizes; s++)
        {
            int ppem = m.Strikes[s];
            int asc = (int)Math.Round((double)m.Ascent * ppem / m.Upem);
            int desc = -(int)Math.Round((double)m.Descent * ppem / m.Upem);
            cblc.U32((uint)(recordsEnd + s * arraySize));    // indexSubTableArrayOffset
            cblc.U32((uint)arraySize);                       // indexTablesSize
            cblc.U32(1);                                     // numberOfIndexSubTables
            cblc.U32(0);                                     // colorRef
            LineMetrics(cblc, asc, desc, ppem);              // hori
            LineMetrics(cblc, asc, desc, ppem);              // vert
            cblc.U16((ushort)first);
            cblc.U16((ushort)last);
            cblc.U8((byte)ppem);
            cblc.U8((byte)ppem);
            cblc.U8(32);                                     // bitDepth
            cblc.U8(1);                                      // flags: horizontal
        }

        for (int s = 0; s < numSizes; s++)
        {
            int ppem = m.Strikes[s];
            int descentPx = (int)Math.Round((double)m.RefDescentPx * ppem / m.RefPpem);
            uint imageDataOffset = (uint)cbdt.Length;
            var offsets = new uint[n + 1];
            for (int i = 0; i < n; i++)
            {
                offsets[i] = (uint)cbdt.Length - imageDataOffset;
                var png = pngs[i][s];
                // format 17: smallGlyphMetrics + data length + PNG
                cbdt.U8((byte)ppem);               // height
                cbdt.U8((byte)ppem);               // width
                cbdt.U8(0);                        // bearingX
                cbdt.U8((byte)(sbyte)(ppem - descentPx)); // bearingY
                cbdt.U8((byte)ppem);               // advance
                cbdt.U32((uint)png.Length);
                cbdt.Bytes(png);
            }
            offsets[n] = (uint)cbdt.Length - imageDataOffset;

            // IndexSubTableArray (one entry) followed by its index sub-table
            cblc.U16((ushort)first);
            cblc.U16((ushort)last);
            cblc.U32(8);                           // additionalOffsetToIndexSubtable
            cblc.U16(1);                           // indexFormat
            cblc.U16(17);                          // imageFormat: small metrics + PNG
            cblc.U32(imageDataOffset);
            foreach (var o in offsets) cblc.U32(o);
        }
        cbdtOut = cbdt.ToArray();
        cblcOut = cblc.ToArray();
    }

    static void LineMetrics(BE w, int asc, int desc, int widthMax)
    {
        w.U8((byte)(sbyte)asc);
        w.U8((byte)(sbyte)desc);
        w.U8((byte)widthMax);
        for (int i = 0; i < 9; i++) w.U8(0);       // caret slope/offset, SBs, padding
    }

    // ------------------------------------------------------------------ sfnt container

    static SortedDictionary<string, byte[]> ReadSfnt(byte[] f)
    {
        var tables = new SortedDictionary<string, byte[]>(StringComparer.Ordinal);
        int num = (f[4] << 8) | f[5];
        for (int i = 0; i < num; i++)
        {
            int p = 12 + 16 * i;
            string tag = Encoding.ASCII.GetString(f, p, 4);
            int off = (int)BE.R32(f, p + 8), len = (int)BE.R32(f, p + 12);
            var t = new byte[len];
            Buffer.BlockCopy(f, off, t, 0, len);
            tables[tag] = t;
        }
        return tables;
    }

    static byte[] WriteSfnt(SortedDictionary<string, byte[]> tables)
    {
        // head.checkSumAdjustment must be 0 while summing
        var head = tables["head"];
        head[8] = head[9] = head[10] = head[11] = 0;

        int num = tables.Count, es = 0;
        while ((1 << (es + 1)) <= num) es++;
        var w = new BE();
        w.U32(0x00010000);
        w.U16((ushort)num);
        w.U16((ushort)((1 << es) * 16));
        w.U16((ushort)es);
        w.U16((ushort)(num * 16 - (1 << es) * 16));

        long offset = 12 + 16 * num;
        int headOffset = 0;
        foreach (var kv in tables)
        {
            w.Bytes(Encoding.ASCII.GetBytes(kv.Key));
            w.U32(Checksum(kv.Value));
            w.U32((uint)offset);
            w.U32((uint)kv.Value.Length);
            if (kv.Key == "head") headOffset = (int)offset;
            offset += (kv.Value.Length + 3) & ~3;
        }
        foreach (var kv in tables)
        {
            w.Bytes(kv.Value);
            for (int pad = kv.Value.Length; (pad & 3) != 0; pad++) w.U8(0);
        }
        var font = w.ToArray();
        uint adj = unchecked(0xB1B0AFBA - Checksum(font));
        font[headOffset + 8] = (byte)(adj >> 24);
        font[headOffset + 9] = (byte)(adj >> 16);
        font[headOffset + 10] = (byte)(adj >> 8);
        font[headOffset + 11] = (byte)adj;
        return font;
    }

    static uint Checksum(byte[] d)
    {
        uint sum = 0;
        for (int i = 0; i < d.Length; i += 4)
        {
            uint v = 0;
            for (int j = 0; j < 4; j++) v = (v << 8) | (i + j < d.Length ? d[i + j] : (uint)0);
            sum = unchecked(sum + v);
        }
        return sum;
    }

    // big-endian writer
    class BE
    {
        readonly MemoryStream ms = new MemoryStream();
        public long Length { get { return ms.Length; } }
        public void U8(byte v) { ms.WriteByte(v); }
        public void U16(ushort v) { ms.WriteByte((byte)(v >> 8)); ms.WriteByte((byte)v); }
        public void U32(uint v) { U16((ushort)(v >> 16)); U16((ushort)v); }
        public void Bytes(byte[] b) { ms.Write(b, 0, b.Length); }
        public byte[] ToArray() { return ms.ToArray(); }
        public static uint R32(byte[] b, int p)
        {
            return ((uint)b[p] << 24) | ((uint)b[p + 1] << 16) | ((uint)b[p + 2] << 8) | b[p + 3];
        }
    }
}
