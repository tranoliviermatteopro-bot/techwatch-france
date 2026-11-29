"""
Hermes Business Automation Engine
=================================
Runs every N hours via cron. Pipeline:
1. Research: scan trending topics (Exa + Google)
2. Content: draft articles/posts
3. Monitor: check competitor sites for changes
4. Report: send summary to Discord + generate report file
"""

import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

# Config
BASE_DIR = Path(__file__).parent
REPORTS_DIR = BASE_DIR / "reports"
CONTENT_DIR = BASE_DIR / "content"
EXA_API_KEY = os.environ.get("EXA_API_KEY", "")

# Ensure directories exist
REPORTS_DIR.mkdir(exist_ok=True)
CONTENT_DIR.mkdir(exist_ok=True)

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}")

def exa_search(query, num_results=10, category=None):
    """Search via Exa API using stdlib urllib."""
    if not EXA_API_KEY:
        log("WARNING: No EXA_API_KEY set, skipping Exa search")
        return []
    
    payload = {
        "query": query,
        "type": "auto",
        "numResults": num_results,
        "contents": {
            "highlights": True
        }
    }
    if category:
        payload["category"] = category
    
    try:
        req = urllib.request.Request(
            "https://api.exa.ai/search",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-api-key": EXA_API_KEY
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        
        results = []
        for r in data.get("results", []):
            results.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "published": r.get("publishedDate", ""),
                "highlights": r.get("highlights", [])
            })
        log(f"Exa search: {query} -> {len(results)} results")
        return results
    except Exception as e:
        log(f"Exa search failed: {e}")
        return []

def generate_content(topic, results):
    """Generate article content from research context using Exa highlights."""
    today = datetime.now().strftime("%Y-%m-%d")
    filename = CONTENT_DIR / f"{today}_{topic.replace(' ', '_').lower()[:50]}.md"
    
    # Build content from highlights
    highlights_text = ""
    sources_text = ""
    for i, r in enumerate(results[:5], 1):
        title = r.get("title", "Sans titre")
        url = r.get("url", "")
        published = r.get("published", "")
        hls = r.get("highlights", [])
        
        sources_text += f"{i}. [{title}]({url})"
        if published:
            sources_text += f" ({published})"
        sources_text += "\n"
        
        if hls:
            highlights_text += f"\n### {title}\n"
            for h in hls[:3]:
                highlights_text += f"- {h}\n"
    
    content = f"""# {topic}

_Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')} par Hermes Automation_

## Résumé
{highlights_text[:800] if highlights_text else "Pas de highlights disponibles."}

## Points clés
{highlights_text if highlights_text else "Aucun point clé extrait."}

## Sources
{sources_text if sources_text else "Aucune source."}

---
*Contenu généré automatiquement. À relire et valider avant publication.*
"""
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)
    log(f"Content saved: {filename.name}")
    return str(filename)

def create_report(research_results, generated_files):
    """Create a daily report."""
    today = datetime.now().strftime("%Y-%m-%d")
    filename = REPORTS_DIR / f"daily_report_{today}.json"
    
    report = {
        "date": today,
        "generated_at": datetime.now().isoformat(),
        "research": [
            {
                "topic": r.get("topic", ""),
                "results_found": len(r.get("results", []))
            }
            for r in research_results
        ],
        "content_generated": [
            os.path.basename(f) for f in generated_files
        ],
        "status": "completed"
    }
    
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    log(f"Report saved: {filename.name}")
    return str(filename)

def main():
    log("=== Hermes Business Engine Starting ===")
    
    # Research topics to scan
    topics = [
        "SaaS startups trends 2026",
        "AI automation business opportunities",
        "France tech news e-commerce",
    ]
    
    research_results = []
    generated_files = []
    
    for topic in topics:
        log(f"Researching: {topic}")
        results = exa_search(topic, num_results=5)
        research_results.append({
            "topic": topic,
            "results": results
        })
        
        # Generate content if we found something
        if results:
            f = generate_content(topic, results)
            generated_files.append(f)
    
    # Create report
    report = create_report(research_results, generated_files)
    log(f"=== Engine Done. Report: {report} ===")

if __name__ == "__main__":
    main()
