#!/usr/bin/env python3
import json, os, ssl, subprocess, sys, time, urllib.request, urllib.error

TOKEN = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GH_TOKEN", "")
REPO  = sys.argv[2] if len(sys.argv) > 2 else "cheap-player"
if not TOKEN:
    sys.exit("用法: python3 publish.py <token> [仓库名]")

API = "https://api.github.com"
ctx = ssl.create_default_context()

def call(method, url, data=None, raw=None, ctype="application/json"):
    body = None
    if data is not None:
        body = json.dumps(data).encode()
    elif raw is not None:
        body = raw
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Authorization", "token " + TOKEN)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("Content-Type", ctype)
    req.add_header("User-Agent", "cheap-player-publisher")
    try:
        with urllib.request.urlopen(req, timeout=300, context=ctx) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read() or b"{}")
        except Exception: return e.code, {}

print("[1/6] 验证凭据")
code, me = call("GET", API + "/user")
if code != 200:
    sys.exit(f"token 无效: {code} {me.get('message')}")
USER = me["login"]
print(f"      账号 {USER}  ({me.get('name') or '无昵称'})")

print(f"[2/6] 创建仓库 {USER}/{REPO}")
code, repo = call("POST", API + "/user/repos",
                  {"name": REPO, "private": False,
                   "description": "东方 Project 本地音乐播放器 · WebView + MediaSession 手工构建"})
if code == 201:
    print("      已创建")
elif code == 422:
    print("      已存在，继续")
else:
    sys.exit(f"      创建失败 {code}: {repo.get('message')}")

print("[3/6] 提交并推送源码")
def sh(cmd, **kw):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, **kw)
sh(f'git config user.name "{USER}"')
sh(f'git config user.email "{USER}@users.noreply.github.com"')
if not os.path.isdir(".git"): sh("git init -q")
sh("git add -A")
sh(f'git commit -q -m "1.14.514-0721.67: 东方本地播放器"')
sh("git branch -M main")
sh("git remote remove origin")
r = sh(f'git remote add origin "https://{USER}:{TOKEN}@github.com/{USER}/{REPO}.git"', )
r = sh("git push -f -u origin main 2>&1")
if r.returncode != 0:
    print("      推送失败:", (r.stderr or r.stdout)[:300])
    sys.exit(1)
print("      已推送")

print("[4/6] 创建 Release")
TAG, TITLE = "v1.14.514", "1.14.514-0721.67"
BODY = ("东方 Project 本地音乐播放器\n\n"
        "71 首东方曲全内置，5 个 PV 联动，网易云风格播放页，三层歌词，"
        "多引擎在线搜歌（含 B 站）。\n\n"
        "下载 apk 安装；源码构建先跑 fetch_resources.sh 取资源包。")
code, rel = call("POST", f"{API}/repos/{USER}/{REPO}/releases",
                 {"tag_name": TAG, "name": TITLE, "body": BODY})
if code == 201:
    RID = rel["id"]; print(f"      已创建 id={RID}")
else:
    code, rel = call("GET", f"{API}/repos/{USER}/{REPO}/releases/tags/{TAG}")
    if code != 200: sys.exit(f"      Release 失败 {code}")
    RID = rel["id"]; print(f"      已存在 id={RID}")

def upload(path, name):
    size = os.path.getsize(path)
    print(f"      上传 {name} ({size//1024//1024} MB)…")
    with open(path, "rb") as f:
        data = f.read()
    t0 = time.time()
    code, res = call("POST",
                     f"https://uploads.github.com/repos/{USER}/{REPO}/releases/{RID}/assets?name={name}",
                     raw=data, ctype="application/octet-stream")
    dt = time.time() - t0
    if code in (201, 200):
        print(f"      ✓ {res.get('name')} ({dt:.0f}s)")
        return True
    print(f"      ✗ {code}: {res.get('message')}")
    return False

print("[5/6] 上传 APK")
upload("build/便宜模型做的播放器.apk", f"cheap-player-{TAG}.apk")

print("[6/6] 上传资源包")
upload("build/resources.zip", "resources.zip")

print()
print("完成：")
print(f"  仓库  https://github.com/{USER}/{REPO}")
print(f"  发布  https://github.com/{USER}/{REPO}/releases/tag/{TAG}")
