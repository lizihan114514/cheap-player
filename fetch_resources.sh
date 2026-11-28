#!/usr/bin/env bash
# 下载并解压音频与视频资源包
set -e
cd "$(dirname "$0")"

URL="${1:-https://github.com/lizihan114514/cheap-player/releases/latest/download/resources.zip}"

if [ -d assets/audio ] && [ -d assets/video ]; then
  echo "资源已存在，跳过。"
  exit 0
fi

echo "下载资源包: $URL"
curl -L --progress-bar -o /tmp/resources.zip "$URL"
echo "解压..."
unzip -o -q /tmp/resources.zip -d assets/
rm -f /tmp/resources.zip
echo "完成：$(ls assets/audio/*.ogg 2>/dev/null | wc -l) 首音频，$(ls assets/video/*.mp4 2>/dev/null | wc -l) 个视频"
