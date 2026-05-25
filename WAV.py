#MADE BY OMERWAV
import json
import os
import sys
import time
import random
import urllib.request
import urllib.error
from types import SimpleNamespace
 
import pymem
import pymem.process
import win32api
import win32con
 
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(SCRIPT_DIR)
 
# ---------------------------
#  OTOMATIK OFFSETS GUNCELLEYICI
# ---------------------------
 
OFFSETS_URL = "https://raw.githubusercontent.com/a2x/cs2-dumper/refs/heads/main/output/offsets.json"
CLIENT_DLL_URL = "https://raw.githubusercontent.com/a2x/cs2-dumper/refs/heads/main/output/client_dll.json"
 
print("Triggerbot MADE BY OMERWAV")
 
 
def _download_json(url: str, name: str) -> dict:
    """
    Download JSON from GitHub.
    Raise exception if not successful.
    """
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Python triggerbot)"}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status != 200:
                raise RuntimeError(f"HTTP {resp.status} while downloading {name}")
            raw = resp.read().decode("utf-8", errors="replace")
 
        data = json.loads(raw)
        return data
 
    except Exception as e:
        print(f"[ERROR] Could not download {name}: {e}")
        raise
 
 
def _build_field_map(client: dict) -> dict:
    field_map = {}
    for module_name, module_data in client.items():
        if not isinstance(module_data, dict):
            continue
        classes = module_data.get("classes", {})
        for class_name, class_data in classes.items():
            fields = class_data.get("fields", {})
            for field_name, field_value in fields.items():
                if field_name == "m_modelState" and class_name == "CSkeletonInstance":
                    field_name = "m_pBoneArray"
                    field_value += 128
                field_map[field_name] = field_value
    return field_map
 
 
def load_triggerbot_offsets() -> SimpleNamespace:
    offset = _download_json(OFFSETS_URL, "offsets.json")
    client = _download_json(CLIENT_DLL_URL, "client_dll.json")
 
    try:
        dw_entity_list = offset["client.dll"]["dwEntityList"]
        dw_local_pawn = offset["client.dll"]["dwLocalPlayerPawn"]
    except KeyError as e:
        raise RuntimeError(f"Missing expected key in offsets.json: {e}")
 
    field_map = _build_field_map(client)
 
    required_fields = ["m_iTeamNum", "m_iHealth", "m_iIDEntIndex"]
    missing = [name for name in required_fields if name not in field_map]
    if missing:
        raise RuntimeError(
            f"Missing required field offsets in client_dll.json: {', '.join(missing)}"
        )
 
    print("Offsets:")
    print(f"       dwEntityList      = 0x{dw_entity_list:08X}")
    print(f"       dwLocalPlayerPawn = 0x{dw_local_pawn:08X}")
    for name in required_fields:
        print(f"       {name:13s} = 0x{field_map[name]:08X}")
 
    return SimpleNamespace(
        dwEntityList=dw_entity_list,
        dwLocalPlayerPawn=dw_local_pawn,
        m_iTeamNum=field_map["m_iTeamNum"],
        m_iHealth=field_map["m_iHealth"],
        m_iIDEntIndex=field_map["m_iIDEntIndex"],
    )
 
 
class TriggerBot:
    def __init__(self, random_delay: int = 110, min_delay: int = 240,
                 key_bind: str = "C", attack_all: bool = False) -> None:
        self.random_delay = random_delay
        self.min_delay = min_delay
        self.key_bind = key_bind
        self.attack_all = attack_all
 
        self.pm, self.client = self._descriptor()
        self.offsets = load_triggerbot_offsets()
 
    def _descriptor(self):
        pm = pymem.Pymem("cs2.exe")
        client = pymem.process.module_from_name(
            pm.process_handle, "client.dll"
        ).lpBaseOfDll
        return pm, client
 
    def run(self):
        print("\nTriggerBot running.")
        print("Trigger key: LALT")
        while True:
            try:
                # Left ALT
                if not win32api.GetAsyncKeyState(0xA4):
                    time.sleep(0.01)
                    continue
 
                player = self.pm.read_longlong(
                    self.client + self.offsets.dwLocalPlayerPawn
                )
                if not player:
                    time.sleep(0.01)
                    continue
 
                entity_id = self.pm.read_int(
                    player + self.offsets.m_iIDEntIndex
                )
                if entity_id <= 0:
                    time.sleep(0.005)
                    continue
 
                ent_list = self.pm.read_longlong(
                    self.client + self.offsets.dwEntityList
                )
                if not ent_list:
                    time.sleep(0.01)
                    continue
 
                ent_entry = self.pm.read_longlong(
                    ent_list + 0x8 * (entity_id >> 9) + 0x10
                )
 
                entity = self.pm.read_longlong(
                    ent_entry + 112 * (entity_id & 0x1FF)
                )
                if not entity:
                    time.sleep(0.005)
                    continue
 
                entity_team = self.pm.read_int(
                    entity + self.offsets.m_iTeamNum
                )
                player_team = self.pm.read_int(
                    player + self.offsets.m_iTeamNum
                )
 
                if not self.attack_all and entity_team == player_team:
                    time.sleep(0.005)
                    continue
 
                entity_hp = self.pm.read_int(
                    entity + self.offsets.m_iHealth
                )
                if entity_hp <= 0:
                    time.sleep(0.005)
                    continue
 
                delay_in = random.randint(
                    self.min_delay, self.min_delay + self.random_delay
                )
                time.sleep(delay_in / 10000.0)
                win32api.mouse_event(
                    win32con.MOUSEEVENTF_LEFTDOWN, 0, 0
                )
 
                delay_out = random.randint(
                    self.min_delay, self.min_delay + self.random_delay
                )
                time.sleep(delay_out / 10000.0)
                win32api.mouse_event(
                    win32con.MOUSEEVENTF_LEFTUP, 0, 0
                )
 
            except KeyboardInterrupt:
                print("TriggerBot stopped by user.")
                sys.exit(0)
            except Exception as e:
                print(f"[WARN] TriggerBot exception: {e}")
                time.sleep(0.03)
                continue
 
 
if __name__ == "__main__":
    bot = TriggerBot()
    bot.run()
