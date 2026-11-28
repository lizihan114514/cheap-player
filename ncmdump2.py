import struct, json, os
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad
CORE_KEY=bytes.fromhex('687A4852416D736F356B496E62617857')

def dump(src,dst):
    raw=open(src,'rb').read()
    if raw[:8]!=b'CTENFDAM': raise ValueError('not ncm')
    pos=10
    kl=struct.unpack('<I',raw[pos:pos+4])[0]; pos+=4
    kd=bytearray(raw[pos:pos+kl]); pos+=kl
    for i in range(len(kd)): kd[i]^=0x64
    dec=AES.new(CORE_KEY,AES.MODE_ECB).decrypt(bytes(kd))
    key=unpad(dec,16)[17:]
    ml=struct.unpack('<I',raw[pos:pos+4])[0]; pos+=4
    pos+=ml
    img_len=struct.unpack('<I',raw[pos+5:pos+9])[0]
    audio_off=pos+5+4+img_len
    data=bytearray(raw[audio_off:])
    n=len(key)
    box=list(range(256))
    last=0; ko=0
    for i in range(256):
        si=(last+key[ko]+box[i])&0xff
        box[i],box[si]=box[si],box[i]
        ko+=1
        if ko>=n: ko=0
        last=(last+key[ko]+box[i])&0xff
    for i in range(len(data)):
        j=(i+1)&0xff
        data[i]^=box[(box[j]+box[(box[j]+j)&0xff])&0xff]
    open(dst,'wb').write(data)
    return len(data)

hits=json.load(open('ncm_hit.json'))
mapping=json.load(open('map_local.json'))
n=max(m['idx'] for m in mapping)
for h in hits:
    if h['t']=='Fire': continue
    n+=1
    out=f"assets/bgm3/n_{n:02d}.mp3"
    try:
        sz=dump(h['p'],out)
        with open(out,'rb') as g: head=g.read(4)
        ok = head[:3]==b'ID3' or (head[0]==0xFF and (head[1]&0xE0)==0xE0)
        print(f"{n:02d} {'✓' if ok else '✗'} {h['t']}  {sz//1024}KB head={head.hex()}")
        if ok:
            mapping.append({'idx':n,'t':h['t'],'a':h['a'],'file':os.path.basename(out),'src':'ncm'})
    except Exception as e:
        print(f"{n:02d} ✗ {h['t']} {e}")
json.dump(mapping,open('map_local.json','w'),ensure_ascii=False,indent=1)
