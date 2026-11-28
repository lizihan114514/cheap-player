import struct, base64, os, sys
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
CORE_KEY=bytes.fromhex('687A4852416D736F356B496E62617857')
META_KEY=bytes.fromhex('2331346C6A6B5F215C5D2630553C2728')

def dump(src,dst):
    f=open(src,'rb')
    if f.read(8)!=b'CTENFDAM': raise ValueError('not ncm')
    f.seek(2,1)
    kl=struct.unpack('<I',f.read(4))[0]
    kd=bytearray(f.read(kl))
    for i in range(len(kd)): kd[i]^=0x64
    key=AES.new(CORE_KEY,AES.MODE_ECB).decrypt(bytes(kd))
    key=unpad(key,16)[17:]
    ml=struct.unpack('<I',f.read(4))[0]
    md=bytearray(f.read(ml))
    for i in range(len(md)): md[i]^=0x63
    # 音频偏移候选
    for skip in (5,4,9,2):
        f.seek(0)
        f.read(8); f.seek(2,1)
        kl2=struct.unpack('<I',f.read(4))[0]; f.read(kl2)
        ml2=struct.unpack('<I',f.read(4))[0]; f.read(ml2)
        f.seek(skip,1)
        cl=struct.unpack('<I',f.read(4))[0]
        if cl<0 or cl>20*1024*1024: continue
        f.read(cl)
        start=f.tell()
        data=bytearray(f.read())
        box=list(range(256)); j=0; n=len(key)
        for i in range(256):
            j=(j+box[i]+key[i%n])&0xff
            box[i],box[j]=box[j],box[i]
        j=0;k=0
        for i in range(len(data)):
            k=(k+1)&0xff
            j=(j+box[k])&0xff
            box[k],box[j]=box[j],box[k]
            data[i]^=box[(box[k]+box[j])&0xff]
        if data[:3]==b'ID3' or (len(data)>2 and data[0]==0xFF and (data[1]&0xE0)==0xE0):
            open(dst,'wb').write(data)
            f.close()
            return start,len(data),skip
    f.close()
    raise ValueError('no valid audio offset')

import json
hits=json.load(open('ncm_hit.json'))
n=44
for h in hits:
    n+=1
    out=f"assets/bgm3/n_{n:02d}.mp3"
    try:
        s,sz,skip=dump(h['p'],out)
        print(f"{n:02d} ✓ {h['t']}  audio@{s} size={sz//1024}KB skip={skip}")
    except Exception as e:
        print(f"{n:02d} ✗ {h['t']}  {e}")
