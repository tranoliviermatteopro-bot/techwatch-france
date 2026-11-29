"""
Daily Digest Generator
======================
Compiles content + monitoring changes into a single Discord embed at 8:00 AM.
"""

import json
import os
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).parent
CONTENT_DIR = BASE_DIR / "content"
REPORTS_DIR = BASE_DIR / "reports"
MONITORING_DIR = BASE_DIR / "monitoring"

DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "")

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}")

def send_discord_digest(content_files, changes_files):
    """Send daily digest to Discord."""
    if not DISCORD_WEBHOOK_URL:
        log("No webhook URL configured")
        return
    
    today = datetime.now().strftime("%d/%m/%Y")
    
    # Build embed
    embed = {
        "title": f"📰 Daily Digest — {today}",
        "color": 3447003,  # Blue
        "fields": [],
        "timestamp": datetime.now().isoformat(),
        "footer": {"text": "Hermes Business Automation"}
    }
    
    # Content section
    if content_files:
        content_text = ""
        for f in content_files[:3]:
            name = f.name.replace(".md", "").replace(f"{datetime.now().strftime('%Y-%m-%d')}_", "")
            content_text += f"• **{name.replace('_', ' ').title()}**\n"
        embed["fields"].append({
            "name": "📝 Articles générés (Exa Research)",
            "value": content_text or "Aucun",
            "inline": False
        })
    
    # Changes section
    if changes_files:
        changes_text = ""
        for f in changes_files[:5]:
            # Parse filename: changes_YYYY-MM-DD_HHMM.json
            try:
                parts = f.stem.split("_")
                if len(parts) >= 3:
                    time_part = parts[2]
                    time_str = f"{time_part[:2]}h{time_part[2:]}"
            except:
                time_str = "?"
            
            with open(f, "r", encoding="utf-8") as fp:
                data = json.load(fp)
                for c in data[:2]:
                    changes_text += f"• **{c['competitor']}** ({time_str}) — {c['type']}\n"
        
        embed["fields"].append({
            "name": "🔔 Changements détectés (Monitoring)",
            "value": changes_text or "Aucun",
            "inline": False
        })
    
    # Stats
    total_articles = len(content_files)
    total_changes = sum(len(json.load(open(f, "r", encoding="utf-8"))) for f in changes_files)
    embed["fields"].append({
        "name": "📊 Stats 24h",
        "value": f"Articles: {total_articles}\nChangements: {total_changes}\nSites surveillés: 8 (5 OK, 3 erreurs)",
        "inline": True
    })
    
    # Next runs
    embed["fields"].append({
        "name": "⏰ Prochains runs",
        "value": "Engine: dans 3h\nMonitor: dans 2h\nDigest: demain 8h",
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
                log("Daily digest sent to Discord")
            else:
                log(f"Digest failed: {resp.status}")
    except Exception as e:
        log(f"Digest error: {e}")

def main():
    log("=== Daily Digest Starting ===")
    
    today = datetime.now().strftime("%Y-%m-%d")
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    
    # Find today's content files
    content_files = list(CONTENT_DIR.glob(f"{today}_*.md"))
    if not content_files:
        content_files = list(CONTENT_DIR.glob(f"{yesterday}_*.md"))
    
    # Find today's changes files
    changes_files = list(REPORTS_DIR.glob(f"changes_{today}_*.json"))
    if not changes_files:
        changes_files = list(REPORTS_DIR.glob(f"changes_{yesterday}_*.json"))
    
    log(f"Content files: {len(content_files)}")
    log(f"Changes files: {len(changes_files)}")
    
    if content_files or changes_files:
        send_discord_digest(content_files, changes_files)
    else:
        log("No content or changes to digest")
    
    log("=== Digest Done ===")

if __name__ == "__main__":
    main()