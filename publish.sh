#!/usr/bin/env bash
# 用法: ./publish.sh <github_token> [仓库名]
# token 需要 repo 权限：Settings → Developer settings → Personal access tokens
set -e
cd "$(dirname "$0")"

TOKEN="${1:?请提供 GitHub token: ./publish.sh ghp_xxx [仓库名]}"
REPO="${2:-cheap-player}"
API="https://api.github.com"
TAG="v1.14.514"
TITLE="1.14.514-0721.67"
APK="build/便宜模型做的播放器.apk"
RES="build/resources.zip"

hdr=(-H "Authorization: token $TOKEN" -H "Accept: application/vnd.github+json")

echo "[1/6] 读取账号"
USER=$(curl -s "${hdr[@]}" "$API/user" | python3 -c "import sys,json;print(json.load(sys.stdin)['login'])")
echo "      账号: $USER"

echo "[2/6] 创建仓库 $USER/$REPO"
code=$(curl -s -o /tmp/repo.json -w "%{http_code}" -X POST "${hdr[@]}" \
  -d "{\"name\":\"$REPO\",\"description\":\"东方 Project 本地音乐播放器 · WebView + MediaSession 手工构建\",\"private\":false}" \
  "$API/user/repos")
if [ "$code" = "201" ]; then echo "      已创建"
elif [ "$code" = "422" ]; then echo "      仓库已存在，继续"
else echo "      创建失败 ($code):"; cat /tmp/repo.json; exit 1; fi

echo "[3/6] 提交源码"
git config user.name "$USER" >/dev/null
git config user.email "$USER@users.noreply.github.com" >/dev/null
[ -d .git ] || git init -q
git add -A
git commit -q -m "$TITLE: 东方本地播放器" 2>/dev/null || echo "      无新改动"
git branch -M main
git remote remove origin 2>/dev/null || true
git remote add origin "https://$USER:$TOKEN@github.com/$USER/$REPO.git"
git push -q -f -u origin main
echo "      已推送 ($(du -sh --exclude=build --exclude=.git . 2>/dev/null | cut -f1))"

echo "[4/6] 创建 Release $TAG"
code=$(curl -s -o /tmp/rel.json -w "%{http_code}" -X POST "${hdr[@]}" \
  -d "{\"tag_name\":\"$TAG\",\"name\":\"$TITLE\",\"body\":\"东方 Project 本地音乐播放器\\n\\n71 首东方曲全内置，5 个 PV 联动，网易云风格播放页，三层歌词，多引擎在线搜歌（含 B 站）。\\n\\n下载 apk 安装；源码构建先跑 fetch_resources.sh 取资源包。\"}" \
  "$API/repos/$USER/$REPO/releases")
if [ "$code" = "201" ]; then
  RID=$(python3 -c "import json;print(json.load(open('/tmp/rel.json'))['id'])")
  echo "      Release id=$RID"
else
  RID=$(curl -s "${hdr[@]}" "$API/repos/$USER/$REPO/releases/tags/$TAG" | python3 -c "import sys,json;print(json.load(sys.stdin)['id'])")
  echo "      Release 已存在 id=$RID"
fi

echo "[5/6] 上传 APK ($(du -h "$APK" | cut -f1))"
curl -s --progress-bar -X POST "${hdr[@]}" -H "Content-Type: application/octet-stream" \
  --data-binary @"$APK" \
  "https://uploads.github.com/repos/$USER/$REPO/releases/$RID/assets?name=cheap-player-$TAG.apk" \
  -o /tmp/a1.json
python3 -c "import json;d=json.load(open('/tmp/a1.json'));print('      '+(d.get('name') or d.get('message','?')))"

echo "[6/6] 上传资源包 ($(du -h "$RES" | cut -f1))"
curl -s --progress-bar -X POST "${hdr[@]}" -H "Content-Type: application/octet-stream" \
  --data-binary @"$RES" \
  "https://uploads.github.com/repos/$USER/$REPO/releases/$RID/assets?name=resources.zip" \
  -o /tmp/a2.json
python3 -c "import json;d=json.load(open('/tmp/a2.json'));print('      '+(d.get('name') or d.get('message','?')))"

echo
echo "完成："
echo "  仓库  https://github.com/$USER/$REPO"
echo "  发布  https://github.com/$USER/$REPO/releases/tag/$TAG"
