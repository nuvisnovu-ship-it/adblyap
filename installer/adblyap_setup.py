# -*- coding: utf-8 -*-
"""
AdBlyap — instalador / gestor (Windows)

Modos:
  AdBlyap-Setup.exe            -> asistente de instalación
  AdBlyap.exe --guide          -> abre la guía de activación en el navegador
  AdBlyap.exe --uninstall      -> desinstala
"""
import os
import sys
import shutil
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP = "AdBlyap"
VERSION = "1.3.0"
IS_WIN = os.name == "nt"

# ---------- Paleta ----------
BG, PANEL, CARD = "#0e1016", "#151823", "#1c2030"
TEXT, MUTED, LINE = "#e9ebf5", "#8b90a6", "#262b3d"
ACCENT, ACCENT_HI, CYAN = "#7c5cf0", "#9378ff", "#22d3ee"
OK = "#34d399"

FONT = "Segoe UI" if IS_WIN else "Helvetica"


def resource(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def default_dir():
    root = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(root, "Programs", APP)


# ---------- Utilidades de Windows ----------
def no_window():
    return subprocess.CREATE_NO_WINDOW if IS_WIN else 0


def make_shortcut(lnk, target, args="", icon="", workdir=""):
    if not IS_WIN:
        return
    os.makedirs(os.path.dirname(lnk), exist_ok=True)
    q = lambda s: s.replace("'", "''")
    ps = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');"
        "$s.TargetPath='%s';$s.Arguments='%s';$s.WorkingDirectory='%s';"
        "$s.IconLocation='%s';$s.Description='%s';$s.Save()"
        % (q(lnk), q(target), q(args), q(workdir), q(icon or target), APP)
    )
    subprocess.run(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                   creationflags=no_window(), check=False)


def start_menu_dir():
    return os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows",
                        "Start Menu", "Programs", APP)


def desktop_lnk():
    return os.path.join(os.path.expanduser("~"), "Desktop", APP + ".lnk")


UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\%s" % APP


def register_uninstall(dest, exe, ico):
    if not IS_WIN:
        return
    import winreg
    size_kb = sum(os.path.getsize(os.path.join(r, f))
                  for r, _, fs in os.walk(dest) for f in fs) // 1024
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as k:
        vals = {
            "DisplayName": APP, "DisplayVersion": VERSION, "Publisher": APP,
            "InstallLocation": dest, "DisplayIcon": ico,
            "UninstallString": '"%s" --uninstall' % exe,
        }
        for n, v in vals.items():
            winreg.SetValueEx(k, n, 0, winreg.REG_SZ, v)
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, size_kb)


def unregister_uninstall():
    if not IS_WIN:
        return
    import winreg
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY)
    except OSError:
        pass


def find_browser(exe_name):
    if IS_WIN:
        import winreg
        sub = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\%s" % exe_name
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(hive, sub) as k:
                    p = winreg.QueryValue(k, None)
                    if p and os.path.exists(p):
                        return p
            except OSError:
                pass
        pf = [os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", ""),
              os.environ.get("LOCALAPPDATA", "")]
        rel = {"chrome.exe": r"Google\Chrome\Application\chrome.exe",
               "msedge.exe": r"Microsoft\Edge\Application\msedge.exe"}[exe_name]
        for base in pf:
            p = os.path.join(base, rel)
            if base and os.path.exists(p):
                return p
    return shutil.which(exe_name)


# ======================================================================
class App(tk.Tk):
    STEPS = ["Bienvenida", "Ubicación", "Instalación", "Activar"]

    def __init__(self, mode="install"):
        super().__init__()
        self.mode = mode
        self.title("Instalador de %s" % APP if mode == "install" else APP)
        self.configure(bg=BG)
        self.resizable(False, False)
        self.k = max(1.0, self.winfo_fpixels("1i") / 96.0)
        w, h = int(700 * self.k), int(460 * self.k)
        self.geometry("%dx%d+%d+%d" % (w, h, (self.winfo_screenwidth() - w) // 2,
                                       (self.winfo_screenheight() - h) // 3))
        try:
            self.iconbitmap(resource("assets/adblyap.ico"))
        except Exception:
            pass

        self.dest = tk.StringVar(value=default_dir())
        self.opt_desktop = tk.BooleanVar(value=True)
        self.opt_menu = tk.BooleanVar(value=True)
        self.logo = tk.PhotoImage(file=resource("extension/icons/icon128.png"))

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("A.Horizontal.TProgressbar", troughcolor=CARD, background=ACCENT,
                        bordercolor=CARD, lightcolor=ACCENT, darkcolor=ACCENT, thickness=10)

        self._build_shell()
        if mode == "guide":
            # AdBlyap.exe vive en la carpeta de instalación
            self.dest.set(os.path.dirname(os.path.abspath(sys.executable)))
            self.show_finish()
        else:
            self.show_welcome()

    # ---------- estructura ----------
    def S(self, v):
        return int(v * self.k)

    def _build_shell(self):
        self.side = tk.Frame(self, bg=PANEL, width=self.S(210))
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)
        tk.Label(self.side, image=self.logo, bg=PANEL).pack(pady=(self.S(30), self.S(6)))
        tk.Label(self.side, text=APP, bg=PANEL, fg=TEXT,
                 font=(FONT, 18, "bold")).pack()
        tk.Label(self.side, text="Bloqueador de anuncios", bg=PANEL, fg=MUTED,
                 font=(FONT, 9)).pack()
        tk.Label(self.side, text="v" + VERSION, bg=PANEL, fg=MUTED,
                 font=(FONT, 8)).pack(side="bottom", pady=self.S(14))
        self.step_box = tk.Frame(self.side, bg=PANEL)
        self.step_box.pack(fill="x", padx=self.S(26), pady=self.S(26))
        self.step_lbls = []
        for i, s in enumerate(self.STEPS):
            l = tk.Label(self.step_box, text="●  " + s, bg=PANEL, fg=MUTED,
                         font=(FONT, 10), anchor="w")
            l.pack(fill="x", pady=self.S(5))
            self.step_lbls.append(l)

        self.main = tk.Frame(self, bg=BG)
        self.main.pack(side="left", fill="both", expand=True)
        self.body = tk.Frame(self.main, bg=BG)
        self.body.pack(fill="both", expand=True, padx=self.S(34), pady=(self.S(30), 0))
        self.bar = tk.Frame(self.main, bg=BG)
        self.bar.pack(fill="x", padx=self.S(34), pady=self.S(22))

    def _set_step(self, idx):
        for i, l in enumerate(self.step_lbls):
            if i < idx:
                l.config(fg=OK, text="✓  " + self.STEPS[i])
            elif i == idx:
                l.config(fg=TEXT, text="●  " + self.STEPS[i], font=(FONT, 10, "bold"))
            else:
                l.config(fg=MUTED, text="●  " + self.STEPS[i], font=(FONT, 10))

    def _clear(self):
        for f in (self.body, self.bar):
            for c in f.winfo_children():
                c.destroy()

    def _btn(self, text, cmd, primary=True, side="right", state="normal"):
        bg, fg = (ACCENT, "#ffffff") if primary else (CARD, TEXT)
        b = tk.Button(self.bar, text=text, command=cmd, bg=bg, fg=fg, relief="flat",
                      bd=0, font=(FONT, 10, "bold" if primary else "normal"),
                      padx=self.S(20), pady=self.S(8), cursor="hand2", state=state,
                      activebackground=ACCENT_HI if primary else LINE, activeforeground="#fff")
        b.pack(side=side, padx=(self.S(8), 0) if side == "right" else (0, self.S(8)))
        return b

    def _title(self, title, sub=None):
        tk.Label(self.body, text=title, bg=BG, fg=TEXT, font=(FONT, 19, "bold"),
                 anchor="w").pack(fill="x")
        if sub:
            tk.Label(self.body, text=sub, bg=BG, fg=MUTED, font=(FONT, 10), anchor="w",
                     justify="left", wraplength=self.S(400)).pack(fill="x", pady=(self.S(6), self.S(16)))

    # ---------- páginas ----------
    def show_welcome(self):
        self._clear(); self._set_step(0)
        self._title("Te damos la bienvenida", "Este asistente instalará %s en tu equipo en un par de pasos." % APP)
        feats = ["Bloquea anuncios y rastreadores en cualquier sitio",
                 "Elimina los anuncios de YouTube",
                 "Pausa la protección sitio por sitio con un clic"]
        for f in feats:
            row = tk.Frame(self.body, bg=CARD)
            row.pack(fill="x", pady=self.S(4))
            tk.Label(row, text="✓", bg=CARD, fg=CYAN, font=(FONT, 11, "bold")).pack(
                side="left", padx=(self.S(14), self.S(10)), pady=self.S(10))
            tk.Label(row, text=f, bg=CARD, fg=TEXT, font=(FONT, 10)).pack(side="left")
        self._btn("Siguiente  →", self.show_options)
        self._btn("Cancelar", self.destroy, primary=False)

    def show_options(self):
        self._clear(); self._set_step(1)
        self._title("Ubicación y opciones", "Elige dónde instalar %s. No necesita permisos de administrador." % APP)
        row = tk.Frame(self.body, bg=BG); row.pack(fill="x")
        e = tk.Entry(row, textvariable=self.dest, bg=CARD, fg=TEXT, insertbackground=TEXT,
                     relief="flat", font=(FONT, 10), highlightthickness=1,
                     highlightbackground=LINE, highlightcolor=ACCENT)
        e.pack(side="left", fill="x", expand=True, ipady=self.S(7))
        tk.Button(row, text="Examinar…", command=self._browse, bg=CARD, fg=TEXT, relief="flat",
                  bd=0, font=(FONT, 9), padx=self.S(12), pady=self.S(6), cursor="hand2",
                  activebackground=LINE, activeforeground=TEXT).pack(side="left", padx=(self.S(8), 0))
        for var, label in ((self.opt_menu, "Crear acceso en el menú Inicio"),
                           (self.opt_desktop, "Crear acceso directo en el escritorio")):
            tk.Checkbutton(self.body, text=label, variable=var, bg=BG, fg=TEXT, selectcolor=CARD,
                           activebackground=BG, activeforeground=TEXT, font=(FONT, 10),
                           anchor="w", bd=0, highlightthickness=0).pack(fill="x", pady=(self.S(14), 0))
        tk.Label(self.body, text="Espacio necesario: aprox. 0,3 MB", bg=BG, fg=MUTED,
                 font=(FONT, 9), anchor="w").pack(fill="x", pady=(self.S(18), 0))
        self._btn("Instalar", self.start_install)
        self._btn("←  Atrás", self.show_welcome, primary=False)

    def _browse(self):
        d = filedialog.askdirectory(initialdir=self.dest.get() or os.path.expanduser("~"))
        if d:
            self.dest.set(os.path.join(os.path.normpath(d), APP) if os.path.basename(d) != APP
                          else os.path.normpath(d))

    # ---------- instalación ----------
    def start_install(self):
        self._clear(); self._set_step(2)
        self._title("Instalando…", "Un momento, estamos preparando todo.")
        self.pb = ttk.Progressbar(self.body, style="A.Horizontal.TProgressbar", maximum=100, length=self.S(380))
        self.pb.pack(fill="x", pady=(self.S(10), self.S(8)))
        self.status = tk.Label(self.body, text="", bg=BG, fg=MUTED, font=(FONT, 10), anchor="w")
        self.status.pack(fill="x")
        dest = os.path.normpath(self.dest.get().strip())
        self.ext_dir = os.path.join(dest, "extension")
        exe_dst = os.path.join(dest, APP + ".exe")
        ico_dst = os.path.join(dest, "adblyap.ico")

        def copy_ext():
            os.makedirs(dest, exist_ok=True)
            if os.path.exists(self.ext_dir):
                shutil.rmtree(self.ext_dir)
            shutil.copytree(resource("extension"), self.ext_dir)

        def copy_app():
            shutil.copy2(resource("assets/adblyap.ico"), ico_dst)
            if getattr(sys, "frozen", False) and \
               os.path.normcase(sys.executable) != os.path.normcase(exe_dst):
                shutil.copy2(sys.executable, exe_dst)

        def shortcuts():
            if self.opt_menu.get():
                sm = start_menu_dir()
                make_shortcut(os.path.join(sm, APP + ".lnk"), exe_dst, "--guide", ico_dst, dest)
                make_shortcut(os.path.join(sm, "Desinstalar %s.lnk" % APP), exe_dst, "--uninstall", ico_dst, dest)
            if self.opt_desktop.get():
                make_shortcut(desktop_lnk(), exe_dst, "--guide", ico_dst, dest)

        steps = [("Copiando archivos de la extensión…", copy_ext),
                 ("Instalando el programa…", copy_app),
                 ("Creando accesos directos…", shortcuts),
                 ("Registrando en Aplicaciones instaladas…", lambda: register_uninstall(dest, exe_dst, ico_dst)),
                 ("Finalizando…", lambda: None)]
        self._run_steps(steps, 0)

    def _run_steps(self, steps, i):
        if i >= len(steps):
            self.pb["value"] = 100
            self.after(350, self.show_finish)
            return
        label, fn = steps[i]
        self.status.config(text=label)
        self.pb["value"] = int(i / len(steps) * 100)

        def go():
            try:
                fn()
            except Exception as e:
                messagebox.showerror(APP, "No se pudo completar la instalación:\n\n%s" % e)
                self.show_options()
                return
            self._run_steps(steps, i + 1)
        self.after(280, go)

    # ---------- activar en el navegador ----------
    def ext_path(self):
        return os.path.join(os.path.normpath(self.dest.get()), "extension")

    def show_finish(self):
        self._clear(); self._set_step(3)
        path = self.ext_path()
        self.clipboard_clear(); self.clipboard_append(path)
        self._title("¡Casi listo!", "Los navegadores exigen activar la extensión una sola vez. "
                    "La ruta ya está copiada en el portapapeles.")
        steps = [("1", "Abre la página de extensiones y activa «Modo de desarrollador» (arriba a la derecha)."),
                 ("2", "Pulsa «Cargar descomprimida»."),
                 ("3", "Pega la ruta con Ctrl+V y acepta. ¡Listo!")]
        for n, t in steps:
            row = tk.Frame(self.body, bg=CARD); row.pack(fill="x", pady=self.S(3))
            tk.Label(row, text=n, bg=ACCENT, fg="#fff", font=(FONT, 10, "bold"),
                     width=2).pack(side="left", padx=(self.S(10), self.S(10)), pady=self.S(8))
            tk.Label(row, text=t, bg=CARD, fg=TEXT, font=(FONT, 9), anchor="w", justify="left",
                     wraplength=self.S(360)).pack(side="left", fill="x", expand=True, pady=self.S(6))
        pr = tk.Frame(self.body, bg=BG); pr.pack(fill="x", pady=(self.S(10), 0))
        tk.Label(pr, text=path, bg=BG, fg=MUTED, font=("Consolas" if IS_WIN else "Courier", 8),
                 anchor="w").pack(side="left", fill="x", expand=True)
        tk.Button(pr, text="Copiar ruta", command=self._copy_path, bg=BG, fg=CYAN, relief="flat", bd=0,
                  font=(FONT, 9, "underline"), cursor="hand2", activebackground=BG,
                  activeforeground=CYAN).pack(side="right")

        self._btn("Cerrar", self.destroy)
        self._btn("Abrir Edge", lambda: self._open_browser("msedge.exe", "edge://extensions"), primary=False)
        self._btn("Abrir Chrome", lambda: self._open_browser("chrome.exe", "chrome://extensions"))

    def _copy_path(self):
        self.clipboard_clear(); self.clipboard_append(self.ext_path())

    def _open_browser(self, exe_name, url):
        self._copy_path()
        exe = find_browser(exe_name)
        if not exe:
            messagebox.showinfo(APP, "No encontré ese navegador. Abre %s manualmente y pega la ruta." % url)
            return
        subprocess.Popen([exe, url])


# ======================================================================
def uninstall():
    root = tk.Tk(); root.withdraw()
    try:
        root.iconbitmap(resource("assets/adblyap.ico"))
    except Exception:
        pass
    if not messagebox.askyesno(APP, "¿Quieres desinstalar %s de este equipo?" % APP):
        return
    exe = os.path.abspath(sys.executable)
    dest = os.path.dirname(exe)
    for p in (desktop_lnk(),):
        if os.path.exists(p):
            os.remove(p)
    sm = start_menu_dir()
    if os.path.isdir(sm):
        shutil.rmtree(sm, ignore_errors=True)
    unregister_uninstall()
    messagebox.showinfo(APP, "%s se desinstaló.\n\nPara terminar, quita también la extensión en "
                        "chrome://extensions (o edge://extensions) con el botón «Quitar»." % APP)
    if IS_WIN and getattr(sys, "frozen", False):
        # el .exe no puede borrarse a sí mismo: lo hace un cmd tras cerrarse
        subprocess.Popen('cmd /c ping 127.0.0.1 -n 3 >nul & rmdir /s /q "%s"' % dest,
                         creationflags=no_window(), close_fds=True)


def main():
    arg = sys.argv[1].lower() if len(sys.argv) > 1 else ""
    if IS_WIN:
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    if arg == "--uninstall":
        uninstall()
    elif arg == "--guide":
        App("guide").mainloop()
    else:
        App("install").mainloop()


if __name__ == "__main__":
    main()
