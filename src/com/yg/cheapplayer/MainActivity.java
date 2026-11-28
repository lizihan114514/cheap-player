package com.yg.cheapplayer;

import android.app.Activity;
import android.app.Notification;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Intent;
import android.net.Uri;
import android.content.ContentValues;
import android.os.Environment;
import android.provider.MediaStore;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.ByteArrayOutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import org.json.JSONObject;
import android.net.ConnectivityManager;
import android.net.NetworkInfo;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.drawable.Icon;
import android.media.MediaMetadata;
import android.media.session.MediaSession;
import android.media.session.PlaybackState;
import android.os.Build;
import android.os.Bundle;
import android.os.PowerManager;
import android.util.Log;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import java.io.InputStream;
import java.io.PrintWriter;
import java.io.StringWriter;

public class MainActivity extends Activity {
    static {
        try { java.net.CookieHandler.setDefault(new java.net.CookieManager()); }
        catch (Throwable t) {}
    }

    private static final String TAG = "CheapPlayer";
    private static final String CH = "cheap_player_playback";
    private static final int NID = 1001;
    public static final String A_PREV = "com.yg.cheapplayer.PREV";
    public static final String A_TOGGLE = "com.yg.cheapplayer.TOGGLE";
    public static final String A_NEXT = "com.yg.cheapplayer.NEXT";

    private static MainActivity INSTANCE;
    private WebView web;
    private PowerManager.WakeLock lock;
    private MediaSession session;
    private NotificationManager nm;
    private Bitmap cover;
    private ValueCallback<Uri[]> fileCb;
    private boolean settingsOpen = false;
    private static final int REQ_FILE = 1001;

    private String curTitle = "用便宜模型的播放器";
    private String curArtist = "东方红魔乡 · 永夜抄 · 二创与精选";
    private boolean playing = false;
    private long durMs = 0, posMs = 0;

    public static MainActivity get() { return INSTANCE; }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        INSTANCE = this;
        try {
            init();
        } catch (Throwable t) {
            Log.e(TAG, "init failed", t);
            showError(t);
        }
    }

    private void init() {
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        setVolumeControlStream(android.media.AudioManager.STREAM_MUSIC);
        try {
            PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
            lock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "cheapplayer:audio");
            lock.setReferenceCounted(false);
        } catch (Throwable t) { lock = null; }

        nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        try {
            cover = BitmapFactory.decodeStream(getAssets().open("img/reimu_hisouten.png"));
        } catch (Throwable t) { cover = null; }

        setupMediaSession();

        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        try { s.setAllowFileAccessFromFileURLs(true); } catch (Throwable t) {}
        try { s.setAllowUniversalAccessFromFileURLs(true); } catch (Throwable t) {}
        try { s.setMediaPlaybackRequiresUserGesture(false); } catch (Throwable t) {}
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setCacheMode(WebSettings.LOAD_NO_CACHE);
        web.setWebViewClient(new WebViewClient());
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams params) {
                fileCb = cb;
                try {
                    Intent i = params.createIntent();
                    startActivityForResult(i, REQ_FILE);
                    return true;
                } catch (Throwable t) {
                    fileCb = null;
                    Log.e(TAG, "file chooser", t);
                    return false;
                }
            }
        });
        web.setBackgroundColor(0xFF0E0E16);
        web.addJavascriptInterface(new Bridge(), "AndroidHost");
        setContentView(web);
        hideNav();
        web.loadUrl("file:///android_asset/index.html");

        askNotifPermission();
        new Thread(new Runnable() {
            public void run() {
                try {
                    HttpURLConnection c = (HttpURLConnection) new URL("https://www.bilibili.com/").openConnection();
                    applyHeaders(c, null);
                    c.setRequestProperty("Referer", "https://www.bilibili.com/");
                    c.setRequestProperty("Accept", "text/html,application/xhtml+xml,*/*");
                    c.getResponseCode();
                    c.disconnect();
                } catch (Throwable t) {}
            }
        }).start();
    }

    private void askNotifPermission() {
        try {
            if (Build.VERSION.SDK_INT >= 33) {
                if (checkSelfPermission("android.permission.POST_NOTIFICATIONS") != PackageManager.PERMISSION_GRANTED) {
                    requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 7);
                }
            }
        } catch (Throwable t) {}
    }

    // ================= MediaSession =================
    private void setupMediaSession() {
        try {
            session = new MediaSession(this, "CheapPlayer");
            session.setFlags(MediaSession.FLAG_HANDLES_MEDIA_BUTTONS | MediaSession.FLAG_HANDLES_TRANSPORT_CONTROLS);
            session.setCallback(new MediaSession.Callback() {
                @Override public void onPlay() { sendCmd("play"); }
                @Override public void onPause() { sendCmd("pause"); }
                @Override public void onStop() { sendCmd("pause"); }
                @Override public void onSkipToNext() { sendCmd("next"); }
                @Override public void onSkipToPrevious() { sendCmd("prev"); }
                @Override public void onSeekTo(long p) { sendCmd("seek:" + p); }
            });
            session.setActive(true);
            updateState();
        } catch (Throwable t) { Log.e(TAG, "media session", t); }
    }

    private void sendCmd(String cmd) {
        final String c = cmd;
        runOnUiThread(new Runnable() {
            public void run() {
                if (web == null) return;
                web.evaluateJavascript("window.nativeCmd&&window.nativeCmd('" + c + "')", null);
            }
        });
    }

    private void updateState() {
        try {
            if (session == null) return;
            int st = playing ? PlaybackState.STATE_PLAYING : PlaybackState.STATE_PAUSED;
            PlaybackState.Builder pb = new PlaybackState.Builder()
                .setActions(PlaybackState.ACTION_PLAY | PlaybackState.ACTION_PAUSE
                        | PlaybackState.ACTION_PLAY_PAUSE | PlaybackState.ACTION_SKIP_TO_NEXT
                        | PlaybackState.ACTION_SKIP_TO_PREVIOUS | PlaybackState.ACTION_SEEK_TO)
                .setState(st, posMs, playing ? 1.0f : 0.0f);
            session.setPlaybackState(pb.build());
            MediaMetadata.Builder mb = new MediaMetadata.Builder()
                .putString(MediaMetadata.METADATA_KEY_TITLE, curTitle)
                .putString(MediaMetadata.METADATA_KEY_ARTIST, curArtist)
                .putString(MediaMetadata.METADATA_KEY_ALBUM, "用便宜模型的播放器")
                .putLong(MediaMetadata.METADATA_KEY_DURATION, durMs > 0 ? durMs : -1);
            if (cover != null) mb.putBitmap(MediaMetadata.METADATA_KEY_ALBUM_ART, cover);
            session.setMetadata(mb.build());
        } catch (Throwable t) { Log.e(TAG, "updateState", t); }
    }

    private PendingIntent pi(String action, int code) {
        Intent i = new Intent(action);
        i.setClass(this, MediaReceiver.class);
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= 23) flags |= PendingIntent.FLAG_IMMUTABLE;
        return PendingIntent.getBroadcast(this, code, i, flags);
    }

    private void postNotification() {
        try {
            ensureChannel();
            Intent open = new Intent(this, MainActivity.class);
            int iflags = PendingIntent.FLAG_UPDATE_CURRENT;
            if (Build.VERSION.SDK_INT >= 23) iflags |= PendingIntent.FLAG_IMMUTABLE;
            PendingIntent content = PendingIntent.getActivity(this, 0, open, iflags);

            Notification.Builder b = newBuilder();

            b.setSmallIcon(android.R.drawable.ic_media_play)
             .setContentTitle(curTitle)
             .setContentText(curArtist)
             .setContentIntent(content)
             .setOngoing(playing)
             .setOnlyAlertOnce(true)
             .setShowWhen(false)
             .setVisibility(Notification.VISIBILITY_PUBLIC);
            if (cover != null) b.setLargeIcon(cover);

            Notification.Action aPrev = act(android.R.drawable.ic_media_previous, "上一首", pi(A_PREV, 1));
            Notification.Action aToggle = act(playing ? android.R.drawable.ic_media_pause : android.R.drawable.ic_media_play,
                                              playing ? "暂停" : "播放", pi(A_TOGGLE, 2));
            Notification.Action aNext = act(android.R.drawable.ic_media_next, "下一首", pi(A_NEXT, 3));
            b.addAction(aPrev).addAction(aToggle).addAction(aNext);

            Notification.MediaStyle style = new Notification.MediaStyle();
            if (session != null) style.setMediaSession(session.getSessionToken());
            style.setShowActionsInCompactView(0, 1, 2);
            b.setStyle(style);

            nm.notify(NID, b.build());
        } catch (Throwable t) { Log.e(TAG, "notify", t); }
    }

    private void ensureChannel() {
        if (Build.VERSION.SDK_INT < 26) return;
        try {
            Class<?> cls = Class.forName("android.app.NotificationChannel");
            java.lang.reflect.Constructor<?> ctor = cls.getConstructor(String.class, CharSequence.class, int.class);
            Object ch = ctor.newInstance(CH, (CharSequence) "播放控制", 2);
            cls.getMethod("setShowBadge", boolean.class).invoke(ch, false);
            cls.getMethod("setLockscreenVisibility", int.class).invoke(ch, 1);
            NotificationManager.class.getMethod("createNotificationChannel", cls).invoke(nm, ch);
        } catch (Throwable t) { Log.e(TAG, "channel", t); }
    }

    private Notification.Builder newBuilder() {
        try {
            if (Build.VERSION.SDK_INT >= 26) {
                java.lang.reflect.Constructor<?> c = Notification.Builder.class.getConstructor(android.content.Context.class, String.class);
                return (Notification.Builder) c.newInstance(this, CH);
            }
        } catch (Throwable t) { Log.e(TAG, "newBuilder", t); }
        return new Notification.Builder(this);
    }

    private Notification.Action act(int icon, String title, PendingIntent p) {
        if (Build.VERSION.SDK_INT >= 23) {
            return new Notification.Action.Builder(Icon.createWithResource(this, icon), title, p).build();
        }
        return new Notification.Action.Builder(icon, title, p).build();
    }

    // ================= JS Bridge =================
    private class Bridge {
        @JavascriptInterface
        public void update(String title, String artist, boolean isPlaying, int dur, int pos) {
            curTitle = title == null ? "" : title;
            curArtist = artist == null ? "" : artist;
            playing = isPlaying;
            durMs = dur; posMs = pos;
            runOnUiThread(new Runnable() { public void run() {
                updateState();
                postNotification();
                acquire();
            }});
        }

        @JavascriptInterface
        public void setSettingsOpen(boolean open) {
            settingsOpen = open;
        }

        @JavascriptInterface
        public boolean isOnline() {
            try {
                ConnectivityManager cm = (ConnectivityManager) getSystemService(CONNECTIVITY_SERVICE);
                NetworkInfo n = cm.getActiveNetworkInfo();
                return n != null && n.isConnected();
            } catch (Throwable t) { return false; }
        }

        @JavascriptInterface
        public void httpGet(final String reqId, final String url, final String headersJson) {
            new Thread(new Runnable() {
                public void run() {
                    String body = null; int code = -1;
                    try {
                        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                        c.setConnectTimeout(12000);
                        c.setReadTimeout(18000);
                        c.setRequestMethod("GET");
                        applyHeaders(c, headersJson);
                        code = c.getResponseCode();
                        java.io.InputStream is = code >= 400 ? c.getErrorStream() : c.getInputStream();
                        body = readAll(is);
                        c.disconnect();
                    } catch (Throwable t) { body = null; }
                    final String b = body == null ? "" : body;
                    final int cd = code;
                    runOnUiThread(new Runnable() {
                        public void run() {
                            if (web == null) return;
                            web.evaluateJavascript("window.__httpResult&&window.__httpResult('"
                                + reqId + "'," + cd + "," + JSONObject.quote(b) + ")", null);
                        }
                    });
                }
            }).start();
        }

        @JavascriptInterface
        public void httpPost(final String reqId, final String url, final String bodyStr, final String headersJson) {
            new Thread(new Runnable() {
                public void run() {
                    String body = null; int code = -1;
                    try {
                        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                        c.setConnectTimeout(12000);
                        c.setReadTimeout(18000);
                        c.setRequestMethod("POST");
                        c.setDoOutput(true);
                        applyHeaders(c, headersJson);
                        c.setRequestProperty("Content-Type", "application/x-www-form-urlencoded");
                        OutputStream os = c.getOutputStream();
                        os.write(bodyStr.getBytes("UTF-8"));
                        os.flush(); os.close();
                        code = c.getResponseCode();
                        java.io.InputStream is = code >= 400 ? c.getErrorStream() : c.getInputStream();
                        body = readAll(is);
                        c.disconnect();
                    } catch (Throwable t) { body = null; }
                    final String b = body == null ? "" : body;
                    final int cd = code;
                    runOnUiThread(new Runnable() {
                        public void run() {
                            if (web == null) return;
                            web.evaluateJavascript("window.__httpResult&&window.__httpResult('"
                                + reqId + "'," + cd + "," + JSONObject.quote(b) + ")", null);
                        }
                    });
                }
            }).start();
        }

        @JavascriptInterface
        public void fetchSong(final String reqId, final String url, final String fileName, final String headersJson) {
            new Thread(new Runnable() {
                public void run() {
                    String path = null;
                    try {
                        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                        c.setConnectTimeout(12000);
                        c.setReadTimeout(30000);
                        applyHeaders(c, headersJson);
                        if (c.getResponseCode() == 200) {
                            java.io.File dir = new java.io.File(getCacheDir(), "online");
                            if (!dir.exists()) dir.mkdirs();
                            java.io.File f = new java.io.File(dir, fileName);
                            java.io.InputStream is = c.getInputStream();
                            FileOutputStream fo = new FileOutputStream(f);
                            byte[] buf = new byte[16384];
                            int n;
                            while ((n = is.read(buf)) > 0) fo.write(buf, 0, n);
                            fo.flush(); fo.close(); is.close();
                            if (f.length() > 500) path = "file://" + f.getAbsolutePath();
                        }
                        c.disconnect();
                    } catch (Throwable t) { path = null; }
                    final String pv = path;
                    runOnUiThread(new Runnable() {
                        public void run() {
                            if (web == null) return;
                            web.evaluateJavascript("window.__songReady&&window.__songReady('"
                                + reqId + "'," + (pv == null ? "null" : JSONObject.quote(pv)) + ")", null);
                        }
                    });
                }
            }).start();
        }

        @JavascriptInterface
        public void copyText(final String text) {
            try {
                android.content.ClipboardManager cm = (android.content.ClipboardManager)
                        getSystemService(CLIPBOARD_SERVICE);
                cm.setPrimaryClip(android.content.ClipData.newPlainText("song", text));
                runOnUiThread(new Runnable() {
                    public void run() {
                        Toast.makeText(MainActivity.this, "已复制：" + text, Toast.LENGTH_SHORT).show();
                    }
                });
            } catch (Throwable t) { Log.e(TAG, "copyText", t); }
        }

        @JavascriptInterface
        public void saveCover(final String src, final String fileName) {
            new Thread(new Runnable() {
                public void run() {
                    String msg = exportCover(src, fileName);
                    final String m = msg;
                    runOnUiThread(new Runnable() {
                        public void run() {
                            Toast.makeText(MainActivity.this, m, Toast.LENGTH_SHORT).show();
                        }
                    });
                }
            }).start();
        }

        @JavascriptInterface
        public void saveAudio(final String assetPath, final String fileName) {
            new Thread(new Runnable() {
                public void run() {
                    String msg = exportAudio(assetPath, fileName);
                    final String m = msg;
                    runOnUiThread(new Runnable() {
                        public void run() {
                            Toast.makeText(MainActivity.this, m, Toast.LENGTH_SHORT).show();
                        }
                    });
                }
            }).start();
        }

        @JavascriptInterface
        public void state(boolean isPlaying, int pos, int dur) {
            playing = isPlaying; posMs = pos; durMs = dur;
            runOnUiThread(new Runnable() { public void run() {
                updateState();
                postNotification();
            }});
        }
    }

    public void onCmdFromReceiver(String action) {
        if (A_PREV.equals(action)) sendCmd("prev");
        else if (A_NEXT.equals(action)) sendCmd("next");
        else if (A_TOGGLE.equals(action)) sendCmd("toggle");
    }

    private void applyHeaders(HttpURLConnection c, String headersJson) {
        try {
            c.setRequestProperty("User-Agent",
                "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36");
            c.setRequestProperty("Referer", "https://music.163.com/");
            c.setRequestProperty("Accept", "application/json, text/plain, */*");
            if (headersJson != null && headersJson.length() > 2) {
                JSONObject h = new JSONObject(headersJson);
                java.util.Iterator<String> it = h.keys();
                while (it.hasNext()) {
                    String k = it.next();
                    try { c.setRequestProperty(k, h.getString(k)); } catch (Throwable t) {}
                }
            }
        } catch (Throwable t) {}
    }

    private String readAll(java.io.InputStream is) {
        if (is == null) return "";
        try {
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = is.read(buf)) > 0) bo.write(buf, 0, n);
            is.close();
            return new String(bo.toByteArray(), "UTF-8");
        } catch (Throwable t) { return ""; }
    }

    private String exportCover(String src, String fileName) {
        InputStream in = null;
        OutputStream out = null;
        try {
            if (src == null || src.length() == 0) return "没有可保存的封面";
            if (src.startsWith("blob:") || src.startsWith("data:")) {
                return "该封面不支持导出";
            }
            if (src.startsWith("file://")) {
                in = new java.io.FileInputStream(new java.io.File(src.substring(7)));
            } else if (src.startsWith("http://") || src.startsWith("https://")) {
                HttpURLConnection c = (HttpURLConnection) new URL(src).openConnection();
                applyHeaders(c, null);
                if (c.getResponseCode() != 200) return "封面下载失败";
                in = c.getInputStream();
            } else {
                String p = src.startsWith("/") ? src.substring(1) : src;
                in = getAssets().open(p);
            }
            String name = fileName;
            if (!name.toLowerCase().endsWith(".jpg") && !name.toLowerCase().endsWith(".png")) {
                name = name + ".jpg";
            }
            if (Build.VERSION.SDK_INT >= 29) {
                ContentValues v = new ContentValues();
                v.put("_display_name", name);
                v.put("mime_type", "image/jpeg");
                v.put("relative_path", "Pictures/CheapPlayer");
                Uri uri = getContentResolver().insert(
                        MediaStore.Images.Media.EXTERNAL_CONTENT_URI, v);
                if (uri == null) return "创建文件失败";
                out = getContentResolver().openOutputStream(uri);
            } else {
                File dir = new File(Environment.getExternalStoragePublicDirectory(
                        Environment.DIRECTORY_PICTURES), "CheapPlayer");
                if (!dir.exists()) dir.mkdirs();
                out = new FileOutputStream(new File(dir, name));
            }
            if (out == null) return "无法写入";
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            out.flush();
            return "封面已保存到 图片/CheapPlayer/" + name;
        } catch (Throwable t) {
            Log.e(TAG, "exportCover", t);
            return "保存失败：" + t.getClass().getSimpleName();
        } finally {
            try { if (in != null) in.close(); } catch (Throwable t) {}
            try { if (out != null) out.close(); } catch (Throwable t) {}
        }
    }

    private String exportAudio(String assetPath, String fileName) {
        InputStream in = null;
        OutputStream out = null;
        try {
            if (assetPath == null || assetPath.startsWith("blob:") || assetPath.startsWith("data:")) {
                return "导入的歌曲不支持导出";
            }
            in = getAssets().open(assetPath);
            if (Build.VERSION.SDK_INT >= 29) {
                ContentValues v = new ContentValues();
                v.put(MediaStore.Audio.Media.DISPLAY_NAME, fileName);
                v.put(MediaStore.Audio.Media.MIME_TYPE, "audio/mpeg");
                v.put("relative_path", "Music/CheapPlayer");
                Uri uri = getContentResolver().insert(MediaStore.Audio.Media.EXTERNAL_CONTENT_URI, v);
                if (uri == null) return "创建文件失败";
                out = getContentResolver().openOutputStream(uri);
            } else {
                File dir = new File(Environment.getExternalStoragePublicDirectory(
                        Environment.DIRECTORY_MUSIC), "CheapPlayer");
                if (!dir.exists()) dir.mkdirs();
                out = new FileOutputStream(new File(dir, fileName));
            }
            if (out == null) return "无法写入";
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            out.flush();
            return "已保存到 音乐/CheapPlayer/" + fileName;
        } catch (Throwable t) {
            Log.e(TAG, "export", t);
            return "导出失败：" + t.getClass().getSimpleName();
        } finally {
            try { if (in != null) in.close(); } catch (Throwable t) {}
            try { if (out != null) out.close(); } catch (Throwable t) {}
        }
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        if (req == REQ_FILE) {
            Uri[] result = null;
            try {
                if (res == RESULT_OK && data != null) {
                    if (data.getClipData() != null) {
                        int n = data.getClipData().getItemCount();
                        result = new Uri[n];
                        for (int k = 0; k < n; k++) result[k] = data.getClipData().getItemAt(k).getUri();
                    } else if (data.getData() != null) {
                        result = new Uri[]{ data.getData() };
                    }
                }
            } catch (Throwable t) { Log.e(TAG, "activity result", t); }
            if (fileCb != null) { fileCb.onReceiveValue(result); fileCb = null; }
            return;
        }
        super.onActivityResult(req, res, data);
    }

    // ================= lifecycle =================
    private void acquire() {
        try { if (lock != null && !lock.isHeld()) lock.acquire(600000L); } catch (Throwable t) {}
    }

    private void hideNav() {
        try {
            getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                | View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_STABLE);
        } catch (Throwable t) {}
    }

    private void showError(Throwable t) {
        StringWriter sw = new StringWriter();
        t.printStackTrace(new PrintWriter(sw));
        TextView tv = new TextView(this);
        tv.setText("启动失败\n\n" + sw.toString());
        tv.setTextSize(10);
        tv.setTextColor(0xFFFF6688);
        tv.setPadding(24, 60, 24, 24);
        ScrollView sv = new ScrollView(this);
        sv.addView(tv);
        setContentView(sv);
    }

    @Override public void onWindowFocusChanged(boolean f) { super.onWindowFocusChanged(f); if (f) hideNav(); }
    @Override public void onBackPressed() {
        if (settingsOpen) {
            settingsOpen = false;
            if (web != null) {
                web.evaluateJavascript("window.closeSettings&&window.closeSettings()", null);
            }
            return;
        }
        if (web != null && web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }
    @Override protected void onResume() { super.onResume(); if (web != null) web.onResume(); acquire(); }
    @Override protected void onDestroy() {
        try { if (lock != null && lock.isHeld()) lock.release(); } catch (Throwable t) {}
        try { if (session != null) { session.setActive(false); session.release(); } } catch (Throwable t) {}
        INSTANCE = null;
        super.onDestroy();
    }
}
