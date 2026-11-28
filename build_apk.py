import zipfile, zlib, struct, os, sys, time

BASE = "/root/workspace/music-apk/build/base.apk"
OUT  = "/root/workspace/music-apk/build/app.unsigned.apk"
DEX  = "/root/workspace/music-apk/build/classes.dex"
ASSETS = "/root/workspace/music-apk/assets"

def dos_time(dt):
    t = (dt[3]<<11) | (dt[4]<<5) | (dt[5]//2)
    d = ((dt[0]-1980)<<9) | (dt[1]<<5) | dt[2]
    return t, d

class W:
    def __init__(self, path):
        self.f = open(path, 'wb')
        self.cd = []
    def add(self, name, data, compress, align=0):
        n = name.encode('utf-8')
        if compress:
            c = zlib.compressobj(6, zlib.DEFLATED, -15)
            cdata = c.compress(data) + c.flush()
            method = 8
        else:
            cdata = data; method = 0
        gz = zlib.crc32(data) & 0xffffffff
        off = self.f.tell()
        extra = b''
        if align > 1:
            base = off + 30 + len(n)
            r = (align - (base % align)) % align
            if r == 0:
                extra = b''
            else:
                # 合法的 extra field：ID(2) + size(2) + data(size)
                # 总长 = r + 4 (r in 1..3)，既能对齐又是合法结构
                extra = struct.pack('<HH', 0xd935, r) + b'\x00' * r
        t, d = dos_time(time.localtime())
        hdr = struct.pack('<IHHHHHIIIHH', 0x04034b50, 20, 0, method, t, d,
                          gz, len(cdata), len(data), len(n), len(extra))
        self.f.write(hdr); self.f.write(n); self.f.write(extra); self.f.write(cdata)
        dataoff = self.f.tell() - len(cdata)
        assert dataoff % max(align,1) == 0, f"未对齐 {name} @ {dataoff}"
        self.cd.append((name, n, method, t, d, gz, len(cdata), len(data), off, extra))
    def close(self):
        cdoff = self.f.tell()
        for name, n, method, t, d, gz, cs, us, off, extra in self.cd:
            self.f.write(struct.pack('<IHHHHHHIIIHHHHHII', 0x02014b50, 20, 20, 0, method, t, d,
                                     gz, cs, us, len(n), len(extra), 0, 0, 0, 0, off))
            self.f.write(n); self.f.write(extra)
        cdsize = self.f.tell() - cdoff
        self.f.write(struct.pack('<IHHHHIIH', 0x06054b50, 0, 0, len(self.cd), len(self.cd),
                                 cdsize, cdoff, 0))
        self.f.close()

w = W(OUT)
base = zipfile.ZipFile(BASE)
order = ['resources.arsc', 'AndroidManifest.xml']
done = set()

# 1) resources.arsc 必须第一个且不压缩，保证 4 字节对齐
for nm in order:
    if nm in base.namelist():
        w.add(nm, base.read(nm), False, align=4); done.add(nm)

# 2) classes.dex
w.add('classes.dex', open(DEX,'rb').read(), False, align=4)
done.add('classes.dex')

# 3) 其余 base 条目（res/**）
for info in base.infolist():
    if info.filename in done or info.is_dir():
        continue
    w.add(info.filename, base.read(info.filename), True, align=4)
    done.add(info.filename)
base.close()

# 4) assets
for root, dirs, files in os.walk(ASSETS):
    for fn in sorted(files):
        full = os.path.join(root, fn)
        rel = 'assets/' + os.path.relpath(full, ASSETS).replace(os.sep, '/')
        ext = os.path.splitext(fn)[1].lower()
        data = open(full,'rb').read()
        w.add(rel, data, ext not in ('.mp3','.ogg','.wav','.flac','.m4a'), align=4)

w.close()
print("未签名 APK 已生成:", OUT, os.path.getsize(OUT)//1024//1024, "MB")
