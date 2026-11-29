"""
Auto-Deploy Pipeline
====================
After content generation: commit + push to GitHub.
If connected to Netlify/GitHub Pages, triggers auto-deploy.
"""

import subprocess
import sys
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).parent

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}")

def run(cmd, cwd=None):
    """Run shell command, return (success, output)."""
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=cwd or BASE_DIR, encoding='utf-8', errors='replace')
    stdout = result.stdout or ""
    stderr = result.stderr or ""
    return result.returncode == 0, stdout + stderr

def main():
    log("=== Auto-Deploy Starting ===")
    
    # 1. Run sitegen to build the site
    ok, out = run("python3 sitegen.py")
    if not ok:
        log(f"sitegen failed: {out}")
        sys.exit(1)
    log("Site built")
    
    # 2. Stage all changes
    ok, out = run("git add content/ site/ leads/ reports/ *.py monitoring/")
    log(f"Git add: {out.strip()[:100]}")
    
    # 3. Check if there are changes to commit
    ok, out = run("git diff --cached --quiet")
    if ok:
        log("No changes to commit — skipping")
        sys.exit(0)
    
    # 4. Commit
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    commit_msg = f"Auto-update: content + site ({timestamp})"
    ok, out = run(f'git commit -m "{commit_msg}"')
    if ok:
        log(f"Committed: {commit_msg}")
    else:
        log(f"Commit failed: {out}")
        sys.exit(1)
    
    # 5. Push
    ok, out = run("git push origin master")
    if ok:
        log("Pushed to GitHub")
    else:
        log(f"Push failed: {out[:200]}")
        sys.exit(1)
    
    log("=== Auto-Deploy Done ===")

if __name__ == "__main__":
    main()