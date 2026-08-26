import customtkinter as ctk
from tkinter import filedialog, messagebox
import urllib.request, urllib.parse, zipfile, io, os, threading, json, sys
from datetime import datetime

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


CONFIG_FILE = os.path.join(get_base_dir(), "sender_config.json")
DEFAULT_PORT = 5000

STATUS_STYLE = {
    "idle":      ("尚未測試",  "#9CA3AF"),
    "testing":   ("測試中...", "#FBBF24"),
    "ok":        ("可連線",    "#10B981"),
    "fail":      ("無法連線",  "#EF4444"),
    "sending":   ("傳送中...", "#3B82F6"),
    "running":   ("啟動中...", "#3B82F6"),
    "killing":   ("關閉中...", "#3B82F6"),
    "success":   ("覆蓋成功",  "#10B981"),
    "exe_ok":    ("已啟動",    "#10B981"),
    "kill_ok":   ("已關閉",    "#10B981"),
    "error":     ("失敗",      "#EF4444"),
    "cancelled": ("已取消",    "#F97316"),
}


def human_size(n):
    n = float(n)
    for unit in ["B", "KB", "MB", "GB"]:
        if n < 1024:
            return f"{n:.0f}{unit}" if unit == "B" else f"{n:.1f}{unit}"
        n /= 1024
    return f"{n:.1f}TB"


def scan_folder(path):
    total_files, total_size = 0, 0
    for root, _, files in os.walk(path):
        for f in files:
            total_files += 1
            try:
                total_size += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total_files, total_size


class TargetRow(ctk.CTkFrame):
    """單一目標電腦：IP 輸入框 + 連線狀態燈 + 刪除按鈕"""
    def __init__(self, master, on_remove, ip=""):
        super().__init__(master, fg_color="#1F2937", corner_radius=8)
        self.on_remove = on_remove

        self.dot = ctk.CTkLabel(self, text="●", text_color=STATUS_STYLE["idle"][1],
                                 width=14, font=ctk.CTkFont(size=14))
        self.dot.pack(side="left", padx=(10, 4), pady=6)

        self.ip_entry = ctk.CTkEntry(self, placeholder_text="192.168.1.x",
                                      border_width=0, fg_color="transparent")
        self.ip_entry.pack(side="left", fill="x", expand=True, padx=4, pady=6)
        if ip:
            self.ip_entry.insert(0, ip)

        self.status_label = ctk.CTkLabel(self, text=STATUS_STYLE["idle"][0],
                                          text_color=STATUS_STYLE["idle"][1],
                                          font=ctk.CTkFont(size=11), width=70)
        self.status_label.pack(side="left", padx=(0, 4))

        self.del_btn = ctk.CTkButton(self, text="✕", width=26, height=24, fg_color="transparent",
                                      hover_color="#374151", text_color="#9CA3AF",
                                      command=lambda: self.on_remove(self))
        self.del_btn.pack(side="right", padx=(0, 8))

    def get_ip(self):
        return self.ip_entry.get().strip()

    def set_status(self, key):
        text, color = STATUS_STYLE.get(key, (key, "#9CA3AF"))
        self.status_label.configure(text=text, text_color=color)
        self.dot.configure(text_color=color)


class SyncSenderApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("LocalSync 推送與遠端控制站")
        self.geometry("560x810")
        self.resizable(False, False)

        self.port = DEFAULT_PORT
        self.rows = []
        self.is_sending = False
        self.cancel_event = threading.Event()

        ctk.CTkLabel(self, text="🚀 一鍵多機同步與遠端控制",
                     font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(18, 8))

        # ---- 資料夾與 EXE 選擇區 ----
        self.card1 = ctk.CTkFrame(self, corner_radius=12)
        self.card1.pack(fill="x", padx=20, pady=6)

        ctk.CTkLabel(self.card1, text="📁 選擇發送資料夾與欲控制的 EXE",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w", padx=15, pady=(8, 4))

        self.f_frame = ctk.CTkFrame(self.card1, fg_color="transparent")
        self.f_frame.pack(fill="x", padx=15, pady=(0, 4))

        self.folder_entry = ctk.CTkEntry(self.f_frame, placeholder_text="請選擇資料夾...")
        self.folder_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkButton(self.f_frame, text="瀏覽", width=70, command=self.select_folder).pack(side="right")

        self.folder_info_label = ctk.CTkLabel(self.card1, text="尚未選擇資料夾",
                                               font=ctk.CTkFont(size=11), text_color="#9CA3AF")
        self.folder_info_label.pack(anchor="w", padx=15, pady=(0, 4))

        # EXE 檔名輸入框
        exe_row = ctk.CTkFrame(self.card1, fg_color="transparent")
        exe_row.pack(fill="x", padx=15, pady=(0, 6))
        ctk.CTkLabel(exe_row, text="EXE 檔名：", font=ctk.CTkFont(size=12)).pack(side="left")
        self.exe_entry = ctk.CTkEntry(exe_row, placeholder_text="例如: main.exe 或 app.exe")
        self.exe_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        # 連接埠
        port_row = ctk.CTkFrame(self.card1, fg_color="transparent")
        port_row.pack(fill="x", padx=15, pady=(0, 8))
        ctk.CTkLabel(port_row, text="連接埠：   ", font=ctk.CTkFont(size=12)).pack(side="left")
        self.port_entry = ctk.CTkEntry(port_row, width=70)
        self.port_entry.insert(0, str(self.port))
        self.port_entry.pack(side="left", padx=(0, 4))
        ctk.CTkLabel(port_row, text="(需與接收端一致)", font=ctk.CTkFont(size=11),
                     text_color="#6B7280").pack(side="left", padx=(4, 0))

        # ---- 目標電腦清單 ----
        self.card2 = ctk.CTkFrame(self, corner_radius=12)
        self.card2.pack(fill="x", padx=20, pady=6)

        head_row = ctk.CTkFrame(self.card2, fg_color="transparent")
        head_row.pack(fill="x", padx=15, pady=(8, 4))
        ctk.CTkLabel(head_row, text="💻 目標電腦清單",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        ctk.CTkButton(head_row, text="+ 新增", width=60, height=24,
                      command=lambda: self.add_row()).pack(side="right")
        ctk.CTkButton(head_row, text="測試全部連線", width=100, height=24, fg_color="#374151",
                      hover_color="#4B5563", command=self.test_all).pack(side="right", padx=(0, 8))

        self.target_scroll = ctk.CTkScrollableFrame(self.card2, height=140, fg_color="transparent")
        self.target_scroll.pack(fill="x", padx=15, pady=(0, 8))

        # ---- 三大控制按鈕與進度 ----
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.pack(fill="x", padx=20, pady=(6, 4))

        self.send_btn = ctk.CTkButton(self.btn_frame, text="📦 1. 同步覆蓋",
                                       font=ctk.CTkFont(size=13, weight="bold"), height=40,
                                       fg_color="#2563EB", hover_color="#1D4ED8",
                                       command=self.on_send_button_click)
        self.send_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.run_btn = ctk.CTkButton(self.btn_frame, text="▶️ 2. 啟動 EXE",
                                      font=ctk.CTkFont(size=13, weight="bold"), height=40,
                                      fg_color="#10B981", hover_color="#059669",
                                      command=self.start_run_exe_thread)
        self.run_btn.pack(side="left", fill="x", expand=True, padx=(2, 2))

        self.kill_btn = ctk.CTkButton(self.btn_frame, text="🛑 3. 關閉 EXE",
                                       font=ctk.CTkFont(size=13, weight="bold"), height=40,
                                       fg_color="#DC2626", hover_color="#B91C1C",
                                       command=self.start_kill_exe_thread)
        self.kill_btn.pack(side="right", fill="x", expand=True, padx=(4, 0))

        self.progress = ctk.CTkProgressBar(self, mode="determinate")
        self.progress.pack(fill="x", padx=20, pady=4)
        self.progress.set(0)

        self.progress_label = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=11), text_color="#9CA3AF")
        self.progress_label.pack(padx=20, anchor="w")

        # ---- 日誌區 ----
        log_header = ctk.CTkFrame(self, fg_color="transparent")
        log_header.pack(fill="x", padx=20, pady=(6, 0))
        ctk.CTkLabel(log_header, text="執行紀錄", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        ctk.CTkButton(log_header, text="清除紀錄", width=80, height=24, fg_color="transparent",
                      hover_color="#374151", text_color="#9CA3AF", command=self.clear_log).pack(side="right")

        self.log_box = ctk.CTkTextbox(self, height=130, font=ctk.CTkFont(family="Consolas", size=11))
        self.log_box.pack(fill="both", expand=True, padx=20, pady=(4, 16))

        self.load_config()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # ---------------- 目標列管理 ----------------
    def add_row(self, ip=""):
        row = TargetRow(self.target_scroll, self.remove_row, ip)
        row.pack(fill="x", pady=3)
        self.rows.append(row)
        return row

    def remove_row(self, row):
        row.destroy()
        if row in self.rows:
            self.rows.remove(row)

    def get_valid_ips(self):
        return [r.get_ip() for r in self.rows if r.get_ip()]

    # ---------------- 設定 ----------------
    def load_config(self):
        ips = []
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if data.get("folder_path"):
                    self.folder_entry.insert(0, data["folder_path"])
                    self.update_folder_info(data["folder_path"])
                if data.get("exe_name"):
                    self.exe_entry.insert(0, data["exe_name"])
                if data.get("port"):
                    self.port = int(data["port"])
                if data.get("targets"):
                    ips = data["targets"]
                elif data.get("ip_list"):
                    ips = [x.strip() for x in data["ip_list"].split("\n") if x.strip()]
            except Exception as e:
                self.log(f"讀取設定檔失敗: {e}", "error")

        if not ips:
            ips = ["192.168.1.100", "192.168.1.101", "192.168.1.102"]

        self.port_entry.delete(0, "end")
        self.port_entry.insert(0, str(self.port))

        for ip in ips:
            self.add_row(ip)

    def save_config(self):
        data = {
            "folder_path": self.folder_entry.get().strip(),
            "exe_name": self.exe_entry.get().strip(),
            "targets": self.get_valid_ips(),
            "port": self.port_entry.get().strip() or str(DEFAULT_PORT),
        }
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.log(f"儲存設定檔失敗: {e}", "error")

    # ---------------- 工具 ----------------
    def select_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder_entry.delete(0, "end")
            self.folder_entry.insert(0, os.path.abspath(folder))
            self.update_folder_info(folder)
            self.save_config()

    def update_folder_info(self, folder):
        if folder and os.path.isdir(folder):
            count, size = scan_folder(folder)
            self.folder_info_label.configure(text=f"共 {count} 個檔案，{human_size(size)}")
        else:
            self.folder_info_label.configure(text="尚未選擇資料夾")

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

    def get_port(self):
        try:
            p = int(self.port_entry.get().strip())
            if 1 <= p <= 65535:
                return p
        except ValueError:
            pass
        return DEFAULT_PORT

    def set_buttons_state(self, state):
        self.send_btn.configure(state=state)
        self.run_btn.configure(state=state)
        self.kill_btn.configure(state=state)

    # ---------------- 測試連線 ----------------
    def test_all(self):
        for row in list(self.rows):
            ip = row.get_ip()
            if not ip:
                continue
            row.set_status("testing")
            threading.Thread(target=self._test_one, args=(row, ip), daemon=True).start()

    def _test_one(self, row, ip):
        port = self.get_port()
        try:
            req = urllib.request.Request(f"http://{ip}:{port}/ping")
            with urllib.request.urlopen(req, timeout=3) as resp:
                ok = resp.status == 200
        except Exception:
            ok = False
        self.ui(lambda: row.set_status("ok" if ok else "fail"))

    # ---------------- 1. 發送檔案 ----------------
    def on_send_button_click(self):
        if self.is_sending:
            self.request_cancel()
        else:
            self.start_thread()

    def request_cancel(self):
        if self.cancel_event.is_set():
            return
        self.cancel_event.set()
        self.log("⏹ 已送出取消要求，將在目前這台傳送完成後停止...", "warn")
        self.send_btn.configure(state="disabled", text="取消中...")

    def start_thread(self):
        folder_path = self.folder_entry.get().strip()
        ips = self.get_valid_ips()

        if not folder_path or not os.path.isdir(folder_path):
            messagebox.showwarning("提醒", "請先選擇有效的資料夾！")
            return
        if not ips:
            messagebox.showwarning("提醒", "請至少輸入一個目標電腦 IP！")
            return

        folder_name = os.path.basename(os.path.normpath(folder_path))
        confirm = messagebox.askyesno(
            "確認覆蓋",
            f"即將把資料夾「{folder_name}」推送到 {len(ips)} 台電腦，\n"
            f"目的地的同名資料夾內容將被完全覆蓋。\n\n確定要繼續嗎？"
        )
        if not confirm:
            return

        self.save_config()
        self.cancel_event.clear()
        self.is_sending = True
        self.send_btn.configure(text="⏹ 取消傳送", fg_color="#DC2626", hover_color="#B91C1C", state="normal")
        self.run_btn.configure(state="disabled")
        self.kill_btn.configure(state="disabled")
        threading.Thread(target=self.send_files, args=(folder_path, ips), daemon=True).start()

    def _reset_send_button(self):
        self.is_sending = False
        self.cancel_event.clear()
        self.send_btn.configure(text="📦 1. 同步覆蓋",
                                 fg_color="#2563EB", hover_color="#1D4ED8", state="normal")
        self.set_buttons_state("normal")
        self.progress.set(0)
        self.progress_label.configure(text="")

    def send_files(self, folder_path, ips):
        port = self.get_port()
        row_by_ip = {}
        for row in self.rows:
            ip = row.get_ip()
            if ip in ips:
                row_by_ip[ip] = row
                self.ui(lambda r=row: r.set_status("sending"))

        folder_name = os.path.basename(os.path.normpath(folder_path))
        count, size = scan_folder(folder_path)
        self.log(f"📦 正在打包資料夾 [{folder_name}]（{count} 個檔案，{human_size(size)}）...", "info")

        try:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
                for root, _, files in os.walk(folder_path):
                    for file in files:
                        if self.cancel_event.is_set():
                            raise InterruptedError("打包階段被使用者取消")
                        full_p = os.path.join(root, file)
                        rel_p = os.path.relpath(full_p, folder_path)
                        zip_path = os.path.join(folder_name, rel_p)
                        z.write(full_p, zip_path)
            zip_data = buf.getvalue()
        except InterruptedError:
            self.log("🚫 已取消傳送", "warn")
            for row in row_by_ip.values():
                self.ui(lambda r=row: r.set_status("cancelled"))
            self.ui(self._reset_send_button)
            return
        except Exception as e:
            self.log(f"打包失敗：{e}", "error")
            self.ui(self._reset_send_button)
            return

        encoded_folder_name = urllib.parse.quote(folder_name)
        total = len(ips)
        success_n = 0
        cancelled = False

        for i, ip in enumerate(ips, start=1):
            if self.cancel_event.is_set():
                cancelled = True
                break

            self.log(f"🚀 正在發送至 {ip}...", "info")
            row = row_by_ip.get(ip)
            try:
                headers = {'Content-Type': 'application/zip', 'X-Action': 'sync', 'X-Folder-Name': encoded_folder_name}
                req = urllib.request.Request(f"http://{ip}:{port}/", data=zip_data, headers=headers)
                with urllib.request.urlopen(req, timeout=20) as resp:
                    if resp.status == 200:
                        success_n += 1
                        self.log(f"✅ [{ip}] 資料夾 [{folder_name}] 覆蓋成功！", "success")
                        if row:
                            self.ui(lambda r=row: r.set_status("success"))
            except Exception as e:
                self.log(f"❌ [{ip}] 失敗: {e}", "error")
                if row:
                    self.ui(lambda r=row: r.set_status("error"))

            progress_val = i / total
            done, tot = i, total
            self.ui(lambda v=progress_val, d=done, t=tot: (
                self.progress.set(v),
                self.progress_label.configure(text=f"{d} / {t} 完成")
            ))

        if cancelled:
            remaining = ips[i - 1:]
            for ip in remaining:
                row = row_by_ip.get(ip)
                if row:
                    self.ui(lambda r=row: r.set_status("cancelled"))
            self.log(f"🚫 已取消傳送（成功 {success_n} / {total}）。", "warn")
        else:
            result_level = "success" if success_n == total else "warn"
            self.log(f"🎉 全部傳送作業已結束（成功 {success_n} / {total}）。", result_level)

        self.ui(self._reset_send_button)

    # ---------------- 2. 遠端啟動 EXE ----------------
    def start_run_exe_thread(self):
        folder_path = self.folder_entry.get().strip()
        exe_name = self.exe_entry.get().strip()
        ips = self.get_valid_ips()

        if not folder_path or not os.path.isdir(folder_path):
            messagebox.showwarning("提醒", "請先選擇有效的資料夾！")
            return
        if not exe_name:
            messagebox.showwarning("提醒", "請輸入欲啟動的 EXE 檔名！")
            return
        if not ips:
            messagebox.showwarning("提醒", "請至少輸入一個目標電腦 IP！")
            return

        self.save_config()
        self.set_buttons_state("disabled")
        threading.Thread(target=self.run_remote_exe, args=(folder_path, exe_name, ips), daemon=True).start()

    def run_remote_exe(self, folder_path, exe_name, ips):
        port = self.get_port()
        folder_name = os.path.basename(os.path.normpath(folder_path))
        
        row_by_ip = {}
        for row in self.rows:
            ip = row.get_ip()
            if ip in ips:
                row_by_ip[ip] = row
                self.ui(lambda r=row: r.set_status("running"))

        self.log(f"\n▶️ 開始發送遠端啟動指令：[{folder_name}/{exe_name}]...", "info")
        success_n = 0
        total = len(ips)

        for ip in ips:
            row = row_by_ip.get(ip)
            try:
                headers = {
                    'X-Action': 'run_exe',
                    'X-Folder-Name': urllib.parse.quote(folder_name),
                    'X-Exe-Name': urllib.parse.quote(exe_name)
                }
                req = urllib.request.Request(f"http://{ip}:{port}/", data=b"", headers=headers)
                with urllib.request.urlopen(req, timeout=5) as resp:
                    if resp.status == 200:
                        success_n += 1
                        self.log(f"✅ [{ip}] 成功開啟遠端程式！", "success")
                        if row:
                            self.ui(lambda r=row: r.set_status("exe_ok"))
            except Exception as e:
                self.log(f"❌ [{ip}] 啟動失敗: {e}", "error")
                if row:
                    self.ui(lambda r=row: r.set_status("error"))

        result_level = "success" if success_n == total else "warn"
        self.log(f"🎉 遠端啟動作業結束（成功 {success_n} / {total}）。", result_level)
        self.ui(lambda: self.set_buttons_state("normal"))

    # ---------------- 3. 遠端關閉 EXE ----------------
    def start_kill_exe_thread(self):
        exe_name = self.exe_entry.get().strip()
        ips = self.get_valid_ips()

        if not exe_name:
            messagebox.showwarning("提醒", "請輸入欲關閉的 EXE 檔名！")
            return
        if not ips:
            messagebox.showwarning("提醒", "請至少輸入一個目標電腦 IP！")
            return

        self.save_config()
        self.set_buttons_state("disabled")
        threading.Thread(target=self.kill_remote_exe, args=(exe_name, ips), daemon=True).start()

    def kill_remote_exe(self, exe_name, ips):
        port = self.get_port()
        
        row_by_ip = {}
        for row in self.rows:
            ip = row.get_ip()
            if ip in ips:
                row_by_ip[ip] = row
                self.ui(lambda r=row: r.set_status("killing"))

        self.log(f"\n🛑 開始發送遠端關閉指令：[{exe_name}]...", "info")
        success_n = 0
        total = len(ips)

        for ip in ips:
            row = row_by_ip.get(ip)
            try:
                headers = {
                    'X-Action': 'kill_exe',
                    'X-Exe-Name': urllib.parse.quote(exe_name)
                }
                req = urllib.request.Request(f"http://{ip}:{port}/", data=b"", headers=headers)
                with urllib.request.urlopen(req, timeout=5) as resp:
                    if resp.status == 200:
                        success_n += 1
                        self.log(f"✅ [{ip}] 已成功強制關閉程式！", "success")
                        if row:
                            self.ui(lambda r=row: r.set_status("kill_ok"))
            except Exception as e:
                self.log(f"❌ [{ip}] 關閉失敗: {e}", "error")
                if row:
                    self.ui(lambda r=row: r.set_status("error"))

        result_level = "success" if success_n == total else "warn"
        self.log(f"🎉 遠端關閉作業結束（成功 {success_n} / {total}）。", result_level)
        self.ui(lambda: self.set_buttons_state("normal"))

    def on_close(self):
        self.save_config()
        self.destroy()


if __name__ == '__main__':
    app = SyncSenderApp()
    app.mainloop()