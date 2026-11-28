import urllib.request,ssl,socket,json,time,os,sys
socket.setdefaulttimeout(25)
ctx=ssl.create_default_context();ctx.check_hostname=False;ctx.verify_mode=ssl.CERT_NONE
H={'User-Agent':'Mozilla/5.0','Referer':'https://music.163.com','Content-Type':'application/x-www-form-urlencoded'}
def post(u,d):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u,data=d.encode(),headers=H),timeout=25,context=ctx).read())
OUT="/root/workspace/music-apk/assets/bgm"
# 专辑官方顺序
th06=[22636717,22636726,22636719,22636721,22636718,22636730,22636722,22636724,22636720,22636732,22636725,22636728,22636723,22636733,22636729,22636731,22636727]
th08=[22636678,22636676,22636686,22636679,22636681,22636677,22636690,22636682,22636684,22636680,22636693,22636685,22636688,22636683,22636695,22636689,22636691,22636687,22636696,22636692,22636694]
tasks=[("th06",th06),("th08",th08)]
def get_urls(ids):
    out={}
    for i in range(0,len(ids),10):
        chunk=ids[i:i+10]
        idstr="["+",".join(map(str,chunk))+"]"
        r=post("https://music.163.com/api/song/enhance/player/url",f"ids={idstr}&br=128000")
        for x in r.get('data',[]):
            if x.get('url'): out[x['id']]=x['url']
        time.sleep(0.3)
    return out
def dl(url,path):
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Referer':'https://music.163.com'})
    data=urllib.request.urlopen(req,timeout=30,context=ctx).read()
    with open(path,'wb') as f: f.write(data)
    return len(data)
total=0;fail=[]
for game,ids in tasks:
    print(f"== {game} 取链接 ==",flush=True)
    urls=get_urls(ids)
    for n,sid in enumerate(ids,1):
        path=f"{OUT}/{game}_{n:02d}.mp3"
        if os.path.exists(path) and os.path.getsize(path)>100000:
            print(f"{game}_{n:02d} 已存在，跳过",flush=True); continue
        u=urls.get(sid)
        if not u:
            fail.append((game,n,sid));print(f"{game}_{n:02d} 无链接!",flush=True);continue
        try:
            sz=dl(u,path);total+=sz
            print(f"{game}_{n:02d} ok {sz//1024}KB",flush=True)
        except Exception as e:
            fail.append((game,n,sid));print(f"{game}_{n:02d} 失败 {e}",flush=True)
        time.sleep(0.15)
print("完成! 总字节:",total,"失败:",fail,flush=True)
