"""
GTA San Andreas Discord Rich Presence
Shows money, health and armor.
Works with GTA SA v1.0 (US) single-player only.
"""
import time
import traceback

from pypresence import Presence
import pymem
import pymem.exception

# ---------------- SETTINGS ----------------
CLIENT_ID = "1577565229230067822"
LARGE_IMAGE = "gtasa_logo"
LARGE_TEXT = "Made by Radahn.x"
SMALL_IMAGE = "cj"
SMALL_TEXT = "CJ"
UPDATE_INTERVAL = 15  # seconds
# ------------------------------------------

PROCESS_NAMES = ["gta_sa.exe", "gta-sa.exe"]

# GTA SA v1.0 memory addresses
PLAYER_PED_PTR = 0xB6F5F0
HEALTH_OFFSET = 0x540
ARMOR_OFFSET = 0x548
MONEY_ADDR = 0xB7CE50


def find_game():
    for name in PROCESS_NAMES:
        try:
            pm = pymem.Pymem(name)
            print(f"[+] Game found: {name}")
            return pm
        except pymem.exception.ProcessNotFound:
            continue
        except Exception as e:
            print(f"[!] Could not open {name}: {e}")
    return None


def read_data(pm):
    ped = pm.read_int(PLAYER_PED_PTR)
    if not ped:
        return None  # menu / loading
    money = pm.read_int(MONEY_ADDR)
    health = int(pm.read_float(ped + HEALTH_OFFSET))
    armor = int(pm.read_float(ped + ARMOR_OFFSET))
    health = max(0, min(health, 999))
    armor = max(0, min(armor, 999))
    return money, health, armor


def connect_discord():
    while True:
        try:
            rpc = Presence(CLIENT_ID)
            rpc.connect()
            print("[+] Connected to Discord.")
            return rpc
        except Exception as e:
            print(f"[!] Discord not available ({e}). Retrying in 5s...")
            time.sleep(5)


def update(rpc, start, details, state):
    data = dict(details=details, state=state, start=start)
    if LARGE_IMAGE:
        data["large_image"] = LARGE_IMAGE
        data["large_text"] = LARGE_TEXT
    if SMALL_IMAGE:
        data["small_image"] = SMALL_IMAGE
        data["small_text"] = SMALL_TEXT
    rpc.update(**data)


def main():
    if not CLIENT_ID.isdigit():
        print("[X] CLIENT_ID must contain only numbers.")
        return

    rpc = connect_discord()
    start = None
    pm = None
    game_was_running = False
    print("Running. Press Ctrl+C to stop.\n")

    while True:
        try:
            if pm is None:
                pm = find_game()
                if pm is not None:
                    start = int(time.time())
                    game_was_running = True

            if pm is None:
                # Oyun daha önce açıldıysa ve şimdi kapandıysa programdan tamamen çık
                if game_was_running:
                    print("[-] Game closed. Exiting program...")
                    try:
                        rpc.clear()
                        rpc.close()
                    except Exception:
                        pass
                    break
            else:
                data = read_data(pm)
                if data is None:
                    print("[-] Menu or loading screen.")
                    update(rpc, start, "GTA San Andreas", "Loading...")
                else:
                    money, health, armor = data
                    print(f"[OK] ${money} | HP {health} | Armor {armor}")
                    update(
                        rpc,
                        start,
                        f"${money:,} | HP: {health} | Armor: {armor}",
                        "Roaming Los Santos",
                    )

        except (pymem.exception.MemoryReadError, pymem.exception.ProcessError):
            print("[!] Game closed or memory unreadable. Exiting program...")
            try:
                rpc.clear()
                rpc.close()
            except Exception:
                pass
            break
        except Exception as e:
            print(f"[!] Discord connection lost ({e}). Reconnecting...")
            try:
                rpc.close()
            except Exception:
                pass
            rpc = connect_discord()

        time.sleep(UPDATE_INTERVAL)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception:
        traceback.print_exc()