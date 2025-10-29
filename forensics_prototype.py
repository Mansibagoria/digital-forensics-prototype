import platform
import socket
import datetime
import os
from pathlib import Path
import json
import random
import shutil
import sqlite3
import hashlib

from faker import Faker
from browser_history.browsers import Chrome, Edge, Firefox

# ----------------- CONFIG -----------------
MOCK_MODE = True  # keep True to always use mock/generated data
fake = Faker()
# ------------------------------------------

def get_user_input():
    name = input("Enter Name: ")
    aadhaar = input("Enter Aadhaar (mock): ")
    phone = input("Enter Phone (mock): ")
    return {"Name": name, "Aadhaar": aadhaar, "Phone": phone}

def get_device_info():
    return {
        "OS": platform.system(),
        "OS Version": platform.version(),
        "Platform": platform.platform(),
        "Machine": platform.machine(),
        "Processor": platform.processor(),
        "Hostname": socket.gethostname(),
        "IP": socket.gethostbyname(socket.gethostname()),
        "Python Version": platform.python_version(),
    }

# ----------------- Browser history (Chrome copy + Edge/Firefox) -----------------
def get_browser_history(limit=10):
    history_data = []
    try:
        base = Path(os.getenv("LOCALAPPDATA") or "") / "Google" / "Chrome" / "User Data"
        candidates = list(base.glob("*/History"))
        for path in candidates:
            try:
                temp_copy = Path("chrome_history_copy.db")
                shutil.copy2(path, temp_copy)
                conn = sqlite3.connect(temp_copy)
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT url, last_visit_time FROM urls ORDER BY last_visit_time DESC LIMIT ?", (limit,)
                )
                epoch_start = datetime.datetime(1601, 1, 1)
                for url, ts in cursor.fetchall():
                    try:
                        ts_converted = epoch_start + datetime.timedelta(microseconds=int(ts))
                    except Exception:
                        ts_converted = epoch_start
                    history_data.append({
                        "browser": f"Chrome ({path.parent.name})",
                        "url": url,
                        "time": ts_converted
                    })
                conn.close()
                os.remove(temp_copy)
            except Exception:
                continue
    except Exception:
        pass

    for Browser in [Edge, Firefox]:
        try:
            browser = Browser()
            hist = browser.fetch()
            recent = hist.histories[-limit:]
            for url, ts in recent:
                history_data.append({
                    "browser": Browser.__name__,
                    "url": url,
                    "time": ts
                })
        except Exception:
            continue

    history_data.sort(key=lambda x: x["time"], reverse=True)
    return history_data[:limit]

# ----------------- Recent files -----------------
def get_recent_files(limit=10):
    home = Path.home()
    recent_files = []
    for folder in ["Downloads", "Documents"]:
        path = home / folder
        if path.exists():
            files = sorted(path.glob("**/*.*"), key=os.path.getmtime, reverse=True)
            for f in files[:limit]:
                recent_files.append({"folder": folder, "file": str(f), "modified": datetime.datetime.fromtimestamp(f.stat().st_mtime)})
    return recent_files[:limit]

# ----------------- Existing mock generators -----------------
def generate_call_logs(n=5):
    return [
        {
            "type": random.choice(["incoming", "outgoing"]),
            "number": fake.phone_number(),
            "duration": f"{random.randint(10, 300)}s",
            "time": fake.date_time_this_month(),
        }
        for _ in range(n)
    ]

def generate_sms_logs(n=5):
    return [
        {
            "direction": random.choice(["sent", "received"]),
            "number": fake.phone_number(),
            "time": fake.date_time_this_month(),
        }
        for _ in range(n)
    ]

# ----------------- NEW: Mock Installed Apps -----------------
def generate_installed_apps(n=12):
    sample_apps = [
        ("WhatsApp", "com.whatsapp"),
        ("Chrome", "com.google.chrome"),
        ("Gmail", "com.google.android.gm"),
        ("Instagram", "com.instagram.android"),
        ("Maps", "com.google.android.apps.maps"),
        ("YouTube", "com.google.android.youtube"),
        ("Facebook", "com.facebook.katana"),
        ("Telegram", "org.telegram.messenger"),
        ("Signal", "org.thoughtcrime.securesms"),
        ("Snapchat", "com.snapchat.android"),
        ("Paytm", "net.one97.paytm"),
        ("Netflix", "com.netflix.mediaclient"),
    ]
    apps = []
    for i in range(n):
        name, pkg = random.choice(sample_apps)
        installed_at = fake.date_time_between(start_date='-1y', end_date='now')
        apps.append({
            "app_name": name,
            "package": pkg + (f".{i}" if i>0 else ""),
            "installed_at": installed_at.isoformat(),
            "version": f"{random.randint(1,5)}.{random.randint(0,9)}.{random.randint(0,99)}",
            "note": "MOCK_APP"
        })
    return apps

# ----------------- NEW: Mock Wi-Fi Connection History -----------------
def generate_wifi_history(n=8):
    ssids = ["Home_WiFi", "Campus_WiFi", "Cafe_FreeWiFi", "MobileHotspot", "OfficeNet", "Library_WiFi"]
    wifi = []
    base = datetime.datetime.now() - datetime.timedelta(days=15)
    for i in range(n):
        t = (base + datetime.timedelta(hours=random.randint(1,360))).isoformat()
        ssid = random.choice(ssids)
        ip = f"192.168.{random.randint(0,255)}.{random.randint(1,254)}"
        mac = ":".join(f"{random.randint(0,255):02x}" for _ in range(6))
        wifi.append({
            "ssid": ssid,
            "ip": ip,
            "mac": mac,
            "time": t,
            "note": "MOCK_WIFI"
        })
    wifi.sort(key=lambda x: x["time"], reverse=True)
    return wifi

# ----------------- NEW: Mock Location History -----------------
def generate_location_history(n=20, center=(28.7041, 77.1025)):
    base_lat, base_lon = center
    trail = []
    start = datetime.datetime.now() - datetime.timedelta(days=7)
    for i in range(n):
        lat = base_lat + random.uniform(-0.05, 0.05)
        lon = base_lon + random.uniform(-0.05, 0.05)
        t = (start + datetime.timedelta(minutes=30*i)).isoformat()
        trail.append({
            "time": t,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "accuracy_m": random.choice([5, 10, 20, 50]),
            "provider": random.choice(["gps", "network"]),
            "note": "MOCK_LOCATION"
        })
    trail.sort(key=lambda x: x["time"], reverse=True)
    return trail

# ----------------- NEW: Mock Social Media Interaction Logs -----------------
def generate_social_media_logs(n=18):
    actions = ["Liked a post", "Commented on a post", "Uploaded a photo", "Shared a reel", "Added a story", "Followed a user"]
    platforms = ["Instagram", "Facebook", "Twitter", "YouTube", "LinkedIn"]
    logs = []
    for _ in range(n):
        logs.append({
            "platform": random.choice(platforms),
            "action": random.choice(actions),
            "target": fake.word().capitalize(),
            "time": fake.date_time_this_month().isoformat(),
            "note": "MOCK_SOCIAL"
        })
    logs.sort(key=lambda x: x["time"], reverse=True)
    return logs

# ----------------- Utility: SHA256 & save -----------------
def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

def snapshot_with_hash(snapshot, filename="forensics_snapshot.json"):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, default=str, indent=2)
    sha = file_sha256(filename)
    meta = {"snapshot_file": filename, "sha256": sha, "generated_at": datetime.datetime.now().isoformat(), "note": "MOCK_SNAPSHOT"}
    with open(filename + ".meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(f"\n📁 Snapshot saved -> {filename}")
    print(f"🔐 SHA256 -> {sha}")
    print(f"📁 Meta saved -> {filename}.meta.json")

# ----------------- Display data (updated to include new features) -----------------
def display_data(metadata, device_info, browser_history, recent_files, call_logs, sms_logs,
                 installed_apps=None, wifi_history=None, location_history=None, social_logs=None, contacts=None):
    print("\n=== User Metadata ===")
    for k, v in metadata.items():
        print(f"{k}: {v}")

    print("\n=== Device Info ===")
    for k, v in device_info.items():
        print(f"{k}: {v}")

    print("\n=== Browser History ===")
    if browser_history:
        for b in browser_history:
            print(f"- [{b['browser']}] {b['time']} | {b['url']}")
    else:
        print("No browser history found.")

    print("\n=== Recent Files ===")
    if recent_files:
        for f in recent_files:
            print(f"- [{f['folder']}] {f['file']} | Modified: {f['modified']}")
    else:
        print("No recent files found.")

    print("\n=== Call Logs ===")
    for c in call_logs:
        print(f"- {c['type']} | {c['number']} | {c['duration']} | {c['time']}")

    print("\n=== SMS Logs ===")
    for s in sms_logs:
        print(f"- {s['direction']} | {s['number']} | {s['time']}")

    # New sections (summaries + samples)
    print("\n=== Installed Apps (sample) ===")
    if installed_apps:
        print(f"Total apps: {len(installed_apps)}")
        for a in installed_apps[:6]:
            print(f"- {a['app_name']} ({a['package']}) | installed: {a['installed_at']}")

    print("\n=== Wi-Fi History (recent) ===")
    if wifi_history:
        for w in wifi_history[:6]:
            print(f"- {w['time']} | {w['ssid']} | IP: {w['ip']} | MAC: {w['mac']}")

    print("\n=== Location History (recent) ===")
    if location_history:
        for l in location_history[:6]:
            print(f"- {l['time']} | lat: {l['lat']}, lon: {l['lon']} | provider: {l['provider']}")

    print("\n=== Social Media Interactions (recent) ===")
    if social_logs:
        for s in social_logs[:6]:
            print(f"- {s['time']} | {s['platform']} | {s['action']} -> {s['target']}")

# ----------------- Helper: create mock test files (for recent_files testing) -----------------
def create_mock_test_files(n=4):
    d = Path.home() / "Downloads"
    d.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        p = d / f"MOCK_TEST_FILE_{i+1}.txt"
        if not p.exists():
            p.write_text(f"MOCK TEST FILE #{i+1}\nGenerated: {datetime.datetime.now().isoformat()}\n")
    print(f"Created {n} mock test files in {d}")

# ----------------- MAIN -----------------
def main():
    print("🔍 Starting Semi-Real Digital Forensics Prototype (extended)...")
    if MOCK_MODE:
        create_mock_test_files(n=4)

    metadata = get_user_input()
    device_info = get_device_info()
    browser_history = get_browser_history(limit=10)
    recent_files = get_recent_files(limit=10)
    call_logs = generate_call_logs(n=5)
    sms_logs = generate_sms_logs(n=5)

    # NEW mock artifacts
    installed_apps = generate_installed_apps(n=12)
    wifi_history = generate_wifi_history(n=8)
    location_history = generate_location_history(n=20)
    social_logs = generate_social_media_logs(n=18)

    # display (prints samples & counts)
    display_data(metadata, device_info, browser_history, recent_files, call_logs, sms_logs,
                 installed_apps=installed_apps, wifi_history=wifi_history,
                 location_history=location_history, social_logs=social_logs)

    snapshot = {
        "metadata": metadata,
        "device_info": device_info,
        "browser_history": browser_history,
        "recent_files": recent_files,
        "call_logs": call_logs,
        "sms_logs": sms_logs,
        "installed_apps": installed_apps,
        "wifi_history": wifi_history,
        "location_history": location_history,
        "social_media_logs": social_logs,
        "generated_at": datetime.datetime.now().isoformat(),
        "note": "MOCK_DATA_ALL"
    }

    snapshot_with_hash(snapshot, filename="forensics_snapshot_extended.json")

if __name__ == "__main__":
    main()
