package com.yg.cheapplayer;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

public class MediaReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        if (i == null || i.getAction() == null) return;
        MainActivity a = MainActivity.get();
        if (a != null) a.onCmdFromReceiver(i.getAction());
    }
}
