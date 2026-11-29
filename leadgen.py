"""
B2B Lead Generator
==================
Uses Exa to find companies that could buy AI/automation services.
Outputs enriched CSV for outreach.
"""

import json
import os
import csv
import urllib.request
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent
LEADS_DIR = BASE_DIR / "leads"
LEADS_DIR.mkdir(exist_ok=True)

EXA_API_KEY = os.environ.get("EXA_API_KEY", "")

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}")

def exa_search(query, num_results=10):
    """Search Exa for leads."""
    if not EXA_API_KEY:
        log("EXA_API_KEY not set")
        return []
    
    url = "https://api.exa.ai/search"
    payload = {
        "query": query,
        "numResults": num_results,
        "type": "neural",
        "highlights": {"numSentences": 2, "highlightsPerUrl": 1},
        "text": {"maxCharacters": 500}
    }
    
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-api-key": EXA_API_KEY,
                "User-Agent": "Mozilla/5.0 Hermes/1.0"
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp).get("results", [])
    except Exception as e:
        log(f"Exa search failed: {e}")
        return []

def extract_company_info(results):
    """Extract company leads from search results."""
    leads = []
    for r in results:
        title = r.get("title", "")
        url = r.get("url", "")
        text = r.get("text", "")
        highlights = r.get("highlights", [])
        
        # Simple heuristic: look for company indicators
        company_name = title.split("|")[0].split("-")[0].strip()
        if len(company_name) > 3 and len(company_name) < 80:
            lead = {
                "company": company_name,
                "url": url,
                "title": title,
                "snippet": text[:200] if text else "",
                "highlights": " | ".join(highlights[:2]),
                "source_query": "",
                "found_at": datetime.now().isoformat(),
                "status": "new"
            }
            leads.append(lead)
    return leads

def save_leads(leads, query_name):
    """Save leads to CSV."""
    today = datetime.now().strftime("%Y-%m-%d")
    filename = LEADS_DIR / f"leads_{today}_{query_name}.csv"
    
    fieldnames = ["company", "url", "title", "snippet", "highlights", "source_query", "found_at", "status"]
    
    file_exists = filename.exists()
    with open(filename, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        for lead in leads:
            writer.writerow(lead)
    
    log(f"Leads saved: {filename.name} ({len(leads)} leads)")
    return str(filename)

def main():
    log("=== Lead Generator Starting ===")
    
    # Search queries for B2B leads (French market focus)
    queries = {
        "saas_france_hiring": "SaaS startup France recrutement CTO directeur technique 2024",
        "ecommerce_ai": "e-commerce France intelligence artificielle automatisation directeur digital",
        "agence_web_scale": "agence web France scale-up croissance recrutement développeur",
        "fintech_automation": "fintech France automatisation processus directeur opérationnel",
        "healthtech_digital": "healthtech France transformation numérique directeur innovation"
    }
    
    all_leads = []
    
    for query_name, query in queries.items():
        log(f"Searching: {query_name}")
        results = exa_search(query, num_results=10)
        
        if results:
            leads = extract_company_info(results)
            for lead in leads:
                lead["source_query"] = query_name
            all_leads.extend(leads)
            save_leads(leads, query_name)
    
    # Deduplicate by URL
    seen = set()
    unique_leads = []
    for lead in all_leads:
        if lead["url"] not in seen:
            seen.add(lead["url"])
            unique_leads.append(lead)
    
    # Master file
    if unique_leads:
        today = datetime.now().strftime("%Y-%m-%d")
        master_file = LEADS_DIR / f"leads_master_{today}.csv"
        fieldnames = ["company", "url", "title", "snippet", "highlights", "source_query", "found_at", "status"]
        with open(master_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(unique_leads)
        log(f"Master leads: {master_file.name} ({len(unique_leads)} unique)")
    
    log("=== Lead Generator Done ===")

if __name__ == "__main__":
    main()