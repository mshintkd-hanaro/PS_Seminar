"""
HANARO POOMSAE SEMINAR — Windows Launcher
Store ID:  SEMINAR_STORE_ID
PFN:       HANARO.HANAROJUDGEDOJANG_nwb0r6bnzmnae
"""

import os, sys, time, socket, threading, subprocess, webbrowser
import tkinter as tk
from tkinter import messagebox, ttk

if getattr(sys, 'frozen', False):
    BASE_DIR   = os.path.dirname(sys.executable)
    BUNDLE_DIR = sys._MEIPASS
else:
    BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
    BUNDLE_DIR = BASE_DIR

HTTP_PORT = 80
APP_NAME  = 'HANARO POOMSAE SEMINAR'

# ── Colors ──
BG     = '#1a1916'
BG2    = '#0f0e0c'
GOLD   = '#f5c842'
BLUE   = '#1560c8'
GREEN  = '#146b30'
RED    = '#c41a0e'
T      = '#eef0f8'
T2     = '#6b6a66'
T3     = '#3a3a38'

def get_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80)); ip = s.getsockname()[0]; s.close()
        return ip
    except: return '127.0.0.1'

def wait_for_server(host, port, timeout=15):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            s = socket.create_connection((host, port), timeout=1); s.close(); return True
        except: time.sleep(0.3)
    return False

server_proc = None

def start_server():
    global server_proc
    env = os.environ.copy()
    env.pop('DEV_MODE', None)
    env['HANARO_BASE_DIR'] = BASE_DIR
    if getattr(sys, 'frozen', False):
        import server as _srv
        t = threading.Thread(target=_srv.main, daemon=True); t.start()
    else:
        server_proc = subprocess.Popen(
            [sys.executable, os.path.join(BUNDLE_DIR, 'server.py')],
            env=env, creationflags=subprocess.CREATE_NO_WINDOW)

def stop_server():
    global server_proc
    if server_proc: server_proc.terminate(); server_proc = None

def get_license():
    try:
        from store_license import resolve_license
        return resolve_license(BASE_DIR)
    except: return {'tier':'free','judge_limit':2,'status':'free','company':'','message':''}


class LauncherApp:
    def __init__(self):
        self.ip      = get_ip()
        self.license = get_license()
        self.root    = tk.Tk()
        self.root.title(APP_NAME)
        self.root.resizable(False, False)
        self.root.configure(bg=BG)
        self.root.protocol('WM_DELETE_WINDOW', self.on_close)
        icon = os.path.join(BUNDLE_DIR, 'assets', 'icon.ico')
        if os.path.exists(icon): self.root.iconbitmap(icon)
        self._build(); self._start()

    def _build(self):
        r = self.root

        # ── Header ──
        hdr = tk.Frame(r, bg=BG2, pady=14); hdr.pack(fill='x')
        tk.Label(hdr, text='HANARO  JUDGE  DOJANG',
                 font=('Arial Black', 15), fg=GOLD, bg=BG2).pack()
        tk.Label(hdr, text='Poomsae Judge Scoring System',
                 font=('Courier New', 9), fg=T2, bg=BG2).pack()

        # ── Body ──
        body = tk.Frame(r, bg=BG, padx=28, pady=18); body.pack(fill='both')

        # Status
        self.status_lbl = tk.Label(body, text='⏳  Starting…',
            font=('Courier New', 11), fg='#c87d00', bg=BG)
        self.status_lbl.pack(pady=(0,14))

        # URLs
        urls = [
            ('Setup',     f'http://localhost/setup.html'),
            ('Operator',  f'http://localhost/operator_scoring.html'),
            ('Judge',     f'http://localhost/judge.html'),
            ('Display',   f'http://localhost/display_scoring.html'),
        ]
        self._url_buttons = []
        for label, url in urls:
            row = tk.Frame(body, bg=BG); row.pack(fill='x', pady=1)
            tk.Label(row, text=f'{label:<10}', font=('Courier New', 10),
                     fg=T2, bg=BG, width=10, anchor='w').pack(side='left')
            btn = tk.Button(row, text=url, font=('Courier New', 10),
                      fg='#4a9eff', bg=BG, bd=0, cursor='hand2',
                      activeforeground='#7abfff', activebackground=BG,
                      command=lambda u=url: webbrowser.open(u))
            btn.pack(side='left')
            self._url_buttons.append(btn)

        # ── License badge ──
        sep = tk.Frame(body, bg=T3, height=1); sep.pack(fill='x', pady=12)
        self._build_license_section(body)

        # ── Buttons ──
        sep2 = tk.Frame(body, bg=T3, height=1); sep2.pack(fill='x', pady=12)
        btns = tk.Frame(body, bg=BG); btns.pack()
        tk.Button(btns, text='Open Setup', font=('Arial', 10, 'bold'),
                  fg='#fff', bg=BLUE, activebackground='#0e48a0',
                  padx=16, pady=8, bd=0, cursor='hand2',
                  command=self.open_setup).pack(side='left', padx=4)
        tk.Button(btns, text='Stop', font=('Arial', 10),
                  fg='#fff', bg=T2, activebackground='#4a4a4a',
                  padx=16, pady=8, bd=0, cursor='hand2',
                  command=self.on_close).pack(side='left', padx=4)

        # Footer
        tk.Label(r, text='tigersbb.com/hanaro  ·  253-900-1004',
                 font=('Courier New', 8), fg=T3, bg=BG).pack(pady=(0,8))

    def _build_license_section(self, parent):
        lic  = self.license
        tier = lic.get('tier', 'free')

        tier_colors = {
            'free':         ('#6b6a66', '#2a2a28'),
            'professional': (BLUE,      '#0d2a5a'),
            'premium':      (GREEN,     '#0a2a14'),
        }
        fg, badge_bg = tier_colors.get(tier, tier_colors['free'])
        tier_labels  = {'free':'FREE','professional':'PROFESSIONAL','premium':'PREMIUM'}
        limit_labels = {'free':'2 judges','professional':'30 judges','premium':'150 judges'}

        frame = tk.Frame(parent, bg=BG); frame.pack(fill='x')

        left = tk.Frame(frame, bg=BG); left.pack(side='left', fill='both', expand=True)
        tk.Label(left, text=tier_labels.get(tier,'FREE'),
                 font=('Courier New', 11, 'bold'), fg=fg, bg=BG).pack(anchor='w')
        company = lic.get('company','')
        if company and company != 'DEV':
            tk.Label(left, text=company, font=('Arial', 10), fg=T, bg=BG).pack(anchor='w')
        tk.Label(left, text=limit_labels.get(tier,'2 judges'),
                 font=('Courier New', 9), fg=T2, bg=BG).pack(anchor='w')
        msg = lic.get('message','')
        if msg:
            tk.Label(left, text=msg, font=('Courier New', 9), fg='#c87d00', bg=BG).pack(anchor='w')

        # Upgrade buttons (only if Free)
        if tier == 'free':
            right = tk.Frame(frame, bg=BG); right.pack(side='right')
            tk.Button(right, text='Professional\n$199',
                      font=('Arial', 9, 'bold'), fg='#fff', bg=BLUE,
                      activebackground='#0e48a0', padx=10, pady=6, bd=0,
                      cursor='hand2', command=self.buy_professional
                      ).pack(pady=2)
            tk.Button(right, text='Premium\n$399',
                      font=('Arial', 9, 'bold'), fg='#fff', bg=GREEN,
                      activebackground='#0a3d1a', padx=10, pady=6, bd=0,
                      cursor='hand2', command=self.buy_premium
                      ).pack(pady=2)

    def _start(self):
        self.active_port = HTTP_PORT
        threading.Thread(target=self._boot, daemon=True).start()

    def _get_active_port(self):
        import builtins as _b
        return getattr(_b, 'HANARO_ACTIVE_PORT', self.active_port)

    def _boot(self):
        start_server()
        # Give server a moment to set HANARO_ACTIVE_PORT
        import time as _t; _t.sleep(1.0)
        port = self._get_active_port()
        self.active_port = port
        # Try localhost with actual port
        if wait_for_server('127.0.0.1', port):
            self.root.after(0, self._on_ready)
        else:
            self.root.after(0, self._on_fail)

    def _base_url(self):
        p = self.active_port
        return f'http://localhost:{p}' if p != 80 else 'http://localhost'

    def _on_ready(self):
        self.status_lbl.config(
            text=f'✓  Server running  (port {self.active_port})', fg='#146b30')
        self._refresh_url_buttons()
        webbrowser.open(f'{self._base_url()}/setup.html')

    def _on_fail(self):
        self.status_lbl.config(
            text='✗  Server failed — try running as Administrator', fg=RED)

    def _refresh_url_buttons(self):
        base = self._base_url()
        pages = [
            ('Setup',    f'{base}/setup.html'),
            ('Operator', f'{base}/operator_scoring.html'),
            ('Judge',    f'{base}/judge.html'),
            ('Display',  f'{base}/display_scoring.html'),
        ]
        for btn, (_, url) in zip(self._url_buttons, pages):
            btn.config(text=url, command=lambda u=url: webbrowser.open(u))

    def open_setup(self):
        webbrowser.open(f'{self._base_url()}/setup.html')

    def _purchase(self, product_id, label):
        try:
            from store_license import purchase
            self.status_lbl.config(text=f'Opening Store for {label}…', fg='#c87d00')
            result = purchase(product_id)
            if result.get('ok'):
                messagebox.showinfo(APP_NAME,
                    f'{label} activated!\n\nRestart the app to apply.')
            else:
                messagebox.showerror(APP_NAME,
                    f'Purchase failed: {result.get("error","Unknown error")}')
        except Exception as e:
            # Fallback: open Store page directly
            webbrowser.open('ms-windows-store://pdp/?productid=SEMINAR_STORE_ID')
        self.status_lbl.config(text='✓  Server running', fg='#146b30')

    def buy_professional(self):
        self._purchase('hanaro_professional_1yr', 'Professional')

    def buy_premium(self):
        self._purchase('hanaro_premium_1yr', 'Premium')

    def on_close(self):
        if messagebox.askyesno(APP_NAME, 'Stop the server and close?'):
            stop_server(); self.root.destroy()

    def run(self):
        self.root.update_idletasks()
        w = self.root.winfo_width(); h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth(); sh = self.root.winfo_screenheight()
        self.root.geometry(f'+{(sw-w)//2}+{(sh-h)//2}')
        self.root.mainloop()


if __name__ == '__main__':
    import ctypes
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, 'HanaroPoomsaeSeminar_Mutex')
    if ctypes.windll.kernel32.GetLastError() == 183:
        r = tk.Tk(); r.withdraw()
        messagebox.showinfo(APP_NAME, 'HANARO POOMSAE SEMINAR is already running.')
        r.destroy(); sys.exit(0)
    app = LauncherApp(); app.run()
