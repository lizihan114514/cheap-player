# 便宜模型做的播放器

一个用 WebView + 原生 MediaSession 手工构建的东方 Project 本地音乐播放器。
没有 Gradle，没有 Android Studio，全靠 `aapt` + `javac` + `dx` + 自写打包脚本拼出来的 APK。

当前版本：**1.14.514-0721.67**（versionCode `114514`）

## 下载

安装包在 [Releases](https://github.com/lizihan114514/cheap-player/releases/latest) 页面，直接下载 `cheap-player-v1.14.514.apk` 安装即可。

## 功能

- **东方曲库**：红魔乡 17 首、永夜抄 21 首、二创 28 首，共 71 首，全部内置离线可听
- **开屏动画**：渐入文字 + 可自定义导入的开屏视频
- **PV 联动**：5 个内置 PV（Bad Apple!! / 三妖精 SAY YA!!! / 色は匂へど / Help me, ERINNNNNN!! / チルノのパーフェクトさんすう教室），播到对应歌曲时顶部画面自动同步
- **网易云风格播放页**：黑胶唱片旋转、唱臂、滚动歌词
- **三层歌词**：原文 + 罗马音音译 + 中文翻译，可一键开关翻译
- **在线搜歌**：网易云 / QQ / 酷狗 / 酷我 / 咪咕 + B 站，多引擎并行，结果标注来源
- **缓存与历史**：播放过的歌进入「最近播放」，搜索词存本地历史
- **主题**：樱粉 / 浅蓝 / 小黑 / 小白 / 博丽红 / 八云紫 / 系统
- **通知栏控制**：原生 MediaSession，锁屏与通知栏都能上一首/下一首/暂停

## 目录结构

```
AndroidManifest.xml      # 清单，versionCode/versionName 在这里
src/com/yg/cheapplayer/  # Java 源码（WebView 壳 + MediaSession + 网络代理）
assets/index.html        # 全部 UI 与逻辑，单文件 SPA
assets/covers/           # 71 张专辑封面
assets/img/              # 立绘与图标
assets/audio/            # 音频（不入库，见下方资源包）
assets/video/            # PV 视频（不入库，见下方资源包）
build_apk.py             # 自写的 APK zip 打包器
```

## 构建

需要：`aapt`、`javac`、`dx`、`apksigner`、`python3`、Android SDK 的 `android-23/android.jar`。

```bash
# 1. 取资源包（音频 + 视频，约 195MB）
./fetch_resources.sh

# 2. 一键构建并签名
./build.sh
```

产物在 `build/便宜模型做的播放器.apk`。

## 资源说明

音频与视频体积较大（合计约 195MB），不放进 git 仓库，通过 Releases 的资源包分发。
`fetch_resources.sh` 会自动下载并解压到 `assets/`。

## 许可证

代码部分 MIT。东方 Project 相关素材版权归上海アリス幻樂団及各同人社团所有，本项目仅供学习交流，不作商业用途。
