import urllib.request, ssl, socket, json, time, os
socket.setdefaulttimeout(30)
ctx=ssl.create_default_context();ctx.check_hostname=False;ctx.verify_mode=ssl.CERT_NONE
H={'User-Agent':'Mozilla/5.0','Referer':'https://music.163.com','Content-Type':'application/x-www-form-urlencoded'}
def post(u,d): return json.loads(urllib.request.urlopen(urllib.request.Request(u,data=d.encode(),headers=H),timeout=30,context=ctx).read())
def dl(u,p):
    d=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0','Referer':'https://music.163.com'}),timeout=40,context=ctx).read()
    open(p,'wb').write(d); return len(d)
FIX=[(3,"色は匂へど 散りぬるを (Full Version)",1444168632),
     (5,"三妖精SAY YA!!!",2641784936),
     (6,"チルノのパーフェクトさんすう教室",749768),
     (7,"メイドノココロハ アヤツリドール",2102011632),
     (9,"タイムパラドックス",2685882285),
     (10,"花月夜",2124320302),
     (22,"魔理沙は大変なものを盗んでいきました",749724)]
for n,name,sid in FIX:
    p=f"assets/bgm2/ex_{n:02d}.mp3"
    try:
        r=post("https://music.163.com/api/song/enhance/player/url",f"ids=[{sid}]&br=128000")
        u=r['data'][0].get('url')
        if not u: print(f"{n:02d} 仍无直链 {name}",flush=True); continue
        sz=dl(u,p); print(f"{n:02d} ok {sz//1024}KB {name}",flush=True)
    except Exception as e: print(f"{n:02d} ERR {name} {e}",flush=True)
    time.sleep(0.2)
