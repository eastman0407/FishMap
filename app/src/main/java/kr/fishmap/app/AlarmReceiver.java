package kr.fishmap.app;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;

import java.util.Map;

/** 안전 알림 (REQ-45): 만조·바위 잠김 전에 휴대폰 알림. 앱이 꺼져 있어도 울리도록 AlarmManager 사용, 재부팅하면 다시 예약 */
public class AlarmReceiver extends BroadcastReceiver {
    static final String CH = "safety";
    static final String ACT = "kr.fishmap.app.ALARM";
    private static final int SPARE = 1000000;          // 예비 예약 번호 = 원래 번호 + 이 값
    private static final long SPARE_LATE = 60000L;     // 정확한 알람보다 1분 뒤
    private static final long LATE_MAX = 60 * 60_000L;   // 위험 시각이 지나도 이만큼까지는 늦었다고 밝혀 알린다

    private static final String NAME = "fishmap_alarms";
    private static boolean moved = false;

    /** 예약은 '기기 보호 저장소'에 둔다: 밤사이 휴대폰이 스스로 재부팅해 잠금을 아직 풀지 않았어도 읽어서 다시 걸 수 있다.
     *  앞 버전이 일반 저장소에 적어 둔 것은 잠금이 풀린 뒤 한 번 옮긴다. */
    private static SharedPreferences store(Context c) {
        Context d = c.createDeviceProtectedStorageContext();
        if (!moved && unlocked(c)) moved = d.moveSharedPreferencesFrom(c, NAME);
        return d.getSharedPreferences(NAME, Context.MODE_PRIVATE);
    }

    private static boolean unlocked(Context c) {
        android.os.UserManager um = (android.os.UserManager) c.getSystemService(Context.USER_SERVICE);
        return um == null || um.isUserUnlocked();
    }

    private static PendingIntent pi(Context c, int id, String title, String text) { return pi(c, id, title, text, false); }

    /** spare = 예비 예약. 번호만 다르고 내용은 같다. 먼저 울린 쪽이 저장에서 빼므로(take) 두 번 뜨지 않는다 */
    private static PendingIntent pi(Context c, int id, String title, String text, boolean spare) {
        Intent i = new Intent(c, AlarmReceiver.class).setAction(ACT).putExtra("id", id).putExtra("title", title).putExtra("text", text);
        return PendingIntent.getBroadcast(c, spare ? id + SPARE : id, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    /** 예약. 정확한 알람이 허용되면 "exact", 아니면 몇 분 늦을 수 있는 "inexact" */
    static synchronized String schedule(Context c, int id, long at, String title, String text, long until) {
        String old = store(c).getString("a" + id, null);
        if (old != null) {   // 아직 못 띄운 앞 알림의 위험 시각이 지났으면, 다음 것으로 덮기 전에 늦게라도 알린다
            String[] p = old.split("\n", 3); long was = store(c).getLong("u" + id, 0), now = System.currentTimeMillis();
            NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
            if (p.length == 3 && was > 0 && was < now && now <= was + LATE_MAX && until > was && nm.areNotificationsEnabled()) { ensureChannel(c); post(c, id, p[1], p[2], was); }
        }
        store(c).edit().putLong("u" + id, until).commit();
        return set(c, id, at, title, text);
    }

    private static String set(Context c, int id, long at, String title, String text) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        PendingIntent p = pi(c, id, title, text);
        boolean exact = Build.VERSION.SDK_INT < 31 || am.canScheduleExactAlarms();
        try {
            if (exact) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, p);
            else am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, p);
        } catch (SecurityException e) {
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, p); exact = false;
        }
        // 설정에서 '알람 및 리마인더'를 끄면 안드로이드가 정확한 알람을 말없이 지운다 → 지워지지 않는 예비를 함께 건다
        PendingIntent spare = pi(c, id, title, text, true);
        if (exact) am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at + SPARE_LATE, spare);
        else am.cancel(spare);   // 앞서 걸어 둔 예비가 남아 새 시각보다 먼저 울리지 않게
        store(c).edit().putString("a" + id, at + "\n" + title + "\n" + text).commit();
        return exact ? "exact" : "inexact";
    }

    static synchronized void dismiss(Context c, int id) {
        ((NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE)).cancel(id);
    }

    static synchronized void cancel(Context c, int id) {
        String v = store(c).getString("a" + id, null);
        store(c).edit().remove("a" + id).remove("u" + id).commit();
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        String title = "", text = "";
        if (v != null) { String[] p = v.split("\n", 3); if (p.length == 3) { title = p[1]; text = p[2]; } }
        am.cancel(pi(c, id, title, text));
        am.cancel(pi(c, id, title, text, true));
    }

    /** 저장해 둔 예약을 휴대폰에 다시 건다. 권한 해제·강제 종료·재부팅으로 OS 예약이 사라져도 되살린다.
     *  알림 시각이 지났어도 위험 시각(until) 전이면 늦게라도 알린다. */
    static synchronized void rearm(Context c) {
        long now = System.currentTimeMillis();
        for (Map.Entry<String, ?> e : store(c).getAll().entrySet()) {
            if (!e.getKey().startsWith("a")) continue;
            try {
                String[] p = String.valueOf(e.getValue()).split("\n", 3);
                int id = Integer.parseInt(e.getKey().substring(1)); long at = Long.parseLong(p[0]);
                long until = store(c).getLong("u" + id, at + 60000);
                if (p.length == 3 && (at > now || until + LATE_MAX > now)) set(c, id, Math.max(at, Math.min(now + 5000, until - 1000)), p[1], p[2]);   // 위험 시각이 코앞이면 바로 울린다
                else cancel(c, id);
            } catch (Exception ignore) { }
        }
    }

    static synchronized boolean pending(Context c, int id) {
        return store(c).contains("a" + id);
    }

    /** 띄워도 되는 알림이면 저장에서 빼고 true. 취소했거나 앱이 건 것이 아니거나 위험 시각이 1시간 넘게 지난 알림은 false */
    private static synchronized boolean take(Context c, int id) {
        String v = store(c).getString("a" + id, null);
        if (v == null) return false;
        long at = 0;
        try { at = Long.parseLong(v.substring(0, v.indexOf('\n'))); } catch (Exception ignore) { }
        if (at > System.currentTimeMillis() + 5000) {   // 시각을 바꾸기 직전에 떠난 옛 방송이거나 폰 시계가 뒤로 갔다 — 울리지 않고 저장한 시각으로 다시 건다
            String[] p = v.split("\n", 3);
            if (p.length == 3) set(c, id, at, p[1], p[2]);
            return false;
        }
        long until = store(c).getLong("u" + id, 0);
        cancel(c, id);   // 저장과 남은 쪽 예약(정확·예비)을 함께 걷는다
        return until == 0 || System.currentTimeMillis() <= until + LATE_MAX;   // 부정확 알람은 늦게 올 수 있다: 조용히 버리면 모르고 지나친다
    }

    static void ensureChannel(Context c) {
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm.getNotificationChannel(CH) == null) {
            NotificationChannel ch = new NotificationChannel(CH, "안전 알림 (만조·바위 잠김)", NotificationManager.IMPORTANCE_HIGH);
            ch.enableVibration(true);
            nm.createNotificationChannel(ch);
        }
    }

    @Override
    public void onReceive(Context c, Intent in) {
        String a = in.getAction();
        if (Intent.ACTION_BOOT_COMPLETED.equals(a) || Intent.ACTION_LOCKED_BOOT_COMPLETED.equals(a) || "android.intent.action.MY_PACKAGE_REPLACED".equals(a)
                || AlarmManager.ACTION_SCHEDULE_EXACT_ALARM_PERMISSION_STATE_CHANGED.equals(a)   // 정확한 알람을 다시 허용하면 앱을 열지 않아도 정확한 예약으로 바꾼다
                || "android.app.action.APP_BLOCK_STATE_CHANGED".equals(a) || "android.app.action.NOTIFICATION_CHANNEL_BLOCK_STATE_CHANGED".equals(a)) {   // 껐던 알림을 다시 켜면 꺼진 사이 버려진 예약을 앱을 열지 않아도 다시 건다
            rearm(c);
            return;
        }
        if (!ACT.equals(a)) return;
        int id = in.getIntExtra("id", 0);
        ensureChannel(c);
        NotificationManager nmc = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        // 알림이 꺼져 있으면 예약을 남겨 둔다 → 위험 시각 전에 켜고 앱에 돌아오면 다시 건다
        if (!nmc.areNotificationsEnabled() || nmc.getNotificationChannel(CH).getImportance() == NotificationManager.IMPORTANCE_NONE) return;
        synchronized (AlarmReceiver.class) {   // 띄우는 사이에 '끝내기'의 내리기가 끼어들지 않게
        long until = store(c).getLong("u" + id, 0);   // take가 지우기 전에 읽는다
        if (!take(c, id)) return;
        post(c, id, in.getStringExtra("title"), in.getStringExtra("text"), until);
        }
    }

    private static void post(Context c, int id, String title, String text, long until) {
        Intent open = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent tap = PendingIntent.getActivity(c, 0, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        boolean late = until > 0 && System.currentTimeMillis() > until;   // 위험 시각이 지난 뒤에 도착
        if (late) { title = "지났어요 · " + title; text = "알림이 늦게 왔어요. 바로 확인해 주세요.\n원래 안내: " + text; }
        Notification.Builder b = new Notification.Builder(c, CH)
                .setSmallIcon(R.drawable.ic_fg)
                .setContentTitle(title)
                .setContentText(text)
                .setStyle(new Notification.BigTextStyle().bigText(text))
                .setCategory(Notification.CATEGORY_ALARM)
                .setAutoCancel(true)
                .setContentIntent(tap);
        // '지금 나오세요'가 몇 시간 뒤까지 남아 있지 않게, 위험 시각이 30분 지나면 저절로 내린다
        if (until > 0) b.setTimeoutAfter(late ? 30 * 60_000L : Math.max(60_000L, until - System.currentTimeMillis() + 30 * 60_000L));
        Notification n = b.build();
        try { ((NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE)).notify(id, n); } catch (SecurityException ignore) { }
    }
}
