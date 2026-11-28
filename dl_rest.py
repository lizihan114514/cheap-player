import urllib.request, ssl, socket, json, urllib.parse, time, os, re
socket.setdefaulttimeout(30)
ctx=ssl.create_default_context();ctx.check_hostname=False;ctx.verify_mode=ssl.CERT_NONE
H={'User-Agent':'Mozilla/5.0','Referer':'https://music.163.com','Content-Type':'application/x-www-form-urlencoded'}
def jget(u): return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30,context=ctx).read())
def jpost(u,d): return json.loads(urllib.request.urlopen(urllib.request.Request(u,data=d.encode(),headers=H),timeout=30,context=ctx).read())
def dl(u,p):
    d=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0','Referer':'https://music.163.com'}),timeout=60,context=ctx).read()
    open(p,'wb').write(d); return len(d)
NEED=[
("Comfortably Numb","Pink Floyd"),("Bohemian Rhapsody","Queen"),("Fire","Gavin DeGraw"),
("パステルレイン","三月のパンタシア"),("ネオン色のまち feat. Mai","REO"),("Starless","King Crimson"),
("Wish You Were Here","Pink Floyd"),("感情の摩天楼 ～ Cosmic Mind","上海アリス幻樂団"),
("Tom's Diner","Suzanne Vega"),("Watch Out Now","The Beatnuts"),("ハテ","rN"),
("andata (Electric Youth Remix)","坂本龍一"),("Home Again","Park Lane"),("桜华月想","源屋"),
("MARENOL","LeaF"),("The Best Of Me","Dion Timmer"),("Oblivion: PHIN","Daily天利"),
]
def norm(s):
    s=s.lower(); s=re.sub(r'[\(（\[【].*?[\)）\]】]','',s)
    return re.sub(r'[\s・~～\-_!/\\.,:;，。？！?\'"]','',s).strip()
def search(q):
    for i in range(3):
        try:
            d=jget("https://music.163.com/api/search/get/web?s="+urllib.parse.quote(q)+"&type=1&limit=8&offset=0")
            s=d.get('result',{}).get('songs',[]) or []
            if s: return s
        except Exception: pass
        time.sleep(1.0)
    return []
mapping=json.load(open('map_local.json')); n=len(mapping)
for title,artist in NEED:
    songs=search(title+" "+artist) or search(title)
    cand=[]
    for s in songs:
        art=",".join(a['name'] for a in s.get('artists',[]))
        sc=0
        if norm(s['name'])==norm(title): sc+=20
        elif norm(title) in norm(s['name']): sc+=8
        if norm(artist) and norm(artist) in norm(art): sc+=15
        sc-=abs(len(s['name'])-len(title))*0.4
        cand.append((sc,s,art))
    cand.sort(key=lambda x:-x[0])
    ok=False
    for sc,s,art in cand[:4]:
        try:
            r=jpost("https://music.163.com/api/song/enhance/player/url",f"ids=[{s['id']}]&br=128000")
            u=r['data'][0].get('url')
            if not u: continue
            n+=1; p=f"assets/bgm3/n_{n:02d}.mp3"; sz=dl(u,p)
            mapping.append({'idx':n,'t':title,'a':artist,'file':os.path.basename(p),'src':'net'})
            print(f"{n:02d} ok {sz//1024}KB  {title} <= {s['name']}|{art}",flush=True); ok=True; break
        except Exception as e:
            print(f"    fail {s['name']}: {e}",flush=True)
    if not ok: print(f"!! 未拿下 {title} | {artist}",flush=True)
    json.dump(mapping,open('map_local.json','w'),ensure_ascii=False,indent=1)
    time.sleep(2.0)
print("done",flush=True)
