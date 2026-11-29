"""
Competitor Monitoring Engine
============================
Checks competitor sites for changes (prices, content, new pages).
"""

import json
import os
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path
from hashlib import md5

BASE_DIR = Path(__file__).parent
REPORTS_DIR = BASE_DIR / "reports"
MONITORING_DIR = BASE_DIR / "monitoring"

# Ensure dirs
REPORTS_DIR.mkdir(exist_ok=True)
MONITORING_DIR.mkdir(exist_ok=True)

# Discord webhook for notifications (set DISCORD_WEBHOOK_URL env var)
DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "")

# Config: sites to monitor (URL + selector for content to watch)
COMPETITORS = [
    {"name": "SaaS.fr", "url": "https://www.saas.fr", "selector": "article"},
    {"name": "Ecommerce Mag", "url": "https://www.ecommercemag.fr", "selector": "article"},
    {"name": "Journal du Net", "url": "https://www.journaldunet.com", "selector": "article"},
    {"name": "Siècle Digital", "url": "https://www.siecle.digital", "selector": "article"},
    {"name": "FrenchWeb", "url": "https://www.frenchweb.fr", "selector": "article"},
    {"name": "Maddyness", "url": "https://www.maddyness.com", "selector": "article"},
    {"name": "L'Usine Digitale", "url": "https://www.usine-digitale.fr", "selector": "article"},
    {"name": "IT Social", "url": "https://www.itsocial.fr", "selector": "article"},
]

# State file
STATE_FILE = MONITORING_DIR / "state.json"

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}")

def send_discord_alert(changes):
    """Send changes alert to Discord via webhook."""
    if not DISCORD_WEBHOOK_URL or not changes:
        return
    
    embed = {
        "title": "🔔 Changements détectés (Monitoring)",
        "color": 15158332,  # Red
        "fields": [],
        "timestamp": datetime.now().isoformat(),
        "footer": {"text": "Hermes Business Monitor"}
    }
    
    for c in changes[:10]:  # Max 10 fields
        embed["fields"].append({
            "name": f"{c['competitor']}",
            "value": f"[{c['url']}]({c['url']})\nType: {c['type']}",
            "inline": True
        })
    
    payload = {"embeds": [embed]}
    
    try:
        req = urllib.request.Request(
            DISCORD_WEBHOOK_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0 Hermes/1.0"
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            if resp.status == 204:
                log("Discord alert sent")
            else:
                log(f"Discord alert failed: {resp.status}")
    except Exception as e:
        log(f"Discord alert error: {e}")

def load_state():
    if STATE_FILE.exists():
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

def fetch_page(url):
    """Fetch page content."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 Hermes/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        log(f"Fetch failed for {url}: {e}")
        return None

def compute_hash(content):
    return md5(content.encode("utf-8")).hexdigest()

def main():
    log("=== Competitor Monitor Starting ===")
    
    state = load_state()
    changes = []
    
    for comp in COMPETITORS:
        name = comp["name"]
        url = comp["url"]
        log(f"Checking {name} ({url})...")
        
        content = fetch_page(url)
        if not content:
            continue
        
        page_hash = compute_hash(content)
        old_hash = state.get(name, {}).get("hash")
        
        if old_hash and old_hash != page_hash:
            log(f"  >>> CHANGE DETECTED on {name}!")
            changes.append({
                "competitor": name,
                "url": url,
                "detected_at": datetime.now().isoformat(),
                "type": "content_change"
            })
        elif not old_hash:
            log(f"  First check for {name}")
        
        state[name] = {
            "url": url,
            "hash": page_hash,
            "last_checked": datetime.now().isoformat()
        }
    
    save_state(state)
    
    # Save changes report
    if changes:
        today = datetime.now().strftime("%Y-%m-%d")
        filename = REPORTS_DIR / f"changes_{today}_{datetime.now().strftime('%H%M')}.json"
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(changes, f, indent=2, ensure_ascii=False)
        log(f"Changes report: {filename.name}")
        
        # Send Discord alert
        send_discord_alert(changes)
    else:
        log("No changes detected")
    
    log("=== Monitor Done ===")

if __name__ == "__main__":
    main()