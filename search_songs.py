import urllib.request, ssl, socket, json, urllib.parse, time, sys
socket.setdefaulttimeout(20)
ctx=ssl.create_default_context();ctx.check_hostname=False;ctx.verify_mode=ssl.CERT_NONE
H={'User-Agent':'Mozilla/5.0','Referer':'https://music.163.com'}
def get(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=20,context=ctx).read())

NAMES = [
 "ナイト・オブ・ナイツ",
 "カゲロウ",
 "色は匂へど 散りぬるを",
 "Help me, ERINNNNNN!!",
 "三妖精SAY YA!!!",
 "チルノのパーフェクトさんすう教室",
 "メイドノココロハ アヤツリドール",
 "チルノのパーフェクトさんすう学園",
 "タイムパラドックス",
 "花月夜",
 "孤独月",
 "泡沫、哀のまほろば",
 "華鳥風月",
 "fairy stage",
 "東方言えるかな",
 "世界は可愛く出来ている",
 "神々が恋した幻想郷",
 "砕月",
 "Zillion Lights",
 "Thank you for dears.",
 "冷吟閑酔",
 "魔理沙は大変なものを盗んでいきました",
 "フラワリングナイト",
 "物凄い狂っとるフランちゃんが物凄いうた",
 "Bad Apple!!",
 "東方緋想天",
 "童祭",
 "奏穹のラプソディア",
]
out={}
for n in NAMES:
    q=urllib.parse.quote(n)
    try:
        d=get(f"https://music.163.com/api/search/get/web?s={q}&type=1&limit=6&offset=0")
        songs=d.get('result',{}).get('songs',[]) or []
    except Exception as e:
        print(f"[ERR] {n}: {e}",flush=True); continue
    print(f"\n### {n}",flush=True)
    cands=[]
    for s in songs[:6]:
        art=", ".join(a['name'] for a in s.get('artists',[]))
        al=s.get('album',{}).get('name','')
        print(f"   {s['id']}  {s['name']}  | {art} | {al}",flush=True)
        cands.append({'id':s['id'],'name':s['name'],'artist':art,'album':al,'dur':s.get('duration')})
    out[n]=cands
    time.sleep(0.35)
json.dump(out,open('/root/workspace/music-apk/search_results.json','w'),ensure_ascii=False,indent=1)
print("\n已保存 search_results.json")
