#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

AJAR=/usr/lib/android-sdk/platforms/android-23/android.jar
DX=/usr/lib/android-sdk/build-tools/debian/dx
KS=build/new.keystore
APKNAME="便宜模型做的播放器"

mkdir -p build/gen build/classes

echo "[1/5] 生成 R.java"
aapt package -f -m -J build/gen -M AndroidManifest.xml -S res -I "$AJAR"

echo "[2/5] 编译 Java"
javac -source 8 -target 8 -classpath "$AJAR" -d build/classes \
  build/gen/com/yg/cheapplayer/R.java \
  src/com/yg/cheapplayer/MainActivity.java \
  src/com/yg/cheapplayer/MediaReceiver.java

echo "[3/5] 转换 dex"
"$DX" --dex --min-sdk-version=23 --output=build/classes.dex build/classes

echo "[4/5] 打包资源"
aapt package -f -M AndroidManifest.xml -S res -I "$AJAR" -F build/base.apk
python3 build_apk.py

echo "[5/5] 签名"
apksigner sign --ks "$KS" --ks-key-alias cheapplayer \
  --ks-pass pass:cheap123456 --key-pass pass:cheap123456 \
  --v1-signing-enabled true --v2-signing-enabled true \
  --out "build/$APKNAME.apk" build/app.unsigned.apk

apksigner verify "build/$APKNAME.apk" && echo "完成: build/$APKNAME.apk"
