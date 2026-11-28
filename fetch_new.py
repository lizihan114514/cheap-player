import urllib.request, ssl, socket, json, urllib.parse, time, os, re, difflib, sys
socket.setdefaulttimeout(25)
ctx=ssl.create_default_context();ctx.check_hostname=False;ctx.verify_mode=ssl.CERT_NONE
H={'User-Agent':'Mozilla/5.0','Referer':'https://music.163.com','Content-Type':'application/x-www-form-urlencoded'}
def jget(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=25,context=ctx).read())
def jpost(u,d):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u,data=d.encode(),headers=H),timeout=25,context=ctx).read())

# 已有曲名（去重用）
html=open('assets/index.html').read()
existing=re.findall(r'\["([^"\\]+)","', html)
def norm(s):
    s=s.lower()
    s=re.sub(r'[\(（\[【].*?[\)）\]】]','',s)
    s=re.sub(r'[\s・~～\-_!/\\.,:;，。？！?]','',s)
    return s.strip()
ex_norm=[norm(e) for e in existing]

def similar(a,b):
    return difflib.SequenceMatcher(None,a,b).ratio()

def is_dup(title):
    t=norm(title)
    for e in ex_norm:
        if not e: continue
        if t==e or (len(t)>3 and (t in e or e in t)): return True
        if similar(t,e)>0.86: return True
    return False

lines=[l.strip() for l in open('songs_raw.txt') if l.strip()]
todo=[]
for l in lines:
    t,a=l.split('|',1)
    if is_dup(t):
        print(f"[跳过] {t}",flush=True)
    else:
        todo.append((t,a))
print(f"\n待处理 {len(todo)} 首\n",flush=True)

def search(q, retry=3):
    for i in range(retry):
        try:
            d=jget("https://music.163.com/api/search/get/web?s="+urllib.parse.quote(q)+"&type=1&limit=8&offset=0")
            s=d.get('result',{}).get('songs',[]) or []
            if s: return s
        except Exception: pass
        time.sleep(1.2)
    return []

result=[]
for idx,(title,artist) in enumerate(todo,1):
    songs=search(title+" "+artist.split('/')[0]) or search(title)
    best=None;bestscore=-1
    for s in songs:
        art=",".join(a['name'] for a in s.get('artists',[]))
        sc=0
        if norm(s['name'])==norm(title): sc+=20
        elif norm(title) in norm(s['name']): sc+=8
        if norm(artist.split('/')[0]) and (norm(artist.split('/')[0]) in norm(art)): sc+=15
        for part in artist.replace('/',',').split(','):
            if norm(part) and norm(part) in norm(art): sc+=6
        sc-=abs(len(s['name'])-len(title))*0.5
        if sc>bestscore: bestscore=sc;best=(s,art,sc)
    if not best:
        print(f"[未找到] {title}",flush=True); result.append({"t":title,"a":artist,"ok":False}); continue
    s,art,sc=best
    result.append({"t":title,"a":artist,"id":s['id'],"mname":s['name'],"martist":art,"score":sc,"ok":True})
    print(f"  {idx:2d} {title}  ->  {s['name']} | {art} | score={sc:.0f}",flush=True)
    time.sleep(0.4)

json.dump(result,open('new_candidates.json','w'),ensure_ascii=False,indent=1)
print("\n候选已保存")
