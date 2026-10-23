package com.adblyap.browser;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.webkit.CookieManager;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebStorage;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.PopupMenu;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

import androidx.webkit.ScriptHandler;
import androidx.webkit.WebViewCompat;
import androidx.webkit.WebViewFeature;

import org.json.JSONArray;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.CopyOnWriteArraySet;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;

/** AdBlyap: navegador ligero con bloqueo de anuncios y rastreadores integrado. */
public class MainActivity extends Activity {

    private static final int BG = 0xFF0E1016, PANEL = 0xFF151823, CARD = 0xFF1C2030;
    private static final int TEXT = 0xFFE9EBF5, MUTED = 0xFF8B90A6, ACCENT = 0xFF7C5CF0, OK = 0xFF34D399;
    private static final String HOME = "https://duckduckgo.com/";

    private final Handler ui = new Handler(Looper.getMainLooper());
    private final Blocker blocker = new Blocker();
    private final Set<String> whitelist = new CopyOnWriteArraySet<>();
    private final AtomicInteger blockedPage = new AtomicInteger();
    private final AtomicLong blockedTotal = new AtomicLong();
    private final List<ScriptHandler> handlers = new ArrayList<>();

    private SharedPreferences sp;
    private volatile boolean globalOn = true;
    private volatile String pageHost = "";
    private boolean docStartOk = false;
    private String cosmeticJs = "", youtubeJs = "";

    private WebView web;
    private EditText urlBox;
    private TextView shield;
    private ProgressBar progress;
    private LinearLayout browserLayout;
    private FrameLayout fullHolder;
    private View customView;
    private WebChromeClient.CustomViewCallback customCb;

    private final Runnable counterTick = new Runnable() {
        @Override public void run() { refreshShield(); }
    };

    // ------------------------------------------------------------------ ciclo de vida

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        sp = getSharedPreferences("adblyap", MODE_PRIVATE);
        globalOn = sp.getBoolean("on", true);
        whitelist.addAll(sp.getStringSet("wl", new HashSet<String>()));
        blockedTotal.set(sp.getLong("total", 0));
        cosmeticJs = readAsset("cosmetic.js");
        youtubeJs = readAsset("youtube.js");

        new Thread(new Runnable() {
            @Override public void run() {
                try (InputStream h = getAssets().open("hosts.txt");
                     InputStream p = getAssets().open("hostpaths.txt")) {
                    blocker.load(h, p);
                } catch (Exception e) {
                    blocker.markReady();
                }
            }
        }, "adblyap-load").start();

        buildUi();
        configureWebView();
        registerScripts();

        String start = HOME;
        Uri data = getIntent() != null ? getIntent().getData() : null;
        if (data != null) start = data.toString();
        web.loadUrl(start);
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        Uri d = intent.getData();
        if (d != null) web.loadUrl(d.toString());
    }

    @Override protected void onResume() { super.onResume(); web.onResume(); }

    @Override
    protected void onPause() {
        web.onPause();
        sp.edit().putLong("total", blockedTotal.get()).apply();
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        ui.removeCallbacksAndMessages(null);
        if (web != null) {
            ViewGroup parent = (ViewGroup) web.getParent();
            if (parent != null) parent.removeView(web);
            web.destroy();
        }
        super.onDestroy();
    }

    @Override
    public void onBackPressed() {
        if (customView != null) {
            hideCustomView();
        } else if (web.canGoBack()) {
            web.goBack();
        } else {
            super.onBackPressed();
        }
    }

    // ------------------------------------------------------------------ interfaz

    private int dp(int v) {
        return (int) (v * getResources().getDisplayMetrics().density + 0.5f);
    }

    private GradientDrawable rounded(int color, int radiusDp) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(dp(radiusDp));
        return g;
    }

    private TextView navButton(String label, View.OnClickListener l) {
        TextView t = new TextView(this);
        t.setText(label);
        t.setTextColor(TEXT);
        t.setTextSize(20);
        t.setGravity(Gravity.CENTER);
        t.setPadding(0, dp(12), 0, dp(12));
        t.setOnClickListener(l);
        t.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        return t;
    }

    private void buildUi() {
        FrameLayout rootFrame = new FrameLayout(this);
        rootFrame.setBackgroundColor(BG);

        browserLayout = new LinearLayout(this);
        browserLayout.setOrientation(LinearLayout.VERTICAL);
        browserLayout.setBackgroundColor(BG);

        // barra superior
        LinearLayout top = new LinearLayout(this);
        top.setOrientation(LinearLayout.HORIZONTAL);
        top.setGravity(Gravity.CENTER_VERTICAL);
        top.setBackgroundColor(PANEL);
        top.setPadding(dp(10), dp(8), dp(10), dp(8));

        ImageView logo = new ImageView(this);
        logo.setImageResource(R.mipmap.ic_launcher);
        top.addView(logo, new LinearLayout.LayoutParams(dp(30), dp(30)));

        urlBox = new EditText(this);
        urlBox.setSingleLine(true);
        urlBox.setHint("Buscar o escribir dirección");
        urlBox.setHintTextColor(MUTED);
        urlBox.setTextColor(TEXT);
        urlBox.setTextSize(14);
        urlBox.setBackground(rounded(CARD, 20));
        urlBox.setPadding(dp(14), dp(9), dp(14), dp(9));
        urlBox.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        urlBox.setImeOptions(EditorInfo.IME_ACTION_GO);
        urlBox.setSelectAllOnFocus(true);
        LinearLayout.LayoutParams ulp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        ulp.setMargins(dp(8), 0, dp(8), 0);
        top.addView(urlBox, ulp);
        urlBox.setOnEditorActionListener(new TextView.OnEditorActionListener() {
            @Override
            public boolean onEditorAction(TextView v, int actionId, KeyEvent e) {
                boolean enter = e != null && e.getKeyCode() == KeyEvent.KEYCODE_ENTER
                        && e.getAction() == KeyEvent.ACTION_DOWN;
                if (actionId == EditorInfo.IME_ACTION_GO || enter) {
                    go(urlBox.getText().toString());
                    return true;
                }
                return false;
            }
        });

        shield = new TextView(this);
        shield.setTextSize(13);
        shield.setTypeface(null, android.graphics.Typeface.BOLD);
        shield.setGravity(Gravity.CENTER);
        shield.setPadding(dp(12), dp(8), dp(12), dp(8));
        shield.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { toggleSite(); }
        });
        top.addView(shield, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        browserLayout.addView(top, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progress.setMax(100);
        progress.getProgressDrawable().setColorFilter(ACCENT, android.graphics.PorterDuff.Mode.SRC_IN);
        progress.setVisibility(View.INVISIBLE);
        browserLayout.addView(progress, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(3)));

        web = new WebView(this);
        web.setBackgroundColor(BG);
        browserLayout.addView(web, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        // barra inferior
        LinearLayout bottom = new LinearLayout(this);
        bottom.setOrientation(LinearLayout.HORIZONTAL);
        bottom.setBackgroundColor(PANEL);
        bottom.addView(navButton("\u25C0", new View.OnClickListener() {
            @Override public void onClick(View v) { if (web.canGoBack()) web.goBack(); }
        }));
        bottom.addView(navButton("\u25B6", new View.OnClickListener() {
            @Override public void onClick(View v) { if (web.canGoForward()) web.goForward(); }
        }));
        bottom.addView(navButton("\u2302", new View.OnClickListener() {
            @Override public void onClick(View v) { web.loadUrl(HOME); }
        }));
        bottom.addView(navButton("\u27F3", new View.OnClickListener() {
            @Override public void onClick(View v) { web.reload(); }
        }));
        bottom.addView(navButton("\u22EE", new View.OnClickListener() {
            @Override public void onClick(View v) { showMenu(v); }
        }));
        browserLayout.addView(bottom, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        rootFrame.addView(browserLayout, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        fullHolder = new FrameLayout(this);
        fullHolder.setBackgroundColor(Color.BLACK);
        fullHolder.setVisibility(View.GONE);
        rootFrame.addView(fullHolder, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        setContentView(rootFrame);
        refreshShield();
    }

    private void refreshShield() {
        String label;
        int color;
        if (!globalOn) {
            label = "OFF";
            color = MUTED;
        } else if (isWhitelisted(pageHost)) {
            label = "\u23F8 Pausado";
            color = MUTED;
        } else {
            label = "\uD83D\uDEE1 " + blockedPage.get();
            color = OK;
        }
        shield.setText(label);
        shield.setTextColor(color);
        shield.setBackground(rounded(CARD, 20));
    }

    private void scheduleCounter() {
        ui.removeCallbacks(counterTick);
        ui.postDelayed(counterTick, 150);
    }

    // ------------------------------------------------------------------ navegación

    private void go(String input) {
        String url = toUrl(input);
        if (url == null) return;
        web.loadUrl(url);
        web.requestFocus();
        InputMethodManager imm = (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
        if (imm != null) imm.hideSoftInputFromWindow(urlBox.getWindowToken(), 0);
    }

    static String toUrl(String in) {
        if (in == null) return null;
        in = in.trim();
        if (in.isEmpty()) return null;
        if (in.matches("^[a-zA-Z][a-zA-Z0-9+.\\-]*://.*")) return in;
        if (!in.contains(" ") && in.contains(".")) return "https://" + in;
        return "https://duckduckgo.com/?q=" + Uri.encode(in);
    }

    private static String normHost(String h) {
        if (h == null) return "";
        h = h.toLowerCase(Locale.ROOT);
        return h.startsWith("www.") ? h.substring(4) : h;
    }

    private static String hostOf(String url) {
        try {
            String h = Uri.parse(url).getHost();
            return h == null ? "" : h;
        } catch (Exception e) {
            return "";
        }
    }

    private boolean isWhitelisted(String host) {
        return whitelist.contains(normHost(host));
    }

    private void toggleSite() {
        String h = normHost(pageHost);
        if (h.isEmpty()) return;
        if (!whitelist.remove(h)) whitelist.add(h);
        saveSettings();
        registerScripts();
        web.reload();
        refreshShield();
        Toast.makeText(this, isWhitelisted(h) ? "Protección pausada en " + h
                : "Protección activada en " + h, Toast.LENGTH_SHORT).show();
    }

    private void saveSettings() {
        sp.edit().putBoolean("on", globalOn)
                .putStringSet("wl", new HashSet<>(whitelist)).apply();
    }

    private void showMenu(View anchor) {
        PopupMenu pm = new PopupMenu(this, anchor);
        String h = normHost(pageHost);
        pm.getMenu().add(0, 1, 0, isWhitelisted(h) ? "Reanudar protección en este sitio"
                : "Pausar protección en este sitio").setEnabled(!h.isEmpty());
        pm.getMenu().add(0, 2, 1, globalOn ? "Desactivar AdBlyap" : "Activar AdBlyap");
        pm.getMenu().add(0, 3, 2, "Borrar datos de navegación");
        pm.getMenu().add(0, 4, 3, "Total bloqueado: " + blockedTotal.get()).setEnabled(false);
        pm.getMenu().add(0, 5, 4, "Acerca de");
        pm.setOnMenuItemClickListener(new PopupMenu.OnMenuItemClickListener() {
            @Override
            public boolean onMenuItemClick(android.view.MenuItem it) {
                switch (it.getItemId()) {
                    case 1: toggleSite(); break;
                    case 2:
                        globalOn = !globalOn;
                        saveSettings();
                        registerScripts();
                        web.reload();
                        refreshShield();
                        break;
                    case 3:
                        web.clearCache(true);
                        web.clearHistory();
                        CookieManager.getInstance().removeAllCookies(null);
                        WebStorage.getInstance().deleteAllData();
                        Toast.makeText(MainActivity.this, "Datos borrados", Toast.LENGTH_SHORT).show();
                        break;
                    case 5:
                        Toast.makeText(MainActivity.this, "AdBlyap · " + blocker.size()
                                + " dominios bloqueados", Toast.LENGTH_LONG).show();
                        break;
                    default: break;
                }
                return true;
            }
        });
        pm.show();
    }

    // ------------------------------------------------------------------ WebView

    private void configureWebView() {
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setSupportMultipleWindows(false);
        s.setJavaScriptCanOpenWindowsAutomatically(false);   // sin pop-ups automáticos
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setBuiltInZoomControls(true);
        s.setDisplayZoomControls(false);
        s.setUseWideViewPort(true);
        s.setLoadWithOverviewMode(true);
        s.setUserAgentString(s.getUserAgentString().replace("; wv", ""));
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, false);

        web.setDownloadListener(new android.webkit.DownloadListener() {
            @Override
            public void onDownloadStart(String url, String ua, String cd, String mime, long len) {
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
                } catch (Exception ignored) { }
            }
        });

        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                if (!globalOn || r.isForMainFrame()) return null;
                Uri u = r.getUrl();
                String scheme = u.getScheme();
                if (!"http".equals(scheme) && !"https".equals(scheme)) return null;
                String host = u.getHost();
                if (host == null) return null;
                String ph = pageHost;
                if (isWhitelisted(ph)) return null;
                if (blocker.shouldBlock(u.toString(), host, ph)) {
                    blockedPage.incrementAndGet();
                    blockedTotal.incrementAndGet();
                    scheduleCounter();
                    return new WebResourceResponse("text/plain", "UTF-8", 204, "No Content",
                            new HashMap<String, String>(), new ByteArrayInputStream(new byte[0]));
                }
                return null;
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                String scheme = u.getScheme();
                if (scheme == null) return true;
                if ("http".equals(scheme) || "https".equals(scheme)) {
                    // redirecciones a dominios de anuncios sin que el usuario toque nada
                    if (globalOn && !r.hasGesture() && !isWhitelisted(pageHost)
                            && blocker.isAdHost(u.getHost())) {
                        blockedPage.incrementAndGet();
                        blockedTotal.incrementAndGet();
                        scheduleCounter();
                        return true;
                    }
                    return false;
                }
                if ("mailto".equals(scheme) || "tel".equals(scheme) || "sms".equals(scheme)) {
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, u));
                    } catch (Exception ignored) { }
                }
                return true;   // intent:, market:, esquemas raros → ignorados
            }

            @Override
            public void onPageStarted(WebView v, String url, android.graphics.Bitmap icon) {
                pageHost = hostOf(url);
                blockedPage.set(0);
                if (!urlBox.hasFocus()) urlBox.setText(url);
                progress.setVisibility(View.VISIBLE);
                refreshShield();
                if (!docStartOk) injectFallback(url);
            }

            @Override
            public void onPageFinished(WebView v, String url) {
                progress.setVisibility(View.INVISIBLE);
                if (!urlBox.hasFocus()) urlBox.setText(url);
                if (!docStartOk) injectFallback(url);
                refreshShield();
            }

            @Override
            public void doUpdateVisitedHistory(WebView v, String url, boolean isReload) {
                pageHost = hostOf(url);
                if (!urlBox.hasFocus()) urlBox.setText(url);
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onProgressChanged(WebView v, int p) {
                progress.setProgress(p);
            }

            @Override
            public void onShowCustomView(View view, CustomViewCallback cb) {
                if (customView != null) {
                    cb.onCustomViewHidden();
                    return;
                }
                customView = view;
                customCb = cb;
                browserLayout.setVisibility(View.GONE);
                fullHolder.addView(view, new FrameLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
                fullHolder.setVisibility(View.VISIBLE);
                getWindow().getDecorView().setSystemUiVisibility(
                        View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                                | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
            }

            @Override
            public void onHideCustomView() {
                hideCustomView();
            }
        });
    }

    private void hideCustomView() {
        if (customView == null) return;
        fullHolder.removeView(customView);
        fullHolder.setVisibility(View.GONE);
        customView = null;
        browserLayout.setVisibility(View.VISIBLE);
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_VISIBLE);
        if (customCb != null) customCb.onCustomViewHidden();
        customCb = null;
    }

    // ------------------------------------------------------------------ scripts

    /** Registra los scripts de ocultado/YouTube para que corran antes que los de la página. */
    private void registerScripts() {
        for (ScriptHandler h : handlers) {
            try { h.remove(); } catch (Exception ignored) { }
        }
        handlers.clear();
        docStartOk = false;
        if (!WebViewFeature.isFeatureSupported(WebViewFeature.DOCUMENT_START_SCRIPT)) return;
        try {
            Set<String> all = new HashSet<>(Arrays.asList("*"));
            Set<String> yt = new HashSet<>(Arrays.asList(
                    "https://www.youtube.com", "https://m.youtube.com",
                    "https://music.youtube.com", "https://youtube.com"));
            handlers.add(WebViewCompat.addDocumentStartJavaScript(web, fill(cosmeticJs), all));
            handlers.add(WebViewCompat.addDocumentStartJavaScript(web, fill(youtubeJs), yt));
            docStartOk = true;
        } catch (Exception e) {
            docStartOk = false;
        }
    }

    private String fill(String js) {
        String wl = new JSONArray(new ArrayList<>(whitelist)).toString();
        return js.replace("__WL__", wl).replace("__ON__", String.valueOf(globalOn));
    }

    /** WebView antiguos sin DOCUMENT_START_SCRIPT: inyección tardía. */
    private void injectFallback(String url) {
        if (!globalOn) return;
        web.evaluateJavascript(fill(cosmeticJs), null);
        String h = hostOf(url);
        if (h.endsWith("youtube.com")) web.evaluateJavascript(fill(youtubeJs), null);
    }

    private String readAsset(String name) {
        try (InputStream in = getAssets().open(name)) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            return new String(out.toByteArray(), StandardCharsets.UTF_8);
        } catch (Exception e) {
            return "";
        }
    }
}
