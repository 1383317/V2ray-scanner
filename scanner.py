import customtkinter as ctk
from tkinter import filedialog
import threading
import concurrent.futures
import os
import re
import glob
import socket
import base64
import time
import json
import requests
import subprocess
import urllib.parse
from urllib.parse import urlparse, unquote

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class ConfigScannerApp(ctk.CTk):

    def __init__(self):
        super().__init__()
        self.title("") 
        self.geometry("620x790") # Height increased for Progress Bar
        self.resizable(False, False)
        self.overrideredirect(True) 
        self.configure(fg_color="#1a1a1a") 

        self.script_dir = os.path.dirname(os.path.abspath(__file__))
        self.xray_path = os.path.join(self.script_dir, "xray.exe")
        self.temp_json_path = os.path.join(self.script_dir, "temp_xray.json")
        self.top_configs_list = [] 
        
        self.stop_tcp_flag = False
        self.stats_lock = threading.Lock()
        self.total_links = 0
        self.tested_count = 0
        self.passed_count = 0

        self.setup_ui()

    def setup_ui(self):
        # Title Bar
        self.title_bar = ctk.CTkFrame(self, height=40, corner_radius=0, fg_color="#111111")
        self.title_bar.pack(fill="x")
        self.title_label = ctk.CTkLabel(self.title_bar, text="🛰 VPN Config Scanner (Turbo Edition)", font=ctk.CTkFont(size=14, weight="bold"))
        self.title_label.pack(side="left", padx=10)
        self.close_button = ctk.CTkButton(self.title_bar, text="✖", width=30, height=25, fg_color="#990000", command=self.destroy)
        self.close_button.pack(side="right", padx=5, pady=5)
        self.minimize_button = ctk.CTkButton(self.title_bar, text="—", width=30, height=25, command=self.iconify)
        self.minimize_button.pack(side="right", padx=5, pady=5)
        self.title_bar.bind("<Button-1>", self.start_move)
        self.title_bar.bind("<B1-Motion>", self.do_move)

        # Logo
        self.logo = ctk.CTkLabel(self, text="VPN SCANNER", font=ctk.CTkFont(size=24, weight="bold"))
        self.logo.pack(pady=(15, 0))

        # Controls
        self.select_button = ctk.CTkButton(self, text="📁 Select Folder with Files", command=self.select_folder)
        self.select_button.pack(pady=10)
        self.start_button = ctk.CTkButton(self, text="🚀 Start Scanning", command=self.start_scan, state="disabled")
        self.start_button.pack(pady=5)
        self.skip_button = ctk.CTkButton(self, text="⏭ Skip TCP & Proceed", command=self.skip_tcp, state="disabled", fg_color="#d35400", hover_color="#e67e22")
        self.skip_button.pack(pady=5)
        self.copy_button = ctk.CTkButton(self, text="📋 Copy Top 21 Configs", command=self.copy_to_clipboard, state="disabled", fg_color="#27ae60")
        self.copy_button.pack(pady=5)

        # Stats Panel
        self.stats_frame = ctk.CTkFrame(self, fg_color="#2b2b2b", corner_radius=8)
        self.stats_frame.pack(pady=10, padx=20, fill="x")
        
        self.total_label = ctk.CTkLabel(self.stats_frame, text="Total: 0", font=ctk.CTkFont(weight="bold"), text_color="#00a8ff")
        self.total_label.pack(side="left", expand=True, pady=5)
        self.tested_label = ctk.CTkLabel(self.stats_frame, text="Tested: 0", font=ctk.CTkFont(weight="bold"), text_color="#fbc531")
        self.tested_label.pack(side="left", expand=True, pady=5)
        self.passed_label = ctk.CTkLabel(self.stats_frame, text="Passed: 0", font=ctk.CTkFont(weight="bold"), text_color="#4cd137")
        self.passed_label.pack(side="left", expand=True, pady=5)

        # Progress Bar (New Feature)
        self.progress_bar = ctk.CTkProgressBar(self, width=580, height=10, progress_color="#00a8ff")
        self.progress_bar.pack(pady=(0, 10))
        self.progress_bar.set(0)

        # Logs
        self.status_label = ctk.CTkLabel(self, text="Please select a folder containing sub*.txt files.", wraplength=500)
        self.status_label.pack(pady=5)
        self.result_box = ctk.CTkTextbox(self, width=580, height=220)
        self.result_box.pack(pady=10)

        self.create_loader()

    def start_move(self, event):
        self.x = event.x
        self.y = event.y

    def do_move(self, event):
        self.geometry(f'+{event.x_root - self.x}+{event.y_root - self.y}')

    def create_loader(self):
        import itertools
        self.loading_text = ctk.CTkLabel(self, text="VPN SCANNER", font=ctk.CTkFont(size=14, weight="bold"))
        self.loading_text.pack(pady=5)
        self.loading_dots = itertools.cycle(['.', '..', '...'])

    def start_loader(self):
        self.loader_running = True
        self.animate_loader()

    def animate_loader(self):
        if self.loader_running:
            dots = next(self.loading_dots)
            self.loading_text.configure(text=f"SCANNING {dots}")
            self.after(500, self.animate_loader)

    def stop_loader(self):
        self.loader_running = False
        self.loading_text.configure(text="VPN SCANNER")

    def select_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder_path = folder
            self.status_label.configure(text=f"📂 Selected Folder: {folder}")
            self.start_button.configure(state="normal")

    def append_result(self, text):
        self.result_box.insert("end", text + "\n")
        self.result_box.see("end")

    def copy_to_clipboard(self):
        if self.top_configs_list:
            final_text = "\n".join(self.top_configs_list)
            self.clipboard_clear()
            self.clipboard_append(final_text)
            self.append_result("📋 Top configs copied to clipboard!")

    def update_ui_stats(self):
        self.tested_label.configure(text=f"Tested: {self.tested_count}")
        self.passed_label.configure(text=f"Passed: {self.passed_count}")
        if self.total_links > 0:
            progress = min(self.tested_count / self.total_links, 1.0)
            self.progress_bar.set(progress)

    def skip_tcp(self):
        self.stop_tcp_flag = True
        self.skip_button.configure(state="disabled")
        self.append_result("⚠️ Stopping TCP scan... Preparing to proceed with current passed configs.")

    def start_scan(self):
        if not os.path.exists(self.xray_path):
            self.append_result(f"❌ ERROR: 'xray.exe' not found at {self.xray_path}!")
            return

        self.result_box.delete("1.0", "end")
        self.copy_button.configure(state="disabled")
        self.skip_button.configure(state="normal")
        self.stop_tcp_flag = False
        self.top_configs_list = []
        
        self.tested_count = 0
        self.passed_count = 0
        self.total_links = 0
        self.progress_bar.set(0)
        
        self.total_label.configure(text="Total: 0")
        self.update_ui_stats()

        self.start_loader()
        threading.Thread(target=self.run_scan).start()

    def ping_worker(self, link):
        if self.stop_tcp_flag:
            return None

        if link.startswith("vmess://"):
            host, port, _ = self.decode_vmess(link)
            protocol = 'vmess'
        else:
            host, port, _ = self.decode_others(link)
            if link.startswith("vless://"): protocol = 'vless'
            elif link.startswith("ss://"): protocol = 'ss'
            elif link.startswith("trojan://"): protocol = 'trojan'
            else: return None

        if not host or not port: 
            with self.stats_lock:
                self.tested_count += 1
            return None

        latency = self.measure_tcp_ping(host, port)
        
        with self.stats_lock:
            self.tested_count += 1
            if self.tested_count % 10 == 0 or self.tested_count == self.total_links: 
                self.after(0, self.update_ui_stats)

            if latency is not None and latency <= 800:
                self.passed_count += 1
                return {'link': link, 'latency': latency, 'protocol': protocol}
        return None

    def run_scan(self):
        all_valid_configs = []
        file_pattern = os.path.join(self.folder_path, "sub*.txt")
        files = glob.glob(file_pattern)

        if not files:
            self.append_result("⚠️ No files found matching sub*.txt.")
            self.stop_loader()
            self.skip_button.configure(state="disabled")
            return

        all_links = []
        for file in files:
            all_links.extend(self.extract_links_from_file(file))

        self.total_links = len(all_links)
        self.after(0, lambda: self.total_label.configure(text=f"Total: {self.total_links}"))

        if self.total_links == 0:
            self.append_result("⚠️ No valid VPN links found.")
            self.stop_loader()
            self.skip_button.configure(state="disabled")
            return

        self.append_result(f"📄 Found {self.total_links} links. Phase 1: Fast TCP Ping...")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=100) as executor:
            futures = [executor.submit(self.ping_worker, link) for link in all_links]
            for future in concurrent.futures.as_completed(futures):
                if self.stop_tcp_flag:
                    break
                try:
                    res = future.result()
                    if res:
                        all_valid_configs.append(res)
                except Exception:
                    pass

        self.after(0, self.update_ui_stats)
        self.after(0, lambda: self.skip_button.configure(state="disabled"))

        if not all_valid_configs:
            self.append_result("⚠️ No configs passed the initial TCP ping test.")
            self.stop_loader()
            return

        all_valid_configs.sort(key=lambda x: x['latency'])
        candidates = all_valid_configs[:50]
        
        self.progress_bar.set(0) # Reset progress bar for phase 2
        self.append_result(f"\n🚀 Phase 2: Testing Real Delay for Top {len(candidates)} Configs...")
        
        successful_configs = []
        for i, config in enumerate(candidates):
            self.after(0, lambda i=i, c=len(candidates): self.status_label.configure(text=f"⚡ Real Delay: {i+1}/{c}..."))
            self.after(0, lambda i=i, c=len(candidates): self.progress_bar.set((i+1)/c))
            
            delay = self.measure_real_delay(config['link'])
            
            if delay:
                config['real_delay'] = delay
                successful_configs.append(config)
                self.append_result(f"[+] [{config['protocol'].upper()}] - Delay: {delay}ms")

        if not successful_configs:
            self.append_result("\n❌ All configs failed the Real Delay test.")
            self.stop_loader()
            return

        successful_configs.sort(key=lambda x: x['real_delay'])
        top_21 = successful_configs[:21]
        
        for i, config in enumerate(top_21):
            rank_name = f"Top {i+1}"
            config['remark'] = rank_name
            self.top_configs_list.append(f"{config['link']} # {rank_name} - {config['real_delay']}ms")

        self.save_to_21(top_21)
        self.after(0, lambda: self.copy_button.configure(state="normal"))
        self.after(0, lambda: self.status_label.configure(text="✅ Scanning completed."))
        self.append_result(f"\n✅ Process finished. Saved to: 21.txt")
        self.stop_loader()

    def generate_xray_json(self, link, local_port=10808):
        config = {
            "log": {"loglevel": "none"},
            "inbounds": [{"port": local_port, "listen": "127.0.0.1", "protocol": "socks"}],
            "outbounds": [],
            "dns": {"servers": ["8.8.8.8", "1.1.1.1"]}
        }
        outbound = {"protocol": "", "settings": {}, "streamSettings": {"network": "tcp"}}
        
        if link.startswith("vless://"):
            try:
                parsed = urlparse(link)
                qs = {k: v[0] for k, v in urllib.parse.parse_qs(parsed.query).items()}
                outbound["protocol"] = "vless"
                outbound["settings"] = {"vnext": [{"address": parsed.hostname, "port": int(parsed.port), "users": [{"id": parsed.username, "encryption": qs.get("encryption", "none")}]}]}
                net = qs.get("type", "tcp")
                sec = qs.get("security", "none")
                outbound["streamSettings"]["network"] = net
                if sec == "tls":
                    outbound["streamSettings"]["security"] = "tls"
                    outbound["streamSettings"]["tlsSettings"] = {"serverName": qs.get("sni", parsed.hostname)}
                elif sec == "reality":
                    outbound["streamSettings"]["security"] = "reality"
                    outbound["streamSettings"]["realitySettings"] = {"serverName": qs.get("sni", parsed.hostname), "publicKey": qs.get("pbk", ""), "shortId": qs.get("sid", "")}
            except: return None
        elif link.startswith("vmess://"):
            try:
                raw = base64.b64decode(link[8:] + '===').decode('utf-8')
                data = json.loads(re.findall(r'{.*}', raw)[0])
                add = data.get("add", "")
                outbound["protocol"] = "vmess"
                outbound["settings"] = {"vnext": [{"address": add, "port": int(data.get("port", 443)), "users": [{"id": data.get("id", ""), "security": "auto"}]}]}
                outbound["streamSettings"]["network"] = data.get("net", "tcp")
            except: return None
        else: return None

        config["outbounds"].append(outbound)
        return json.dumps(config)

    def measure_real_delay(self, link):
        config_str = self.generate_xray_json(link)
        if not config_str: return None
        with open(self.temp_json_path, "w") as f: f.write(config_str)
        proc = None
        try:
            startupinfo = None
            if os.name == 'nt':
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            proc = subprocess.Popen([self.xray_path, "-c", self.temp_json_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, startupinfo=startupinfo)
            time.sleep(1.2) 
            start_time = time.time()
            proxies = {"http": "socks5h://127.0.0.1:10808", "https": "socks5h://127.0.0.1:10808"}
            resp = requests.get("https://cp.cloudflare.com/generate_204", proxies=proxies, timeout=3.5)
            if resp.status_code == 204: return int((time.time() - start_time) * 1000)
            return None
        except: return None
        finally:
            if proc:
                try: proc.kill()
                except: pass

    def measure_tcp_ping(self, host, port, timeout=2):
        try:
            start = time.time()
            sock = socket.create_connection((host, port), timeout=timeout)
            sock.close()
            return int((time.time() - start) * 1000)
        except: return None

    def extract_links_from_file(self, file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            return re.findall(r'(vmess://[^\s]+|vless://[^\s]+)', f.read())

    def decode_vmess(self, link):
        try:
            raw = base64.b64decode(link[8:] + '===').decode('utf-8')
            data = json.loads(re.findall(r'{.*}', raw)[0])
            return data.get('add'), int(data.get('port')), data.get('ps', '')
        except: return None, None, ''

    def decode_others(self, link):
        try:
            parsed = urlparse(link)
            remark = unquote(link.split('#')[-1]) if '#' in link else ''
            return parsed.hostname, parsed.port, remark
        except: return None, None, ''

    def save_to_21(self, configs):
        file_path = os.path.join(self.folder_path, "21.txt")
        lines = [f"{c['link']} # {c['remark']} - {c['real_delay']}ms" for c in configs]
        if lines:
            with open(file_path, "w", encoding='utf-8') as f:
                f.write("\n".join(lines))
        if os.path.exists(self.temp_json_path):
            try: os.remove(self.temp_json_path)
            except: pass

if __name__ == "__main__":
    app = ConfigScannerApp()
    app.mainloop()