import customtkinter as ctk
from tkinter import filedialog
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse, zipfile, io, os, socket, threading, json, sys, subprocess, platform
from datetime import datetime

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


CONFIG_FILE = os.path.join(get_base_dir(), "receiver_config.json")
DEFAULT_PORT = 5000


def safe_extract(zf: zipfile.ZipFile, target_dir):
    """避免 zip 內含 ../ 等路徑跳脫到目標資料夾外面"""
    target_dir = os.path.abspath(target_dir)
    for member in zf.infolist():
        member_path = os.path.abspath(os.path.join(target_dir, member.filename))
        if member_path != target_dir and not member_path.startswith(target_dir + os.sep):
            raise ValueError(f"偵測到不安全的路徑，已阻擋：{member.filename}")
    zf.extractall(target_dir)


def open_in_explorer(path):
    try:
        if platform.system() == "Windows":
            os.startfile(path)
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception:
        pass


class SyncReceiverApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("LocalSync 接收端")
        self.geometry("560x660")
        self.resizable(False, False)

        self.target_dir = os.path.join(get_base_dir(), "ReceivedFiles")
        self.port = DEFAULT_PORT
        self.httpd = None
        self.server_thread = None
        self.receive_count = 0

        # ---- 標題 ----
        ctk.CTkLabel(self, text="📥 檔案自動接收站",
                     font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(20, 10))

        # ---- 狀態卡片 ----
        self.status_card = ctk.CTkFrame(self, corner_radius=12)
        self.status_card.pack(fill="x", padx=20, pady=8)

        ip = self.get_local_ip()
        ctk.CTkLabel(self.status_card, text=f"本機 IP 位址：{ip}",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color="#3B82F6").pack(anchor="w", padx=15, pady=(12, 4))

        port_row = ctk.CTkFrame(self.status_card, fg_color="transparent")
        port_row.pack(fill="x", padx=15, pady=(0, 6))
        ctk.CTkLabel(port_row, text="連接埠：", font=ctk.CTkFont(size=12)).pack(side="left")
        self.port_entry = ctk.CTkEntry(port_row, width=80)
        self.port_entry.insert(0, str(self.port))
        self.port_entry.pack(side="left", padx=(4, 8))
        self.apply_port_btn = ctk.CTkButton(port_row, text="套用並重啟服務", width=120,
                                             command=self.apply_port)
        self.apply_port_btn.pack(side="left")

        state_row = ctk.CTkFrame(self.status_card, fg_color="transparent")
        state_row.pack(fill="x", padx=15, pady=(0, 12))
        self.state_dot = ctk.CTkLabel(state_row, text="●", text_color="#10B981",
                                       font=ctk.CTkFont(size=16))
        self.state_dot.pack(side="left")
        self.state_label = ctk.CTkLabel(state_row, text="服務啟動中...",
                                         font=ctk.CTkFont(size=12), text_color="#10B981")
        self.state_label.pack(side="left", padx=(4, 0))
        self.count_label = ctk.CTkLabel(state_row, text="｜已處理 0 次",
                                         font=ctk.CTkFont(size=12), text_color="#9CA3AF")
        self.count_label.pack(side="left")

        # ---- 資料夾設定卡片 ----
        self.path_card = ctk.CTkFrame(self, corner_radius=12)
        self.path_card.pack(fill="x", padx=20, pady=8)

        ctk.CTkLabel(self.path_card, text="接收根目錄 (Root Directory)：",
                     font=ctk.CTkFont(size=12)).pack(anchor="w", padx=15, pady=(10, 0))

        self.path_frame = ctk.CTkFrame(self.path_card, fg_color="transparent")
        self.path_frame.pack(fill="x", padx=15, pady=(5, 10))

        self.path_entry = ctk.CTkEntry(self.path_frame)
        self.path_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.change_btn = ctk.CTkButton(self.path_frame, text="瀏覽...", width=70,
                                         command=self.change_directory)
        self.change_btn.pack(side="left", padx=(0, 8))

        self.open_btn = ctk.CTkButton(self.path_frame, text="開啟", width=60,
                                       fg_color="#374151", hover_color="#4B5563",
                                       command=lambda: open_in_explorer(self.target_dir))
        self.open_btn.pack(side="left")

        # ---- 紀錄區 ----
        log_header = ctk.CTkFrame(self, fg_color="transparent")
        log_header.pack(fill="x", padx=20, pady=(10, 0))
        ctk.CTkLabel(log_header, text="執行紀錄", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        ctk.CTkButton(log_header, text="清除紀錄", width=80, height=24, fg_color="transparent",
                      hover_color="#374151", text_color="#9CA3AF",
                      command=self.clear_log).pack(side="right")

        self.log_box = ctk.CTkTextbox(self, height=280, font=ctk.CTkFont(family="Consolas", size=11))
        self.log_box.pack(fill="both", expand=True, padx=20, pady=(6, 20))

        self.load_config()
        self.log("系統就緒，等待電腦 A 傳輸檔案或發送遠端控制指令...", "info")

        self.start_server()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ---------------- 設定 ----------------
    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if data.get("target_dir"):
                        self.target_dir = data["target_dir"]
                    if data.get("port"):
                        self.port = int(data["port"])
            except Exception as e:
                self.log(f"讀取設定失敗: {e}", "error")

        os.makedirs(self.target_dir, exist_ok=True)
        self.path_entry.delete(0, "end")
        self.path_entry.insert(0, self.target_dir)
        self.path_entry.configure(state="readonly")

        self.port_entry.delete(0, "end")
        self.port_entry.insert(0, str(self.port))

    def save_config(self):
        data = {"target_dir": self.target_dir, "port": self.port}
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.log(f"儲存設定失敗: {e}", "error")

    # ---------------- 工具 ----------------
    def get_local_ip(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    def change_directory(self):
        folder = filedialog.askdirectory()
        if folder:
            self.target_dir = os.path.abspath(folder)
            self.path_entry.configure(state="normal")
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, self.target_dir)
            self.path_entry.configure(state="readonly")
            self.save_config()
            self.log(f"更新根目錄路徑：{self.target_dir}", "info")

    def clear_log(self):
        self.log_box.delete("1.0", "end")

    def log(self, text, level="info"):
        colors = {"info": "#D1D5DB", "success": "#10B981", "error": "#EF4444", "warn": "#FBBF24"}
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {text}\n"
        try:
            self.log_box.tag_config(level, foreground=colors.get(level, "#D1D5DB"))
            self.log_box.insert("end", line, level)
        except Exception:
            self.log_box.insert("end", line)
        self.log_box.see("end")

    def ui(self, func):
        try:
            self.after(0, func)
        except Exception:
            pass

    # ---------------- 伺服器控制 ----------------
    def apply_port(self):
        try:
            new_port = int(self.port_entry.get().strip())
            if not (1 <= new_port <= 65535):
                raise ValueError
        except ValueError:
            self.log("連接埠必須是 1-65535 之間的數字", "error")
            return
        self.port = new_port
        self.save_config()
        self.log(f"正在以連接埠 {new_port} 重新啟動服務...", "warn")
        self.restart_server()

    def start_server(self):
        self.server_thread = threading.Thread(target=self.run_server, daemon=True)
        self.server_thread.start()

    def restart_server(self):
        def _restart():
            if self.httpd:
                try:
                    self.httpd.shutdown()
                    self.httpd.server_close()
                except Exception:
                    pass
            self.run_server()
        threading.Thread(target=_restart, daemon=True).start()

    def run_server(self):
        app_self = self

        class SyncHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"pong")

            def do_POST(self):
                sender_ip = self.client_address[0]
                action = self.headers.get('X-Action', 'sync')

                # ---- 處理 1：遠端關閉 EXE 動作 ----
                if action == 'kill_exe':
                    try:
                        exe_name = urllib.parse.unquote(self.headers.get('X-Exe-Name', ''))
                        if exe_name:
                            # 補上 .exe 副檔名
                            if not exe_name.lower().endswith('.exe') and platform.system() == "Windows":
                                exe_name += ".exe"

                            if platform.system() == "Windows":
                                cmd = ["taskkill", "/F", "/T", "/IM", exe_name]
                            else:
                                cmd = ["pkill", "-f", exe_name]

                            subprocess.run(cmd, capture_output=True, text=True)

                            self.send_response(200)
                            self.end_headers()
                            self.wfile.write(b"OK")

                            app_self.receive_count += 1
                            count = app_self.receive_count
                            app_self.ui(lambda: app_self.count_label.configure(text=f"｜已處理 {count} 次"))
                            app_self.ui(lambda: app_self.log(
                                f"🛑 來自 {sender_ip} - 強制關閉程式 [{exe_name}]", "warn"))
                        else:
                            self.send_response(400)
                            self.end_headers()
                            self.wfile.write(b"Missing Exe Name")
                    except Exception as e:
                        self.send_response(500)
                        self.end_headers()
                        app_self.ui(lambda: app_self.log(f"❌ 來自 {sender_ip} - 關閉程式失敗: {e}", "error"))
                    return

                # ---- 處理 2：遠端啟動 EXE 動作 ----
                if action == 'run_exe':
                    try:
                        folder_name = urllib.parse.unquote(self.headers.get('X-Folder-Name', ''))
                        exe_name = urllib.parse.unquote(self.headers.get('X-Exe-Name', ''))

                        target_subfolder = os.path.join(app_self.target_dir, folder_name)
                        exe_full_path = os.path.join(target_subfolder, exe_name)

                        if os.path.exists(exe_full_path):
                            subprocess.Popen([exe_full_path], cwd=target_subfolder, shell=True)
                            self.send_response(200)
                            self.end_headers()
                            self.wfile.write(b"OK")

                            app_self.receive_count += 1
                            count = app_self.receive_count
                            app_self.ui(lambda: app_self.count_label.configure(text=f"｜已處理 {count} 次"))
                            app_self.ui(lambda: app_self.log(
                                f"▶️ 來自 {sender_ip} - 成功啟動 [{folder_name}/{exe_name}]", "success"))
                        else:
                            self.send_response(404)
                            self.end_headers()
                            self.wfile.write(b"EXE Not Found")
                            app_self.ui(lambda: app_self.log(
                                f"⚠️ 來自 {sender_ip} - 啟動失敗，找不到檔案：{exe_full_path}", "error"))
                    except Exception as e:
                        self.send_response(500)
                        self.end_headers()
                        app_self.ui(lambda: app_self.log(f"❌ 來自 {sender_ip} - 遠端啟動例外: {e}", "error"))
                    return

                # ---- 處理 3：同步檔案動作 ----
                try:
                    raw_folder_name = self.headers.get('X-Folder-Name', '')
                    folder_name = urllib.parse.unquote(raw_folder_name) if raw_folder_name else "未命名資料夾"

                    length = int(self.headers['Content-Length'])
                    zip_bytes = self.rfile.read(length)

                    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
                        safe_extract(z, app_self.target_dir)

                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b"OK")

                    app_self.receive_count += 1
                    count = app_self.receive_count
                    app_self.ui(lambda: app_self.count_label.configure(text=f"｜已處理 {count} 次"))
                    app_self.ui(lambda: app_self.log(
                        f"✅ 來自 {sender_ip} - 成功接收並更新資料夾 [{folder_name}]", "success"))
                except Exception as e:
                    self.send_response(500)
                    self.end_headers()
                    app_self.ui(lambda: app_self.log(f"❌ 來自 {sender_ip} - 接收失敗: {e}", "error"))

            def log_message(self, format, *args):
                return

        try:
            self.httpd = HTTPServer(('0.0.0.0', self.port), SyncHandler)
            port = self.port
            self.ui(lambda: self.state_dot.configure(text_color="#10B981"))
            self.state_label.configure(text=f"服務運行中 (Port {port})", text_color="#10B981")
            self.httpd.serve_forever()
        except OSError as e:
            self.ui(lambda: self.state_dot.configure(text_color="#EF4444"))
            self.ui(lambda: self.state_label.configure(text="服務啟動失敗", text_color="#EF4444"))
            self.ui(lambda: self.log(f"服務啟動失敗（連接埠可能被占用）: {e}", "error"))

    def on_close(self):
        try:
            if self.httpd:
                self.httpd.shutdown()
                self.httpd.server_close()
        except Exception:
            pass
        self.destroy()


if __name__ == '__main__':
    app = SyncReceiverApp()
    app.mainloop()