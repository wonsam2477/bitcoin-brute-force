import os
import json
import hashlib
import random
import signal
import time
import multiprocessing as mp
import ecdsa
import flet as ft
import asyncio

from flet import FontWeight


# ==============================
# Bitcoin Logic Engine
# ==============================
class BitcoinEngine:
    ALPHABET = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'

    @staticmethod
    def base58_encode(b):
        num = int.from_bytes(b, 'big')
        encode = ''
        while num > 0:
            num, rem = divmod(num, 58)
            encode = BitcoinEngine.ALPHABET[rem] + encode
        for byte in b:
            if byte == 0:
                encode = '1' + encode
            else:
                break
        return encode

    @staticmethod
    def private_to_address(private_key_int):
        private_key_bytes = private_key_int.to_bytes(32, 'big')
        sk = ecdsa.SigningKey.from_string(private_key_bytes, curve=ecdsa.SECP256k1)
        vk = sk.verifying_key
        x = vk.to_string()[:32]
        y = vk.to_string()[32:]

        # compressed public key
        if int.from_bytes(y, 'big') % 2 == 0:
            public_key = b'\x02' + x
        else:
            public_key = b'\x03' + x

        sha256 = hashlib.sha256(public_key).digest()
        ripemd160 = hashlib.new('ripemd160', sha256).digest()
        versioned = b'\x00' + ripemd160
        checksum = hashlib.sha256(hashlib.sha256(versioned).digest()).digest()[:4]
        return BitcoinEngine.base58_encode(versioned + checksum)

# ==============================
# Worker Process
# ==============================
def brute_force_worker(start_key, end_key, target_address, shared_count, stop_event, pause_event, found_event, result_queue):
    while not stop_event.is_set():
        if pause_event.is_set():
            time.sleep(0.5)
            continue
        
        # Batch processing for efficiency
        batch_size = 1000
        last_checked = {"key": "", "address": ""}
        for _ in range(batch_size):
            key = random.randint(start_key, end_key)
            address = BitcoinEngine.private_to_address(key)
            last_checked = {"key": hex(key), "address": address}
            
            if address == target_address:
                result_queue.put({"key": hex(key), "address": address, "type": "found"})
                found_event.set()
                stop_event.set()
                return

        result_queue.put({"key": last_checked["key"], "address": last_checked["address"], "type": "update"})
        with shared_count.get_lock():
            shared_count.value += batch_size

# ==============================
# Process Manager
# ==============================
class ProcessManager:
    def __init__(self):
        self.processes = []
        self.manager = mp.Manager()
        self.shared_count = mp.Value('L', 0)
        self.stop_event = mp.Event()
        self.pause_event = mp.Event()
        self.found_event = mp.Event()
        self.result_queue = self.manager.Queue()
        self.start_time = 0

    def start(self, start_key_hex, end_key_hex, target_address, num_processes):
        self.stop_all()
        
        try:
            start_key = int(start_key_hex, 16)
            # End Key 미만 처리를 위해 1을 뺌
            end_key = int(end_key_hex, 16) - 1
        except ValueError:
            return "Invalid hexadecimal format"

        self.shared_count.value = 0
        self.stop_event.clear()
        self.pause_event.clear()
        self.found_event.clear()
        self.start_time = time.time()
        
        self.processes = []
        for _ in range(num_processes):
            p = mp.Process(
                target=brute_force_worker, 
                args=(start_key, end_key, target_address, self.shared_count, 
                      self.stop_event, self.pause_event, self.found_event, self.result_queue)
            )
            p.start()
            self.processes.append(p)
        return None

    def pause(self):
        self.pause_event.set()

    def resume(self):
        self.pause_event.clear()

    def stop_all(self):
        self.stop_event.set()
        for p in self.processes:
            p.terminate()
            p.join()
        self.processes = []

    def get_stats(self):
        count = self.shared_count.value
        elapsed = time.time() - self.start_time if self.start_time > 0 else 0
        rate = count / elapsed if elapsed > 0 else 0
        
        found_data = None
        latest_data = None
        # 큐에서 모든 최신 데이터를 비우고 마지막 데이터와 'found' 데이터 추출
        while not self.result_queue.empty():
            item = self.result_queue.get()
            if item["type"] == "found":
                found_data = item
            else:
                latest_data = item
            
        return {
            "count": count,
            "rate": round(rate, 2),
            "found": found_data,
            "latest": latest_data,
            "is_running": len(self.processes) > 0 and not self.stop_event.is_set(),
            "is_paused": self.pause_event.is_set()
        }

# ==============================
# Flet GUI App
# ==============================
async def main_gui(page: ft.Page):
    page.title = "Bitcoin Puzzle Solver"
    page.theme_mode = ft.ThemeMode.DARK
    page.window_width = 650
    page.window_height = 900
    page.padding = 30

    pm = ProcessManager()

    # UI Elements
    def power_of_two_to_hex(power_str):
        try:
            power = int(power_str)
            return hex(2**power)
        except:
            return ""

    def on_power_change(e):
        start_hex = power_of_two_to_hex(start_power_input.value)
        end_hex = power_of_two_to_hex(end_power_input.value)
        
        start_key_display.value = f"Hex: {start_hex}"
        end_key_display.value = f"Hex: {end_hex}"
        
        # 실제 연산에 사용될 값 업데이트
        start_key_hidden.value = start_hex
        end_key_hidden.value = end_hex
        page.update()

    start_power_input = ft.TextField(
        label="Start Key (2의 n승)", 
        value="70", 
        on_change=on_power_change,
        width=250
    )
    end_power_input = ft.TextField(
        label="End Key (2의 n승)", 
        value="71", 
        on_change=on_power_change,
        width=250
    )
    
    start_key_display = ft.Text(f"Hex: {hex(2**70)}", color="blue", size=12)
    end_key_display = ft.Text(f"Hex: {hex(2**71)}", color="blue", size=12)
    
    # 실제 연산에 전달할 헥사값 저장용
    start_key_hidden = ft.Text(hex(2**70), visible=False)
    end_key_hidden = ft.Text(hex(2**71), visible=False)

    target_addr_input = ft.TextField(label="Target Address", value="1PWo3JeB9jrGwfHDNpdGK54CRas7fsVzXU", border_color="green", expand=True)
    
    cpu_count = mp.cpu_count()
    process_slider = ft.Slider(min=1, max=cpu_count, divisions=cpu_count-1, label="{value} Processes", value=round(cpu_count/2))
    
    status_text = ft.Text("상태: 대기 중", color="grey", size=16)
    count_text = ft.Text("시도 횟수: 0", size=20, weight=ft.FontWeight.BOLD)
    rate_text = ft.Text("속도: 0 key/s", size=16)

    search_box = ft.Container(
        content=ft.Text("검색 중인 데이터가 여기에 표시됩니다.", color="white70"),
        bgcolor="black",
        padding=10,
        border_radius=5,
        expand=True
    )
    
    result_box = ft.Container(
        content=ft.Text("결과가 여기에 표시됩니다.", color="white70"),
        bgcolor="black",
        padding=10,
        border_radius=5,
        expand=True
    )

    async def update_stats():
        while True:
            if len(pm.processes) > 0:
                stats = pm.get_stats()
                count_text.value = f"시도 횟수: {stats['count']:,}"
                rate_text.value = f"속도: {stats['rate']:,} key/s"
                
                if stats['latest']:
                    search_box.content = ft.Column([
                        ft.Text(f"Last Key: {stats['latest']['key']}", size=12, color="blue"),
                        ft.Text(f"Last Addr: {stats['latest']['address']}", size=12, color="blue"),
                    ])

                if stats['found']:
                    status_text.value = "🎯 FOUND! 축하합니다!"
                    status_text.color = "green"
                    result_box.content = ft.Column([
                        ft.Text(f"Address: {stats['found']['address']}", color="yellow", weight=ft.FontWeight.BOLD),
                        ft.Text(f"Private Key: {stats['found']['key']}", color="yellow", weight=ft.FontWeight.BOLD, selectable=True),
                    ])
                    # Save to file
                    with open("result.json", "w") as f:
                        json.dump(stats['found'], f)
                    
                    start_btn.disabled = False
                    pause_btn.disabled = True
                    stop_btn.disabled = True
                    
                page.update()
            await asyncio.sleep(0.5)

    def on_start_click(e):
        err = pm.start(start_key_hidden.value, end_key_hidden.value, target_addr_input.value, int(process_slider.value))
        if err:
            page.snack_bar = ft.SnackBar(ft.Text(err))
            page.snack_bar.open = True
        else:
            status_text.value = "🚀 연산 중..."
            status_text.color = "blue"
            start_btn.disabled = True
            pause_btn.disabled = False
            stop_btn.disabled = False
            pause_btn.text = "일시정지"
        page.update()

    def on_pause_click(e):
        if pm.pause_event.is_set():
            pm.resume()
            status_text.value = "🚀 연산 중..."
            status_text.color = "blue"
            pause_btn.text = "일시정지"
        else:
            pm.pause()
            status_text.value = "⏸️ 일시정지됨"
            status_text.color = "orange"
            pause_btn.text = "재개"
        page.update()

    def on_stop_click(e):
        pm.stop_all()
        status_text.value = "⛔ 중단됨"
        status_text.color = "red"
        start_btn.disabled = False
        pause_btn.disabled = True
        stop_btn.disabled = True
        page.update()

    start_btn = ft.Button("시작", icon=ft.icons.Icons.PLAY_ARROW, on_click=on_start_click, bgcolor="blue", color="white")
    pause_btn = ft.Button("일시정지", icon=ft.icons.Icons.PAUSE, on_click=on_pause_click, disabled=True)
    stop_btn = ft.Button("중단", icon=ft.icons.Icons.STOP, on_click=on_stop_click, disabled=True, bgcolor="red", color="white")

    # Layout
    page.add(
        ft.Column([
            ft.Text("Bitcoin Brute Force Solver", size=30, weight=ft.FontWeight.BOLD),
            ft.Divider(),
            ft.Row([
                ft.Column([start_power_input, start_key_display]),
                ft.Column([end_power_input, end_key_display]),
            ], alignment=ft.MainAxisAlignment.START),
            ft.Row([target_addr_input]),
            ft.Text("프로세스 수 선택:"),
            process_slider,
            ft.Row([start_btn, pause_btn, stop_btn], alignment=ft.MainAxisAlignment.CENTER),
            ft.Divider(),
            status_text,
            count_text,
            rate_text,
            ft.Text("검색한 결과:"),
            search_box,
            ft.Text("발견된 결과:"),
            result_box
        ], scroll=ft.ScrollMode.AUTO)
    )

    # Start background stats update
    asyncio.create_task(update_stats())

if __name__ == "__main__":
    # Multiprocessing support for macOS/Windows
    mp.freeze_support()
    ft.run(main=main_gui)
