import urllib.request, ssl, socket, json, urllib.parse, time, os, re
socket.setdefaulttimeout(30)
ctx=ssl.create_default_context();ctx.check_hostname=False;ctx.verify_mode=ssl.CERT_NONE
H={'User-Agent':'Mozilla/5.0','Referer':'https://music.163.com','Content-Type':'application/x-www-form-urlencoded'}
def post(u,d): return json.loads(urllib.request.urlopen(urllib.request.Request(u,data=d.encode(),headers=H),timeout=30,context=ctx).read())
def dl(u,p):
    d=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0','Referer':'https://music.163.com'}),timeout=60,context=ctx).read()
    open(p,'wb').write(d); return len(d)

def cloudsearch(q):
    try:
        r=post("https://music.163.com/api/cloudsearch/pc","s="+urllib.parse.quote(q)+"&type=1&limit=10&offset=0")
        return r.get('result',{}).get('songs',[]) or []
    except Exception: return []

JOBS=[
 ("パステルレイン",["パステルレイン","三月のパンタシア パステルレイン"]),
 ("Home Again",["Home Again Park Lane","Home Again LaKesha Nugent"]),
 ("桜华月想",["桜华月想","源屋 桜华月想"]),
 ("MARENOL",["MARENOL","LeaF MARENOL"]),
 ("The Best Of Me",["The Best Of Me Dion Timmer"]),
 ("Oblivion: PHIN",["Oblivion PHIN","Daily天利 Oblivion"]),
 ("Fire",["Fire Gavin DeGraw"]),
]
mapping=json.load(open('map_local.json'))
n=max(x['idx'] for x in mapping)
for title,queries in JOBS:
    got=False
    for q in queries:
        songs=cloudsearch(q)
        for s in songs[:6]:
            art=",".join(a['name'] for a in s.get('ar',s.get('artists',[])))
            try:
                r=post("https://music.163.com/api/song/enhance/player/url",f"ids=[{s['id']}]&br=128000")
                u=r['data'][0].get('url')
                if not u: continue
                n+=1; p=f"assets/bgm3/n_{n:02d}.mp3"; sz=dl(u,p)
                mapping.append({'idx':n,'t':title,'a':art,'file':os.path.basename(p),'src':'net'})
                print(f"{n:02d} ✓ {title} <= {s['name']} | {art} | {sz//1024}KB",flush=True)
                got=True; break
            except Exception as e:
                pass
            time.sleep(0.4)
        if got: break
        time.sleep(0.6)
    if not got: print(f"!! 仍缺 {title}",flush=True)
    json.dump(mapping,open('map_local.json','w'),ensure_ascii=False,indent=1)
    time.sleep(1.0)
print("done",flush=True)
