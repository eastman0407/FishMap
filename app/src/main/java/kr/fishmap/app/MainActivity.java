package kr.fishmap.app;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.view.HapticFeedbackConstants;
import android.view.WindowInsets;
import android.widget.FrameLayout;
import android.webkit.GeolocationPermissions;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import androidx.webkit.WebViewAssetLoader;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends Activity {
    private static final String START_URL = "https://appassets.androidplatform.net/assets/index.html";
    private WebView web;
    private WebViewAssetLoader assets;
    private GeolocationPermissions.Callback pendingGeoCb;
    private String pendingGeoOrigin;
    /** 기록 불러오기: <input type=file>이 열어 달라는 파일 고르기 창의 답을 받을 통로 */
    private ValueCallback<Uri[]> fileCb;
    private static final int REQ_FILE = 71;
    private static final int REQ_CAM = 72;
    private Uri camUri = null;
    private volatile String pickLost = "";   // 카메라·파일 창을 연 동안 앱이 정리돼 고른 것을 화면에 넘기지 못했을 때: "cam" / "photo" / "csv" / "bak"
    private static long lastGone = 0;         // 화면 엔진이 마지막으로 죽은 때(부팅 뒤 ms)
    private boolean webGone = false;
    private boolean camTold = false;          // 이어 넣기 안내를 이번 실행에서 했는지
    private String pickKind = "photo";        // 파일 창을 연 목적(다시 열렸을 때 어디로 안내할지)
    private File camFile = null;   // 카메라 임시 파일(앱 안). 찍기가 끝나면 갤러리에도 한 벌 저장한다
    private final ExecutorService pool = Executors.newFixedThreadPool(4);
    /** U-26: 지도 앱(네이버지도·TMAP·카카오맵)에서 공유로 받은 글. 화면이 takeShare()로 가져감 */
    private static String pendingShare = null;

    /** 회원 로그인: 폰 브라우저에서 fishmap://auth 로 돌아온 주소. 화면이 takeAuth()로 가져간다 */
    private static String pendingAuth = null;

    private void readShare(Intent it) {
        if (it == null) return;
        Uri back = it.getData();
        if (Intent.ACTION_VIEW.equals(it.getAction()) && back != null && "fishmap".equals(back.getScheme())) {
            if ("auth".equals(back.getHost())) pendingAuth = back.toString();
            return;
        }
        boolean send = Intent.ACTION_SEND.equals(it.getAction());
        if (!send && !Intent.ACTION_VIEW.equals(it.getAction())) return;
        final int no = ++shareNo;
        Uri file = null;
        try {
            Object o = send ? (Object) it.<android.os.Parcelable>getParcelableExtra(Intent.EXTRA_STREAM) : it.getData();
            if (o instanceof Uri) file = (Uri) o;
            android.content.ClipData clip = send && file == null ? it.getClipData() : null;   // 파일 주소를 여기에만 담는 앱도 있다
            if (clip != null && clip.getItemCount() > 0) file = clip.getItemAt(0).getUri();
        } catch (RuntimeException e) { return; }   // 다른 앱이 이상한 값을 넣어 보낸 경우
        if (file != null) { readShareFile(file, no); return; }
        if (!send) return;
        CharSequence sub = it.getCharSequenceExtra(Intent.EXTRA_SUBJECT), txt = it.getCharSequenceExtra(Intent.EXTRA_TEXT);   // 서식 있는 글(SpannableString)도 받는다
        String all = ((sub != null ? sub + "\n" : "") + (txt != null ? txt : "")).trim();
        if (!all.isEmpty()) pendingShare = all;
    }

    /** 백업 파일을 공유나 '열기'로 받음. 다른 앱이 넘긴 content 주소만 읽는다. 내용이 백업인지는 화면이 본다 */
    private static volatile int shareNo = 0;   // 늦게 읽힌 앞 파일이 뒤에 받은 것을 덮지 않게
    private void readShareFile(final Uri u, final int no) {
        if (!"content".equals(u.getScheme()) || (getPackageName() + ".cam").equals(u.getAuthority())) return;
        pool.execute(() -> {
            String t = "";
            try (InputStream in = getContentResolver().openInputStream(u)) {
                java.io.ByteArrayOutputStream o = new java.io.ByteArrayOutputStream();
                byte[] b = new byte[65536];
                int n;
                while (in != null && (n = in.read(b)) > 0 && o.size() < 30000000) o.write(b, 0, n);
                if (o.size() < 30000000) t = new String(o.toByteArray(), java.nio.charset.StandardCharsets.UTF_8);
            } catch (Exception | OutOfMemoryError e) { t = ""; }
            final String all = "\u0001file\n" + t;
            runOnUiThread(() -> { if (no != shareNo) return; pendingShare = all; if (web != null) web.evaluateJavascript("window.__shareIn && window.__shareIn()", null); });
        });
    }

    @Override
    protected void onNewIntent(Intent it) {
        super.onNewIntent(it);
        setIntent(it);
        readShare(it);
        if (pendingShare != null && web != null) web.evaluateJavascript("window.__shareIn && window.__shareIn()", null);
        if (pendingAuth != null && web != null) web.evaluateJavascript("window.__authIn && window.__authIn()", null);
    }

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        // 화면이 다시 만들어지거나(메모리 정리) 최근 앱에서 다시 열 때는 앞서 받은 공유를 또 열지 않는다
        if (savedInstanceState == null && (getIntent().getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) == 0) readShare(getIntent());
        if (savedInstanceState != null && pendingShare == null) pendingShare = savedInstanceState.getString("share");   // 화면이 가져가기 전에 앱이 정리됐던 공유
        assets = new WebViewAssetLoader.Builder()
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();

        web = new WebView(this);
        // 안드 15+(목표 36)는 화면이 상태 표시줄·아래 버튼 줄 밑까지 그려짐 → 그만큼 여백 (REQ-51)
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(0xFF0A1520);
        root.addView(web);
        setContentView(root);
        getWindow().setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(0xFF0A1520));   // 화면이 다시 만들어질 때 시작 그림이 상태 표시줄 뒤로 비치지 않게
        // REQ-73: 안드 13+는 새 뒤로가기 통로로 받음 (목표 36 + 안드 16 폰은 onBackPressed가 불리지 않음)
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::handleBack);
        }
        root.setOnApplyWindowInsetsListener((v, ins) -> {
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets b = ins.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(b.left, b.top, b.right, b.bottom);
                return WindowInsets.CONSUMED;
            }
            v.setPadding(ins.getSystemWindowInsetLeft(), ins.getSystemWindowInsetTop(), ins.getSystemWindowInsetRight(), ins.getSystemWindowInsetBottom());
            return ins.consumeSystemWindowInsets();
        });
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setGeolocationEnabled(true);
        s.setAllowFileAccess(false);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);

        web.addJavascriptInterface(new Bridge(), "AndroidBridge");

        web.setWebViewClient(new WebViewClient() {
            /** 메모리가 모자라 화면 엔진(렌더러)만 정리됐을 때: 앱까지 꺼지지 않게 화면을 새로 만든다. 기록·설정·낚시 중 상태는 저장돼 있다 */
            @Override
            public boolean onRenderProcessGone(WebView view, android.webkit.RenderProcessGoneDetail detail) {
                long now = android.os.SystemClock.elapsedRealtime();
                if (view != web || (lastGone > 0 && now - lastGone < 20000)) return false;   // 새로 만들자마자 또 죽으면 되풀이하지 않는다
                lastGone = now; webGone = true;
                if (fileCb != null) fileCb = null;   // 죽은 화면으로는 답을 보낼 수 없다
                ((android.view.ViewGroup) view.getParent()).removeView(view);
                view.destroy();
                recreate();
                return true;
            }
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
                return assets.shouldInterceptRequest(req.getUrl());
            }
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                Uri u = req.getUrl();
                if ("appassets.androidplatform.net".equals(u.getHost())) return false;
                // 바깥 링크는 브라우저로
                try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception ignored) {}
                return true;
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback cb) {
                if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
                        || checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED) {   // '대략적 위치'만 허용한 사람에게 매번 다시 묻지 않는다
                    cb.invoke(origin, true, false);
                } else {
                    pendingGeoCb = cb;
                    pendingGeoOrigin = origin;
                    if (!askingSafetyNotifications) requestLocationPermission();
                }
            }

            // 기록 불러오기(CSV): 파일 고르기 창. 시스템 문서 선택기라 저장공간 권한이 필요 없다.
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> cb, FileChooserParams params) {
                if (fileCb != null) fileCb.onReceiveValue(null);
                fileCb = cb;
                String acc = params == null || params.getAcceptTypes() == null ? "" : String.join(",", params.getAcceptTypes());
                pickKind = acc.contains("csv") ? "csv" : acc.contains("json") ? "bak" : "photo";
                if (params != null && params.isCaptureEnabled()) {   // r42: '카메라' 단추 — 폰 카메라 앱으로 바로 찍는다
                    try {
                        File dir = new File(getCacheDir(), "cam"); dir.mkdirs();
                        File[] old = dir.listFiles();   // 앞서 찍은 임시 사진이 쌓이지 않게(원본은 갤러리에 있다)
                        if (old != null) for (File x : old) if (System.currentTimeMillis() - x.lastModified() > 86400000L) x.delete();
                        File f = new File(dir, "fish_" + System.currentTimeMillis() + ".jpg");
                        camFile = f;
                        camUri = androidx.core.content.FileProvider.getUriForFile(MainActivity.this, getPackageName() + ".cam", f);
                        Intent cam = new Intent(android.provider.MediaStore.ACTION_IMAGE_CAPTURE);
                        cam.putExtra(android.provider.MediaStore.EXTRA_OUTPUT, camUri);
                        cam.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
                        startActivityForResult(cam, REQ_CAM);
                        return true;
                    } catch (Exception e) {
                        // 카메라 앱을 못 열면 아래 사진 고르기로 넘어간다
                    }
                }
                try {
                    Intent it = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                    it.addCategory(Intent.CATEGORY_OPENABLE);
                    it.setType(acc.contains("image") ? "image/*" : "*/*");   // 폰마다 CSV의 종류 이름이 달라(text/csv·ms-excel…) 다 보여 준다
                    if (params != null && params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) it.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);   // 사진 여러 장
                    startActivityForResult(it, REQ_FILE);
                } catch (Exception e) {
                    fileCb = null;
                    cb.onReceiveValue(null);
                    return false;
                }
                return true;
            }
        });

        if (savedInstanceState != null && savedInstanceState.getString("camFile") != null) camFile = new File(savedInstanceState.getString("camFile"));
        if (savedInstanceState != null) pickKind = savedInstanceState.getString("pickKind", "photo");
        if (savedInstanceState == null || web.restoreState(savedInstanceState) == null) web.loadUrl(START_URL);   // 되살릴 화면이 없으면 처음부터 연다
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] results) {
        super.onRequestPermissionsResult(code, perms, results);
        if (code == 7 && pendingGeoCb != null) {
            boolean ok = false;
            for (int r : results) if (r == PackageManager.PERMISSION_GRANTED) ok = true;
            pendingGeoCb.invoke(pendingGeoOrigin, ok, false);
            pendingGeoCb = null;
            if (safetyAfterLocation) requestSafetyPermission();
        }
        if (code == 8) {
            askingSafetyNotifications = false;
            safetyNotificationsChanged();
            final boolean granted = results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED;
            if (web != null) web.post(() -> web.evaluateJavascript("window.__safetyPermissionResult&&window.__safetyPermissionResult(" + granted + ")", null));
            if (pendingGeoCb != null) requestLocationPermission();
        }
    }

    private boolean askingSafetyNotifications, safetyAfterLocation;
    private void requestLocationPermission() {
        requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, 7);
    }
    private void requestSafetyPermission() {
        if (askingSafetyNotifications) return;
        safetyAfterLocation = pendingGeoCb != null;
        if (safetyAfterLocation) return;
        askingSafetyNotifications = true;
        requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, 8);
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        if (camFile != null) out.putString("camFile", camFile.getPath());
        out.putString("pickKind", pickKind);
        if (pendingShare != null && pendingShare.length() < 100000) out.putString("share", pendingShare);   // 큰 파일을 넣으면 앱을 내릴 때 멈춘다
        if (!webGone) web.saveState(out);
    }

    /** 화면이 다시 만들어질 때 앞 화면(위치 추적·타이머)과 받기 작업이 남아 겹쳐 돌지 않게 걷는다 */
    @Override
    protected void onDestroy() {
        pool.shutdownNow();
        if (!webGone && web != null) {
            webGone = true;
            if (web.getParent() != null) ((android.view.ViewGroup) web.getParent()).removeView(web);
            web.destroy();
        }
        super.onDestroy();
    }

    /** 뒤로가기(버튼·제스처): 열린 창이 있으면 화면이 닫고 true, 없으면 앱을 뒤로 보냄 (REQ-73) */
    private void handleBack() {
        web.evaluateJavascript("window.__onBack ? window.__onBack() : false", v -> {
            if (!"true".equals(v)) moveTaskToBack(true);
        });
    }

    /** 카메라로 찍은 원본을 갤러리(Pictures/바다흐름지도)에도 저장한다. Android 10(API 29) 이상은 권한이 필요 없다.
     *  9 이하는 저장 권한이 필요해 이번에는 건너뛴다(앱 안 기록 동작은 그대로). 실패해도 기록 만들기에는 영향 없음. */
    private void saveCameraOriginalToGallery(final File src) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q || src == null || !src.exists()) return;
        new Thread(() -> {
            Uri dst = null;
            try {
                android.content.ContentValues v = new android.content.ContentValues();
                v.put(android.provider.MediaStore.Images.Media.DISPLAY_NAME, src.getName());
                v.put(android.provider.MediaStore.Images.Media.MIME_TYPE, "image/jpeg");
                v.put(android.provider.MediaStore.Images.Media.RELATIVE_PATH, "Pictures/바다흐름지도");
                v.put(android.provider.MediaStore.Images.Media.IS_PENDING, 1);
                dst = getContentResolver().insert(android.provider.MediaStore.Images.Media.EXTERNAL_CONTENT_URI, v);
                if (dst == null) return;
                try (InputStream in = new FileInputStream(src); java.io.OutputStream out = getContentResolver().openOutputStream(dst)) {
                    if (out == null) { getContentResolver().delete(dst, null, null); return; }
                    byte[] buf = new byte[65536]; int n;
                    while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
                }
                v.clear();
                v.put(android.provider.MediaStore.Images.Media.IS_PENDING, 0);
                getContentResolver().update(dst, v, null, null);
            } catch (Exception e) {
                // 반쯤 쓴 항목은 지우고, 갤러리에는 원본이 없다고 알린다 (기록 자체는 남는다)
                try { if (dst != null) getContentResolver().delete(dst, null, null); } catch (Exception ignored) { }
                runOnUiThread(() -> android.widget.Toast.makeText(this, "원본 사진을 갤러리에 저장하지 못했어요", android.widget.Toast.LENGTH_LONG).show());
            }
        }).start();
    }

    @Override
    protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        if (fileCb == null && (code == REQ_CAM || code == REQ_FILE)) {   // 그사이 앱이 정리됐다: 화면이 기다리던 통로가 없다
            boolean picked = result == Activity.RESULT_OK && (code == REQ_FILE || (camFile != null && camFile.length() > 0));
            if (picked) {
                if (code == REQ_CAM) { pick().edit().putString("cam", camFile.getPath()).apply(); camTold = false; saveCameraOriginalToGallery(camFile); }
                pickLost = code == REQ_CAM ? "cam" : pickKind;
                if (web != null) web.evaluateJavascript("window.__pickLost&&window.__pickLost()", null);   // 화면이 아직 안 떴으면 뜬 뒤에 스스로 가져간다
            }
            camFile = null; return;
        }
        if (code == REQ_CAM && fileCb != null) {
            fileCb.onReceiveValue(result == Activity.RESULT_OK && camUri != null ? new Uri[]{camUri} : null);
            if (result == Activity.RESULT_OK && camFile != null) saveCameraOriginalToGallery(camFile);
            fileCb = null; camUri = null; camFile = null; return;
        }
        if (code != REQ_FILE || fileCb == null) return;
        Uri[] out = null;
        if (result == Activity.RESULT_OK && data != null) {
            android.content.ClipData many = data.getClipData();   // 여러 개를 고르면 여기로 온다
            if (many != null && many.getItemCount() > 0) {
                java.util.ArrayList<Uri> got = new java.util.ArrayList<>();
                for (int i = 0; i < many.getItemCount(); i++) if (many.getItemAt(i).getUri() != null) got.add(many.getItemAt(i).getUri());
                if (!got.isEmpty()) out = got.toArray(new Uri[0]);
            } else if (data.getData() != null) out = new Uri[]{data.getData()};
        }
        fileCb.onReceiveValue(out);
        fileCb = null;
    }

    private SharedPreferences pick() { return getSharedPreferences("fishmap_pick", Context.MODE_PRIVATE); }
    /** 이어받지 못한 사진(한 시간 안). 앱이 또 정리돼도 잊지 않게 자리를 저장해 둔다. 없으면 null */
    private File lostCam() {
        String p = pick().getString("cam", "");
        if (p.isEmpty()) return null;
        File f = new File(p);
        if (f.length() > 0 && System.currentTimeMillis() - f.lastModified() < 3600000L) return f;
        pick().edit().remove("cam").apply();
        return null;
    }

    @Override
    public void onBackPressed() {   // 안드 12 이하
        handleBack();
    }

    /** 화면(자바스크립트)에서 부르는 기능들 */
    // U-47 손전등: 앱이 뒤로 가면 꼭 끔 (배터리·안전)
    private boolean torchOn = false, torchWant = false;
    private final android.hardware.camera2.CameraManager.TorchCallback torchCb = new android.hardware.camera2.CameraManager.TorchCallback() {
        @Override public void onTorchModeChanged(String id, boolean enabled) {   // 앱이 켠 뒤 빠른 설정·카메라 앱이 끄거나 켜면 단추도 맞춘다
            if (!torchWant || torchOn == enabled || !id.equals(torchId())) return;
            torchOn = enabled;
            if (web != null) web.post(() -> web.evaluateJavascript("window.__torchIs&&window.__torchIs(" + enabled + ")", null));
        }
    };
    private void safetyNotificationsChanged() {
        if (web != null) web.post(() -> web.evaluateJavascript(
            "window.__safetyNotificationsChanged&&window.__safetyNotificationsChanged()", null));
    }
    @Override protected void onResume() {
        super.onResume();
        AlarmReceiver.rearm(this);
        safetyNotificationsChanged();
        try { ((android.hardware.camera2.CameraManager) getSystemService(Context.CAMERA_SERVICE)).registerTorchCallback(torchCb, new android.os.Handler(android.os.Looper.getMainLooper())); } catch (Exception ignored) { }
    }
    private String torchId() {
        try { android.hardware.camera2.CameraManager cm = (android.hardware.camera2.CameraManager) getSystemService(Context.CAMERA_SERVICE);
            for (String id : cm.getCameraIdList()) { Boolean f = cm.getCameraCharacteristics(id).get(android.hardware.camera2.CameraCharacteristics.FLASH_INFO_AVAILABLE);
                if (f != null && f) return id; }
        } catch (Exception ignored) { }
        return "";
    }
    @Override protected void onPause() {
        super.onPause();
        torchWant = false;
        try { ((android.hardware.camera2.CameraManager) getSystemService(Context.CAMERA_SERVICE)).unregisterTorchCallback(torchCb); } catch (Exception ignored) { }
        if (torchOn) { try { ((android.hardware.camera2.CameraManager) getSystemService(Context.CAMERA_SERVICE)).setTorchMode(torchId(), false); } catch (Exception ignored) { } torchOn = false;
            if (web != null) web.post(() -> web.evaluateJavascript("window.__torchOff&&window.__torchOff()", null)); }
    }
    class Bridge {
        private SharedPreferences prefs() { return getSharedPreferences("fishmap", Context.MODE_PRIVATE); }

        @JavascriptInterface public String locationGranted() {
            // WebView 위치 콜백(onGeolocationPermissionsShowPrompt)과 같은 기준: 둘 중 하나면 권한 창 없이 위치를 받는다
            return checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
                || checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED ? "yes" : "no";
        }

        /** 앱 버전 (진단용): "1.19 (20)" */
        @JavascriptInterface public String appVersion() {
            try { android.content.pm.PackageInfo pi = getPackageManager().getPackageInfo(getPackageName(), 0);
                @SuppressWarnings("deprecation") int vc = pi.versionCode; return pi.versionName + " (" + vc + ")"; } catch (Throwable e) { return "?"; }
        }
        /** 안전 알림: 알림 권한 확인(없으면 요청). "ok" / "asked"(지금 물어봄) / "off"(꺼져 있음) */
        @JavascriptInterface public boolean alarmPending(int id) {
            return AlarmReceiver.pending(MainActivity.this, id);
        }
        @JavascriptInterface public String notifyPrep() {
            String status = notifyStatus();
            if ("ask".equals(status)) {
                runOnUiThread(MainActivity.this::requestSafetyPermission);
                return "asked";
            }
            return status;
        }
        @JavascriptInterface public String notifyStatus() {
            AlarmReceiver.ensureChannel(MainActivity.this);
            if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                return "ask";
            }
            android.app.NotificationManager nm = (android.app.NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
            return nm.areNotificationsEnabled()
                && nm.getNotificationChannel(AlarmReceiver.CH).getImportance() != android.app.NotificationManager.IMPORTANCE_NONE
                ? "ok" : "off";
        }
        @JavascriptInterface public String scheduleAlarm(int id, String atMs, String title, String text, String untilMs) {
            try { return AlarmReceiver.schedule(MainActivity.this, id, Long.parseLong(atMs), title, text, Long.parseLong(untilMs)); } catch (Exception e) { return "err:" + e.getMessage(); }
        }
        @JavascriptInterface public void cancelAlarm(int id) { AlarmReceiver.cancel(MainActivity.this, id); }
        @JavascriptInterface public void dismissAlarm(int id) { AlarmReceiver.dismiss(MainActivity.this, id); }
        /** 정확한 시각 알람 허용 여부: "yes" / "no"(안드 12+에서 '알람 및 리마인더' 꺼짐) */
        @JavascriptInterface public String exactAlarmOk() {
            if (Build.VERSION.SDK_INT < 31) return "yes";
            android.app.AlarmManager am = (android.app.AlarmManager) getSystemService(Context.ALARM_SERVICE);
            return am.canScheduleExactAlarms() ? "yes" : "no";
        }
        @JavascriptInterface public void openExactAlarmSettings() {
            if (Build.VERSION.SDK_INT < 31) return;
            runOnUiThread(() -> { try { startActivity(new Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM, Uri.parse("package:" + getPackageName()))); } catch (Exception ignored) { } });
        }
        /** 이 앱의 알림 설정 열기 (알림 권한을 두 번 거절하면 권한 창이 더 뜨지 않는다) */
        @JavascriptInterface public void openNotifySettings() {
            runOnUiThread(() -> { try { startActivity(new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName())); } catch (Exception ignored) { } });
        }
        /** 이 앱의 정보 화면 열기 (위치 권한을 막아 두면 권한 창이 더 뜨지 않는다) */
        @JavascriptInterface public void openAppSettings() {
            runOnUiThread(() -> { try { startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName()))); } catch (Exception ignored) { } });
        }
        /** REQ-72: 길 안내 앱 열기 (tmap://, kakaomap://, nmap://). 앱이 없으면 Play 스토어 그 앱 페이지. 결과 "ok" / "store" / "err:…" */
        @JavascriptInterface public String openExt(final String url, final String pkg) {
            try {
                Intent it = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
                it.addCategory(Intent.CATEGORY_BROWSABLE); it.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(it); return "ok";
            } catch (android.content.ActivityNotFoundException e) {
                try { Intent m = new Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=" + pkg)); m.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK); startActivity(m); }
                catch (Exception e2) { try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("https://play.google.com/store/apps/details?id=" + pkg)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); } catch (Exception e3) { return "err:" + e3.getMessage(); } }
                return "store";
            } catch (Exception e) { return "err:" + e.getMessage(); }
        }
        /** REQ-72: 글 복사 (주소 복사 버튼) */
        @JavascriptInterface public void copyText(final String text) {
            runOnUiThread(() -> { try { android.content.ClipboardManager cm = (android.content.ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                cm.setPrimaryClip(android.content.ClipData.newPlainText("주소", text)); } catch (Exception ignored) { } });
        }
        /** 짧은 진동: "selection"은 탭·목록 선택, "done"은 저장·완료, 나머지는 일반 누름.
         *  물 차오름 경고는 이 길이 아니라 vibrate()로 따로 운다 — 아래 설명 참고. */
        @JavascriptInterface public void haptic(final String kind) {
            runOnUiThread(() -> { try {
                int feedback = HapticFeedbackConstants.VIRTUAL_KEY;
                if ("done".equals(kind) && Build.VERSION.SDK_INT >= 30) {
                    feedback = HapticFeedbackConstants.CONFIRM;
                } else if ("selection".equals(kind)) {
                    feedback = Build.VERSION.SDK_INT >= 34 ? HapticFeedbackConstants.SEGMENT_TICK
                            : HapticFeedbackConstants.CLOCK_TICK;
                }
                web.performHapticFeedback(feedback);
            } catch (Exception ignored) { } });
        }
        /** U-46 밤낚시: 화면 밝기 낮춤(켬) / 폰 설정대로(끔) — 권한 필요 없음 */
        @JavascriptInterface public void setNight(final boolean on) {
            runOnUiThread(() -> { try {
                android.view.WindowManager.LayoutParams lp = getWindow().getAttributes();
                lp.screenBrightness = on ? 0.12f : android.view.WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE;
                getWindow().setAttributes(lp);
            } catch (Exception ignored) { } });
        }
        /** U-30 물 차오름 경고: 긴 진동 패턴("700,300,700" ms) — VIBRATE 권한(일반 권한, 설치 때 자동 허용) */
        @JavascriptInterface public void vibrate(final String pattern) {
            runOnUiThread(() -> { try {
                String[] p = pattern.split(","); long[] w = new long[p.length + 1]; w[0] = 0;
                for (int i = 0; i < p.length; i++) w[i + 1] = Long.parseLong(p[i].trim());
                android.os.Vibrator v = Build.VERSION.SDK_INT >= 31
                        ? ((android.os.VibratorManager) getSystemService(Context.VIBRATOR_MANAGER_SERVICE)).getDefaultVibrator()
                        : (android.os.Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
                if (v != null) v.vibrate(android.os.VibrationEffect.createWaveform(w, -1));
            } catch (Exception ignored) { } });
        }
        /** U-47 손전등: 플래시 있는 카메라 id (없으면 "") */
        @JavascriptInterface public String torchOk() { return torchId(); }
        /** U-47 손전등 켜기/끄기 (CameraManager.setTorchMode — 카메라 권한 필요 없음, API 23+) → "ok" / "no" / "err:…" */
        @JavascriptInterface public String torch(boolean on) {
            try { String id = torchId(); if (id.isEmpty()) return "no";
                ((android.hardware.camera2.CameraManager) getSystemService(Context.CAMERA_SERVICE)).setTorchMode(id, on); torchOn = on; torchWant = on; return "ok";
            } catch (Exception e) { return "err:" + e.getMessage(); }
        }
        @JavascriptInterface public String getPref(String k) { return prefs().getString(k, ""); }
        /** 디스크에 실제로 적혔는지 돌려준다(저장 공간이 차면 false) */
        @JavascriptInterface public boolean setPref(String k, String v) {
            if ("wtDiff".equals(k)) { prefs().edit().putString(k, v).apply(); return true; }   // 지도를 움직일 때마다 적는 참고값은 기다리지 않는다
            String was = prefs().getString(k, null);
            if (prefs().edit().putString(k, v).commit()) return true;
            prefs().edit().putString(k, was).apply();   // 디스크에 못 적었으면 메모리 값도 되돌린다(null이면 지운다)
            return false;
        }

        /** 인터넷 주소 내용을 받아서 window.__nativeCb(id, 상태코드, 내용) 으로 돌려줌. maxAgeMin 동안은 저장된 것 사용 */
        @JavascriptInterface
        public void httpGet(final String url, final String cbId, final int maxAgeMin) {
            pool.execute(() -> {
                int code;
                String body;
                File cache = cacheFile(url);
                try {
                    long age = System.currentTimeMillis() - cache.lastModified();   // 폰 시계를 뒤로 돌리면 음수가 된다 → 새로 묻는다
                    if (maxAgeMin > 0 && cache.exists() && age >= 0 && age < maxAgeMin * 60000L) {
                        // 2000000 + 경과 분 = '기간 안의 저장본'이라는 표시 (진단·빈 대답 재확인용)
                        code = 2000000 + (int) (age / 60000L);
                        body = read(new FileInputStream(cache));
                    } else {
                        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                        c.setConnectTimeout(15000);
                        c.setReadTimeout(30000);
                        final long until = android.os.SystemClock.elapsedRealtime() + 120000;   // 조금씩만 오는 응답이 통로 4개를 붙잡지 않게 모두 합쳐 2분까지만
                        c.setRequestProperty("Accept", "application/json");
                        code = c.getResponseCode();
                        InputStream in = code >= 400 ? c.getErrorStream() : c.getInputStream();
                        try { body = in == null ? "" : read(in, until); } catch (Exception e) { c.disconnect(); throw e; }
                        // 중계 서버가 원본에서 받은 지 얼마나 됐는지(Age)를 조류 예보의 저장 시각에 반영하고, 원본 장애로 준 옛 저장본(OLD)은 옛것으로 알린다
                        long ageSec = code == 200 ? Math.max(0, c.getHeaderFieldInt("Age", 0)) : 0;
                        boolean old = "OLD".equals(c.getHeaderField("X-Cache"));
                        if (code == 200 && maxAgeMin > 0) saveCache(cache, body, old || url.contains("/roms/") ? ageSec : 0);
                        if (code == 200 && old) code = 1000 + (int) Math.min(Math.max(1, ageSec / 60), 500000L);
                        c.disconnect();
                    }
                } catch (Exception e) {
                    // 인터넷이 안 될 때(갯바위 등): 오래됐더라도 저장된 자료가 있으면 그걸 사용
                    String stale = null;
                    try { if (cache.exists()) stale = read(new FileInputStream(cache)); } catch (Exception ignored) {}
                    // 1000 + 경과 분 = '오래된 저장 자료'라는 표시 (화면에서 "N시간 전 받음" 표시용)
                    if (stale != null) {
                        long ageMin = Math.max(1, (System.currentTimeMillis() - cache.lastModified()) / 60000L);
                        code = 1000 + (int) Math.min(ageMin, 500000L);
                        body = stale;
                    }
                    else { code = -1; body = String.valueOf(e.getMessage()); }
                }
                final String js = "window.__nativeCb(" + JSONObject.quote(cbId) + "," + code + "," + JSONObject.quote(body) + ")";
                web.post(() -> web.evaluateJavascript(js, null));
            });
        }

        @JavascriptInterface
        public void dropCache(String url) { cacheFile(url).delete(); }

        /** 카메라·파일 창을 연 동안 앱이 정리돼 넘기지 못한 것이 있으면 "cam"/"photo"/"csv"/"bak"을 한 번 알려 준다. 없으면 "" */
        @JavascriptInterface public String takePickLost() {
            String w = pickLost; pickLost = "";
            if ("cam".equals(w) || (w.isEmpty() && !camTold && lostCam() != null)) { if (camTold) return ""; camTold = true; return "cam"; }
            return w;
        }
        /** 그때 찍은 사진(JPEG)을 base64로 넘긴다. 없거나 못 읽으면 "". 화면이 받았다고 알릴 때(lostPhotoDone)까지 남겨 둔다 */
        @JavascriptInterface public String lostPhoto() {
            File f = lostCam();
            if (f == null) return "";
            try { return android.util.Base64.encodeToString(java.nio.file.Files.readAllBytes(f.toPath()), android.util.Base64.NO_WRAP); }
            catch (Exception | OutOfMemoryError e) { return ""; }
        }

        @JavascriptInterface public void lostPhotoDone() { pick().edit().remove("cam").apply(); }

        /** U-26: 받은 공유 글을 한 번 넘겨주고 비움 (없으면 "") */
        @JavascriptInterface
        public String takeAuth() { String t = pendingAuth; pendingAuth = null; return t == null ? "" : t; }

        @JavascriptInterface
        public String takeShare() { String t = pendingShare; pendingShare = null; return t == null ? "" : t; }

        /** U-26: 짧은 링크(naver.me·tmap.life 등)를 끝까지 따라감 → {"chain":[주소들],"body":"마지막 쪽 앞부분"} 을 window.__nativeCb 로 */
        @JavascriptInterface
        public void resolveUrl(final String start, final String cbId) {
            pool.execute(() -> {
                int code = 200;
                String out;
                try {
                    org.json.JSONArray chain = new org.json.JSONArray();
                    String u = start, body = "";
                    for (int hop = 0; hop < 8; hop++) {
                        if (!u.startsWith("http://") && !u.startsWith("https://")) break;
                        chain.put(u);
                        HttpURLConnection c = (HttpURLConnection) new URL(u).openConnection();
                        c.setInstanceFollowRedirects(false);
                        c.setConnectTimeout(10000);
                        c.setReadTimeout(15000);
                        c.setRequestProperty("User-Agent", "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36");
                        int rc = c.getResponseCode();
                        String loc = c.getHeaderField("Location");
                        if (rc >= 300 && rc < 400 && loc != null) { u = new URL(new URL(u), loc).toString(); c.disconnect(); continue; }
                        InputStream in = rc >= 400 ? c.getErrorStream() : c.getInputStream();
                        body = in == null ? "" : read(in);
                        c.disconnect();
                        break;
                    }
                    JSONObject o = new JSONObject();
                    o.put("chain", chain);
                    o.put("body", body.length() > 60000 ? body.substring(0, 60000) : body);
                    out = o.toString();
                } catch (Exception e) { code = -1; out = String.valueOf(e.getMessage()); }
                final String js = "window.__nativeCb(" + JSONObject.quote(cbId) + "," + code + "," + JSONObject.quote(out) + ")";
                web.post(() -> web.evaluateJavascript(js, null));
            });
        }

        /** 즐겨찾기 백업 글을 카톡·메모 등으로 보내기 */
        @JavascriptInterface
        public String shareText(final String text) { return sendText(text, "보내기", "바다흐름지도.txt"); }

        /** 다른 앱에 넘길 파일 자리. 보낼 때마다 따로 둔다(받는 앱이 앞 파일을 아직 읽는 중일 수 있다). 하루 지난 것은 지운다 */
        private File shareFile(String name) {
            File dir = new File(getCacheDir(), "share");
            if (!dir.isDirectory() && !dir.mkdirs()) return null;
            File[] old = dir.listFiles();
            if (old != null) for (File x : old) if (System.currentTimeMillis() - x.lastModified() > 86400000L) {
                File[] in = x.listFiles();
                if (in != null) for (File y : in) y.delete();
                x.delete();
            }
            File one = new File(dir, String.valueOf(System.currentTimeMillis()));
            if (!one.mkdirs()) return null;
            return new File(one, name.replaceAll("[\\\\/:*?\"<>|]", "_"));
        }

        /** 기록 사진 한 장(JPEG, base64)을 다른 앱으로 보낸다. 화면이 새로 그린 그림이라 촬영 위치 정보가 없다. 결과 "ok" / "err:…" */
        @JavascriptInterface
        public String sendPhoto(final String b64, final String name) {
            try {
                File f = shareFile(name);
                if (f == null) return "err:folder";
                try (java.io.OutputStream o = new java.io.FileOutputStream(f)) { o.write(android.util.Base64.decode(b64, android.util.Base64.DEFAULT)); }
                Uri u = androidx.core.content.FileProvider.getUriForFile(MainActivity.this, getPackageName() + ".cam", f);
                Intent i = new Intent(Intent.ACTION_SEND).setType("image/jpeg").putExtra(Intent.EXTRA_STREAM, u);
                i.setClipData(android.content.ClipData.newRawUri(name, u));
                i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                startActivity(Intent.createChooser(i, "사진 보내기").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                return "ok";
            } catch (Exception e) { return "err:" + e.getMessage(); }
        }

        /** 글을 다른 앱으로 보낸다. title = 앱 고르는 창 제목, name = 파일로 보낼 때 이름.
         *  안드로이드는 앱 사이에 큰 글을 넘기지 못한다(모두 합쳐 약 1MB). 길면 파일로 보낸다. 결과 "ok"(글) / "file"(파일) / "err:…" */
        @JavascriptInterface
        public String sendText(final String text, final String title, final String name) {
            try {
                Intent i = new Intent(Intent.ACTION_SEND);
                boolean big = name.endsWith(".csv") || text.length() > 50000 || name.endsWith(".json") && text.length() > 3000;   // 긴 백업 글은 메신저가 접거나 자른다. 표는 짧아도 파일이어야 표 앱이 연다
                if (big) {
                    File f = shareFile(name);
                    if (f == null) return "err:folder";
                    try (java.io.OutputStream o = new java.io.FileOutputStream(f)) { o.write(text.getBytes(java.nio.charset.StandardCharsets.UTF_8)); }
                    Uri u = androidx.core.content.FileProvider.getUriForFile(MainActivity.this, getPackageName() + ".cam", f);
                    i.setType(name.endsWith(".csv") ? "text/*" : name.endsWith(".json") ? "application/json" : "text/plain");
                    i.putExtra(Intent.EXTRA_STREAM, u);
                    i.setClipData(android.content.ClipData.newRawUri(name, u));
                    i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                } else {
                    i.setType("text/plain");
                    i.putExtra(Intent.EXTRA_TEXT, text);
                }
                i.putExtra(Intent.EXTRA_SUBJECT, name.replaceAll("\\.[a-z]+$", ""));
                startActivity(Intent.createChooser(i, title).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                return big ? "file" : "ok";
            } catch (Exception e) { return "err:" + e.getMessage(); }
        }

        /** 지난 자료 청소: rules = "roms:11520,tide:2880,wind:4320,misc:43200,legacy:0" (종류:보관 분). 결과 "지운 개수,바이트" */
        @JavascriptInterface
        public String cleanCache(String rules) {
            java.util.Map<String, Long> keep = new java.util.HashMap<>();
            for (String r : rules.split(",")) { String[] kv = r.split(":"); if (kv.length == 2) try { keep.put(kv[0].trim(), Long.parseLong(kv[1].trim())); } catch (Exception ignored) {} }
            File[] fs = new File(getCacheDir(), "http").listFiles();
            int n = 0; long bytes = 0; long now = System.currentTimeMillis();
            if (fs != null) for (File f : fs) {
                String nm = f.getName(); int u = nm.indexOf('_');
                String cat = u > 0 ? nm.substring(0, u) : "legacy";
                Long k = keep.get(cat); if (k == null) k = keep.get("misc"); if (k == null) continue;
                if (now - f.lastModified() > k * 60000L) { long len = f.length(); if (f.delete()) { n++; bytes += len; } }
            }
            return n + "," + bytes;
        }

        @JavascriptInterface
        public void clearCache() {
            File[] fs = new File(getCacheDir(), "http").listFiles();
            if (fs != null) for (File f : fs) f.delete();
        }
    }

    private File cacheFile(String url) {
        File dir = new File(getCacheDir(), "http");
        dir.mkdirs();
        try {
            // 종류별 이름표 → 지난 자료 청소 때 종류마다 보관 기간을 다르게
            String cat = url.contains("/roms/") ? "roms" : url.contains("tideFcst") ? "tide" : url.contains("VilageFcst") ? "wind" : "misc";
            MessageDigest md = MessageDigest.getInstance("SHA-1");
            StringBuilder sb = new StringBuilder();
            for (byte b : md.digest(url.getBytes(StandardCharsets.UTF_8))) sb.append(String.format("%02x", b));
            return new File(dir, cat + "_" + sb);
        } catch (Exception e) {
            return new File(dir, "misc_" + Integer.toHexString(url.hashCode()));
        }
    }

    /** 받은 자료를 저장한다. 저장 공간이 모자라 실패해도 받은 답은 그대로 쓰고, 앞서 저장한 것도 망가뜨리지 않는다 */
    private static void saveCache(File cache, String body, long ageSec) {
        File tmp = null;
        try {
            tmp = File.createTempFile("tmp_", null, cache.getParentFile());
            try (FileOutputStream o = new FileOutputStream(tmp)) { o.write(body.getBytes(StandardCharsets.UTF_8)); }
            if (ageSec > 0) tmp.setLastModified(System.currentTimeMillis() - ageSec * 1000L);   // 바꿔 끼우기 전에 적어, 실패하면 앞 저장본의 나이가 바뀌지 않게
            if (tmp.renameTo(cache)) tmp = null;
        } catch (Exception ignored) {
        } finally { if (tmp != null) tmp.delete(); }
    }

    private static String read(InputStream in) throws Exception { return read(in, Long.MAX_VALUE); }

    /** until(부팅 뒤 ms)을 넘기면 그만 받는다 */
    private static String read(InputStream in, long until) throws Exception {
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        byte[] buf = new byte[16384];
        int n;
        while ((n = in.read(buf)) > 0) {
            bo.write(buf, 0, n);
            if (android.os.SystemClock.elapsedRealtime() > until) throw new java.net.SocketTimeoutException("too slow");
        }
        in.close();
        return bo.toString("UTF-8");
    }
}
