package com.adblyap.browser;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.Locale;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * Motor de bloqueo de AdBlyap. Sin dependencias de Android.
 *
 * Los dominios se guardan como hashes de 64 bits en arrays ordenados (≈1,5 MB para
 * 160 000 dominios) y se consultan por sufijo: bloquear "ads.com" bloquea "x.y.ads.com".
 */
public final class Blocker {

    private long[] all = new long[0];      // dominios bloqueados en cualquier contexto
    private long[] third = new long[0];    // dominios bloqueados solo como tercero
    private final HashMap<String, ArrayList<String>> paths = new HashMap<>();
    private final CountDownLatch ready = new CountDownLatch(1);

    // ------------------------------------------------------------------ carga

    public void load(InputStream hosts, InputStream hostPaths) throws IOException {
        try {
            long[] a = new long[1 << 17];
            long[] t = new long[1 << 12];
            int na = 0, nt = 0;
            try (BufferedReader r = new BufferedReader(new InputStreamReader(hosts, StandardCharsets.UTF_8))) {
                String line;
                while ((line = r.readLine()) != null) {
                    line = line.trim();
                    if (line.isEmpty()) continue;
                    boolean isThird = line.startsWith("3 ");
                    if (isThird) line = line.substring(2).trim();
                    long h = hash(line, 0, line.length());
                    if (isThird) {
                        if (nt == t.length) t = Arrays.copyOf(t, nt * 2);
                        t[nt++] = h;
                    } else {
                        if (na == a.length) a = Arrays.copyOf(a, na * 2);
                        a[na++] = h;
                    }
                }
            }
            a = Arrays.copyOf(a, na);
            t = Arrays.copyOf(t, nt);
            Arrays.sort(a);
            Arrays.sort(t);

            HashMap<String, ArrayList<String>> p = new HashMap<>();
            if (hostPaths != null) {
                try (BufferedReader r = new BufferedReader(new InputStreamReader(hostPaths, StandardCharsets.UTF_8))) {
                    String line;
                    while ((line = r.readLine()) != null) {
                        line = line.trim();
                        int slash = line.indexOf('/');
                        if (slash <= 0) continue;
                        String host = line.substring(0, slash).toLowerCase(Locale.ROOT);
                        String path = line.substring(slash);
                        ArrayList<String> l = p.get(host);
                        if (l == null) {
                            l = new ArrayList<>(2);
                            p.put(host, l);
                        }
                        l.add(path);
                    }
                }
            }
            synchronized (this) {
                all = a;
                third = t;
                paths.clear();
                paths.putAll(p);
            }
        } finally {
            ready.countDown();
        }
    }

    /** Marca el motor como listo aunque la carga haya fallado (no bloquea la navegación). */
    public void markReady() {
        ready.countDown();
    }

    public int size() {
        return all.length + third.length;
    }

    // --------------------------------------------------------------- consulta

    /** ¿Debe bloquearse esta petición? pageHost puede ser null o vacío. */
    public boolean shouldBlock(String url, String host, String pageHost) {
        if (host == null || host.isEmpty()) return false;
        try {
            if (!ready.await(2, TimeUnit.SECONDS)) return false;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return false;
        }
        host = host.toLowerCase(Locale.ROOT);
        if (matches(all, host)) return true;
        if (matches(third, host) && !sameSite(host, pageHost)) return true;
        if (!paths.isEmpty() && matchesPath(url, host)) return true;
        return false;
    }

    /** Dominio publicitario (para bloquear redirecciones y pop-ups sin gesto del usuario). */
    public boolean isAdHost(String host) {
        if (host == null || host.isEmpty()) return false;
        try {
            if (!ready.await(2, TimeUnit.SECONDS)) return false;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return false;
        }
        return matches(all, host.toLowerCase(Locale.ROOT));
    }

    private static boolean matches(long[] set, String host) {
        if (set.length == 0) return false;
        int len = host.length();
        int i = 0;
        while (i < len) {
            // solo sufijos con al menos un punto (no "com" a secas)
            if (host.indexOf('.', i) < 0) break;
            if (Arrays.binarySearch(set, hash(host, i, len)) >= 0) return true;
            int dot = host.indexOf('.', i);
            if (dot < 0) break;
            i = dot + 1;
        }
        return false;
    }

    private boolean matchesPath(String url, String host) {
        String rest = afterHost(url);
        int i = 0;
        while (i < host.length()) {
            ArrayList<String> l = paths.get(host.substring(i));
            if (l != null) {
                for (int k = 0; k < l.size(); k++) {
                    if (rest.startsWith(l.get(k))) return true;
                }
            }
            int dot = host.indexOf('.', i);
            if (dot < 0) break;
            i = dot + 1;
        }
        return false;
    }

    static String afterHost(String url) {
        int s = url.indexOf("://");
        if (s < 0) return "/";
        int slash = url.indexOf('/', s + 3);
        return slash < 0 ? "/" : url.substring(slash);
    }

    // ---------------------------------------------------------------- helpers

    static long hash(CharSequence s, int from, int to) {
        long h = 0xcbf29ce484222325L;           // FNV-1a 64 bits
        for (int i = from; i < to; i++) {
            h ^= s.charAt(i);
            h *= 0x100000001b3L;
        }
        return h;
    }

    static boolean sameSite(String a, String b) {
        if (a == null || b == null || b.isEmpty()) return false;
        return root(a).equals(root(b.toLowerCase(Locale.ROOT)));
    }

    /** Dominio registrable aproximado (cubre co.uk, com.ve, com.br…). */
    static String root(String host) {
        String[] p = host.split("\\.");
        int n = p.length;
        if (n <= 2) return host;
        String last = p[n - 1], prev = p[n - 2];
        boolean twoLevel = last.length() == 2 && prev.length() <= 3;
        int keep = twoLevel ? 3 : 2;
        StringBuilder sb = new StringBuilder();
        for (int i = n - keep; i < n; i++) {
            if (sb.length() > 0) sb.append('.');
            sb.append(p[i]);
        }
        return sb.toString();
    }
}
