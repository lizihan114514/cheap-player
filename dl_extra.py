import urllib.request, ssl, socket, json, time, os
socket.setdefaulttimeout(30)
ctx=ssl.create_default_context();ctx.check_hostname=False;ctx.verify_mode=ssl.CERT_NONE
H={'User-Agent':'Mozilla/5.0','Referer':'https://music.163.com','Content-Type':'application/x-www-form-urlencoded'}
def post(u,d):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u,data=d.encode(),headers=H),timeout=30,context=ctx).read())
def dl(u,p):
    d=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0','Referer':'https://music.163.com'}),timeout=40,context=ctx).read()
    open(p,'wb').write(d); return len(d)

# (序号, 显示名, songId)
LIST=[
(1,"ナイト・オブ・ナイツ",562675972),
(2,"カゲロウ",27746534),
(3,"色は匂へど 散りぬるを (Full Version)",869450),
(4,"Help me, ERINNNNNN!!",2151848949),
(5,"三妖精SAY YA!!!",1365872552),
(6,"チルノのパーフェクトさんすう教室",751472),
(7,"メイドノココロハ アヤツリドール",1306507269),
(8,"チルノのパーフェクトさんすう学園",2698278768),
(9,"タイムパラドックス",1365873163),
(10,"花月夜",28928723),
(11,"孤独月",32235280),
(13,"華鳥風月",869119),
(15,"東方言えるかな",2641786744),
(16,"世界は可愛く出来ている",2075565711),
(17,"神々が恋した幻想郷",22636640),
(18,"砕月",22765993),
(19,"Zillion Lights",833011),
(20,"Thank you for dears.",737955),
(21,"冷吟閑酔",22765922),
(22,"魔理沙は大変なものを盗んでいきました",752043),
(23,"フラワリングナイト",510177),
(24,"物凄い狂っとるフランちゃんが物凄いうた",26454907),
(25,"Bad Apple!!",687506),
]
OUT="assets/bgm2"
ok=[];fail=[]
for n,name,sid in LIST:
    p=f"{OUT}/ex_{n:02d}.mp3"
    if os.path.exists(p) and os.path.getsize(p)>200000:
        print(f"{n:02d} 已存在 {name}",flush=True); ok.append(n); continue
    try:
        r=post("https://music.163.com/api/song/enhance/player/url",f"ids=[{sid}]&br=128000")
        u=r['data'][0].get('url')
        if not u:
            print(f"{n:02d} 无直链 {name}",flush=True); fail.append((n,name,'nodl')); continue
        sz=dl(u,p)
        print(f"{n:02d} ok {sz//1024}KB {name}",flush=True); ok.append(n)
    except Exception as e:
        print(f"{n:02d} 失败 {name} {e}",flush=True); fail.append((n,name,str(e)[:40]))
    time.sleep(0.2)
print(f"\n完成 {len(ok)} 首，失败: {fail}",flush=True)
