import os, re, json, difflib, glob

def norm(s):
    s=s.lower()
    s=re.sub(r'\.(mp3|flac|m4a|ncm|wav)$','',s)
    s=re.sub(r'[\(（\[【].*?[\)）\]】]','',s)
    s=re.sub(r'[\s・~～\-_!/\\.,:;，。？！?\'"“”]','',s)
    return s.strip()

# 本地文件
files=[]
for base in ['/sdcard/Download/netease','/sdcard/Music','/sdcard/Download/Music']:
    if not os.path.isdir(base): continue
    for root,dirs,fs in os.walk(base):
        for f in fs:
            ext=os.path.splitext(f)[1].lower()
            if ext in ('.mp3','.flac','.m4a','.wav','.ncm'):
                files.append(os.path.join(root,f))
print("本地音频文件:",len(files))

# 建立索引：去掉扩展名后的完整文件名（含歌手）
idx=[]
for p in files:
    b=os.path.splitext(os.path.basename(p))[0]
    # 文件名形如 "歌手 - 歌名"
    parts=b.split(' - ',1)
    title=parts[1] if len(parts)>1 else b
    artist=parts[0] if len(parts)>1 else ''
    idx.append({'path':p,'base':b,'title':title,'artist':artist,'n':norm(title),'nb':norm(b)})

# 目标曲目
targets=[l.strip().split('|',1) for l in open('songs_raw.txt') if l.strip()]
# 已有(66首)曲名，用于去重
html=open('assets/index.html').read()
existing=re.findall(r'\["([^"\\]+)","', html)
exn=[norm(e) for e in existing]
def is_dup(t):
    x=norm(t)
    for e in exn:
        if not e: continue
        if x==e or (len(x)>3 and (x in e or e in x)): return True
        if difflib.SequenceMatcher(None,x,e).ratio()>0.86: return True
    return False

res={'local':[], 'need':[]}
for title,artist in targets:
    if is_dup(title):
        continue
    tn=norm(title)
    best=None;bs=0
    for it in idx:
        sc=0
        if tn==it['n']: sc=1.0
        elif len(tn)>2 and (tn in it['nb']): sc=0.95
        elif it['n'] and it['n'] in tn and len(it['n'])>4: sc=0.85
        else:
            r=difflib.SequenceMatcher(None,tn,it['n']).ratio()
            if r>0.82: sc=r*0.9
        if sc>bs: bs=sc;best=it
    if best and bs>=0.85:
        res['local'].append({'t':title,'a':artist,'path':best['path'],'score':round(bs,2),
                             'match':os.path.basename(best['path'])})
    else:
        res['need'].append({'t':title,'a':artist})

print(f"\n本地命中: {len(res['local'])} 首")
for r in res['local']:
    print(f"  ✓ {r['t']}  <=  {r['match'][:70]}")
print(f"\n需在线下载: {len(res['need'])} 首")
for r in res['need']:
    print(f"  · {r['t']} | {r['a']}")
json.dump(res,open('local_match.json','w'),ensure_ascii=False,indent=1)
