import urllib.request, ssl, socket, json, urllib.parse, time
socket.setdefaulttimeout(20)
ctx=ssl.create_default_context();ctx.check_hostname=False;ctx.verify_mode=ssl.CERT_NONE
H={'User-Agent':'Mozilla/5.0','Referer':'https://music.163.com'}
def get(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=20,context=ctx).read())

NAMES=["孤独月","泡沫、哀のまほろば","華鳥風月","fairy stage","東方言えるかな",
"世界は可愛く出来ている","神々が恋した幻想郷","砕月","Zillion Lights","Thank you for dears.",
"冷吟閑酔","魔理沙は大変なものを盗んでいきました","フラワリングナイト",
"物凄い狂っとるフランちゃんが物凄いうた","Bad Apple!!","東方緋想天","童祭","奏穹のラプソディア"]

out=json.load(open('search_results.json'))
for n in NAMES:
    for attempt in range(4):
        try:
            d=get("https://music.163.com/api/search/get/web?s="+urllib.parse.quote(n)+"&type=1&limit=6&offset=0")
            songs=d.get('result',{}).get('songs',[]) or []
            if songs: break
        except Exception as e:
            songs=[]
        time.sleep(1.5)
    print(f"\n### {n}",flush=True)
    cands=[]
    for s in songs[:6]:
        art=", ".join(a['name'] for a in s.get('artists',[]))
        al=s.get('album',{}).get('name','')
        print(f"   {s['id']}  {s['name']}  | {art} | {al}",flush=True)
        cands.append({'id':s['id'],'name':s['name'],'artist':art,'album':al})
    out[n]=cands
    time.sleep(1.2)
json.dump(out,open('search_results.json','w'),ensure_ascii=False,indent=1)
print("\n保存完成")
