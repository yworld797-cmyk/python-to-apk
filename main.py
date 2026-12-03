import os
import re
import threading
from datetime import datetime
from urllib.parse import urlparse

import requests
from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.utils import platform

KV = r"""
<RootUI>:
    orientation: "vertical"
    padding: dp(18)
    spacing: dp(12)
    canvas.before:
        Color:
            rgba: (0.045, 0.065, 0.11, 1)
        Rectangle:
            pos: self.pos
            size: self.size
    Label:
        text: "گۆڕینی MAC بۆ M3U"
        font_size: "23sp"
        bold: True
        color: (0.35, 0.8, 1, 1)
        size_hint_y: None
        height: dp(52)
    Label:
        text: "لینکی پۆرتاڵی IPTV و MAC ـی خۆت بنووسە"
        font_size: "14sp"
        color: (0.85, 0.89, 0.95, 1)
        size_hint_y: None
        height: dp(35)
    TextInput:
        id: portal
        hint_text: "https://example.com:8080"
        multiline: False
        size_hint_y: None
        height: dp(52)
        padding: dp(12), dp(14)
        background_color: (0.12, 0.16, 0.23, 1)
        foreground_color: (1, 1, 1, 1)
        hint_text_color: (0.65, 0.7, 0.78, 1)
    TextInput:
        id: mac
        hint_text: "00:1A:79:XX:XX:XX"
        multiline: False
        size_hint_y: None
        height: dp(52)
        padding: dp(12), dp(14)
        background_color: (0.12, 0.16, 0.23, 1)
        foreground_color: (1, 1, 1, 1)
        hint_text_color: (0.65, 0.7, 0.78, 1)
    Button:
        text: "دەستپێکردنی وەرگرتنی کەناڵەکان"
        size_hint_y: None
        height: dp(54)
        background_normal: ""
        background_color: (0.08, 0.48, 0.78, 1)
        on_release: root.start_job()
    Label:
        id: status
        text: "ئامادەیە"
        color: (0.9, 0.92, 0.96, 1)
        text_size: self.width, None
        halign: "center"
        valign: "middle"
    Label:
        id: output
        text: ""
        color: (0.45, 0.9, 0.65, 1)
        text_size: self.width, None
        halign: "center"
        valign: "middle"
    Widget:
        size_hint_y: 1
    Label:
        text: "تەنها بە MAC و پۆرتاڵێک بەکاریبهێنە کە مۆڵەتی بەکارهێنانی هەیە"
        font_size: "11sp"
        color: (0.65, 0.7, 0.78, 1)
        size_hint_y: None
        height: dp(35)
"""

class RootUI(BoxLayout):
    def set_status(self, message):
        self.ids.status.text = message

    def start_job(self):
        portal = self.ids.portal.text.strip()
        mac = self.ids.mac.text.strip().upper()
        if not portal or not mac:
            self.set_status("تکایە هەردوو خانەکە پڕ بکەرەوە.")
            return
        self.ids.output.text = ""
        self.set_status("پەیوەندی بە سێرڤەرەوە دەکرێت...")
        threading.Thread(target=self.run_job, args=(portal, mac), daemon=True).start()

    def run_job(self, portal, mac):
        try:
            if "://" not in portal:
                portal = "http://" + portal
            parsed = urlparse(portal)
            if not parsed.hostname:
                raise ValueError("لینکی سێرڤەر دروست نییە.")
            scheme = parsed.scheme or "http"
            default_port = 443 if scheme == "https" else 80
            base_url = f"{scheme}://{parsed.hostname}:{parsed.port or default_port}"
            session = requests.Session()
            session.cookies.update({"mac": mac})
            session.headers.update({
                "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36",
                "Referer": f"{base_url}/c/",
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "X-Requested-With": "XMLHttpRequest",
            })

            handshake_url = f"{base_url}/portal.php?action=handshake&type=stb&token=&JsHttpRequest=1-xml"
            response = session.get(handshake_url, headers={"Authorization": f"MAC {mac}"}, timeout=20)
            response.raise_for_status()
            token = response.json()["js"]["token"]
            if not token:
                raise RuntimeError("Token وەرنەگیرا.")

            Clock.schedule_once(lambda dt: self.set_status("Token وەرگیرا؛ زانیاری بەشداری دەخوێندرێتەوە..."))
            info_url = f"{base_url}/portal.php?type=account_info&action=get_main_info&JsHttpRequest=1-xml"
            info_res = session.get(info_url, headers={"Authorization": f"Bearer {token}"}, timeout=20)
            info_res.raise_for_status()
            info = info_res.json().get("js", {})
            returned_mac = info.get("mac", mac)
            phone_or_expiry = info.get("phone", "N/A")

            genre_url = f"{base_url}/server/load.php?type=itv&action=get_genres&JsHttpRequest=1-xml"
            genre_res = session.get(genre_url, headers={"Authorization": f"Bearer {token}"}, timeout=20)
            genre_res.raise_for_status()
            genres = genre_res.json()["js"]
            group_info = {str(g.get("id")): g.get("title", "گشتی") for g in genres}

            channels_url = f"{base_url}/portal.php?type=itv&action=get_all_channels&JsHttpRequest=1-xml"
            channels_res = session.get(channels_url, headers={"Authorization": f"Bearer {token}"}, timeout=20)
            channels_res.raise_for_status()
            channels = channels_res.json()["js"]["data"]

            out_dir = App.get_running_app().user_data_dir
            safe_host = re.sub(r"[^A-Za-z0-9]+", "_", parsed.hostname)
            filename = f"{safe_host}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.m3u"
            out_path = os.path.join(out_dir, filename)
            count = 0
            with open(out_path, "w", encoding="utf-8") as f:
                f.write("#EXTM3U\n")
                for ch in channels:
                    group_id = str(ch.get("tv_genre_id", "0"))
                    group_name = group_info.get(group_id, "گشتی")
                    name = str(ch.get("name", "کەناڵی نەناسراو")).replace("\n", " ")
                    logo = str(ch.get("logo", "")).replace('"', "")
                    cmds = ch.get("cmds") or [{}]
                    raw = str(cmds[0].get("url", ""))
                    cmd_url = raw.replace("ffmpeg ", "")
                    if "localhost" in cmd_url:
                        match = re.search(r"/ch/(\d+)", cmd_url)
                        if match:
                            cmd_url = f"{base_url}/play/live.php?mac={mac}&stream={match.group(1)}&extension=ts"
                    if not cmd_url:
                        continue
                    f.write(f'#EXTINF:-1 tvg-logo="{logo}" group-title="{group_name}",{name}\n')
                    f.write(cmd_url + "\n")
                    count += 1

            result = f"MAC: {returned_mac}\nزانیاری: {phone_or_expiry}\nکەناڵ: {count}\nفایل: {out_path}"
            Clock.schedule_once(lambda dt, msg=result: self.finish_ok(msg))
        except Exception as exc:
            msg = f"هەڵە: {exc}"
            Clock.schedule_once(lambda dt, m=msg: self.set_status(m))

    def finish_ok(self, message):
        self.set_status("بە سەرکەوتوویی تەواو بوو.")
        self.ids.output.text = message

class MacToM3UApp(App):
    def build(self):
        self.title = "MAC to M3U"
        Builder.load_string(KV)
        return RootUI()

if __name__ == "__main__":
    MacToM3UApp().run()
