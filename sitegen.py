"""
Static Site Generator (SEO Content)
===================================
Generates a static HTML site from content/*.md for GitHub Pages / Netlify / Vercel.
Zero cost hosting.
"""

import os
import re
import shutil
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent
CONTENT_DIR = BASE_DIR / "content"
OUTPUT_DIR = BASE_DIR / "site"
TEMPLATES_DIR = BASE_DIR / "templates"

# Ensure dirs
OUTPUT_DIR.mkdir(exist_ok=True)
TEMPLATES_DIR.mkdir(exist_ok=True)

# Base template
BASE_TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="{{description}}">
    <title>{{title}} | TechWatch France</title>
    <link rel="stylesheet" href="/style.css">
    <link rel="canonical" href="{{canonical}}">
    <meta property="og:title" content="{{title}}">
    <meta property="og:description" content="{{description}}">
    <meta property="og:type" content="article">
    <meta property="og:url" content="{{canonical}}">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{{title}}">
    <meta name="twitter:description" content="{{description}}">
</head>
<body>
    <header class="site-header">
        <div class="container">
            <a href="/" class="logo">🇫🇷 TechWatch France</a>
            <nav>
                <a href="/">Accueil</a>
                <a href="/articles/">Articles</a>
                <a href="/a-propos/">À propos</a>
            </nav>
        </div>
    </header>
    <main class="container">
        {{content}}
    </main>
    <footer class="site-footer">
        <div class="container">
            <p>© {{year}} TechWatch France — Veille tech & business automatisée par <a href="https://github.com/hermes-ai">Hermes AI</a></p>
            <p><small>Contenu généré automatiquement via Exa Research. À vérifier avant publication.</small></p>
        </div>
    </footer>
</body>
</html>"""

ARTICLE_TEMPLATE = """<article class="article">
    <header class="article-header">
        <h1>{{title}}</h1>
        <div class="article-meta">
            <time datetime="{{date_iso}}">{{date_fr}}</time>
            <span class="source">Source: Exa Research</span>
        </div>
    </header>
    <div class="article-content">
        {{content}}
    </div>
    <footer class="article-footer">
        <h2>Sources</h2>
        {{sources}}
    </footer>
</article>"""

INDEX_TEMPLATE = """<section class="hero">
    <h1>Veille Tech & Business France</h1>
    <p>Articles quotidiens sur la tech française : SaaS, e-commerce, IA, fintech, healthtech.</p>
    <p class="hero-note">Mis à jour automatiquement toutes les 3h via Exa Research + Hermes AI</p>
</section>
<section class="articles-list">
    <h2>Derniers articles</h2>
    <div class="articles-grid">
        {{articles}}
    </div>
</section>"""

ARTICLE_CARD_TEMPLATE = """<article class="article-card">
    <h3><a href="{{url}}">{{title}}</a></h3>
    <time datetime="{{date_iso}}">{{date_fr}}</time>
    <p class="excerpt">{{excerpt}}</p>
    <a href="{{url}}" class="read-more">Lire la suite →</a>
</article>"""

STYLE_CSS = """* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #1a1a2e; background: #fafafa; }
.container { max-width: 800px; margin: 0 auto; padding: 0 20px; }
.site-header { background: #fff; border-bottom: 1px solid #eaeaea; padding: 20px 0; position: sticky; top: 0; z-index: 100; }
.site-header .container { display: flex; justify-content: space-between; align-items: center; }
.logo { font-size: 1.5rem; font-weight: 700; color: #1a1a2e; text-decoration: none; }
.site-header nav a { margin-left: 24px; color: #4a4a6a; text-decoration: none; font-weight: 500; transition: color 0.2s; }
.site-header nav a:hover { color: #2563eb; }
main { padding: 40px 0; }
.hero { text-align: center; padding: 60px 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; margin: 0 -20px 40px; border-radius: 0 0 24px 24px; }
.hero h1 { font-size: 2.5rem; margin-bottom: 16px; }
.hero p { font-size: 1.125rem; opacity: 0.9; max-width: 600px; margin: 0 auto 16px; }
.hero-note { font-size: 0.875rem !important; opacity: 0.7 !important; }
.articles-list h2 { font-size: 1.5rem; margin-bottom: 24px; color: #1a1a2e; }
.articles-grid { display: grid; gap: 24px; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); }
.article-card { background: #fff; border-radius: 12px; padding: 24px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); transition: transform 0.2s, box-shadow 0.2s; border: 1px solid #f0f0f0; }
.article-card:hover { transform: translateY(-4px); box-shadow: 0 8px 24px rgba(0,0,0,0.1); }
.article-card h3 { font-size: 1.125rem; margin-bottom: 8px; }
.article-card h3 a { color: #1a1a2e; text-decoration: none; }
.article-card h3 a:hover { color: #2563eb; }
.article-card time { font-size: 0.75rem; color: #888; display: block; margin-bottom: 12px; }
.article-card .excerpt { color: #4a4a6a; font-size: 0.9rem; margin-bottom: 16px; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.read-more { font-size: 0.875rem; font-weight: 600; color: #2563eb; text-decoration: none; }
.read-more:hover { text-decoration: underline; }
.article-header { margin-bottom: 32px; padding-bottom: 24px; border-bottom: 1px solid #f0f0f0; }
.article-header h1 { font-size: 2rem; line-height: 1.3; margin-bottom: 12px; }
.article-meta { display: flex; gap: 16px; font-size: 0.875rem; color: #888; }
.article-content { font-size: 1.0625rem; line-height: 1.75; }
.article-content h2 { font-size: 1.5rem; margin: 32px 0 16px; color: #1a1a2e; border-left: 4px solid #2563eb; padding-left: 16px; }
.article-content h3 { font-size: 1.25rem; margin: 24px 0 12px; color: #1a1a2e; }
.article-content p { margin-bottom: 16px; }
.article-content ul, .article-content ol { margin: 16px 0 16px 24px; }
.article-content li { margin-bottom: 8px; }
.article-content a { color: #2563eb; text-decoration: none; }
.article-content a:hover { text-decoration: underline; }
.article-content blockquote { border-left: 4px solid #eaeaea; padding-left: 16px; margin: 24px 0; font-style: italic; color: #666; }
.article-content code { background: #f4f4f4; padding: 2px 6px; border-radius: 4px; font-family: 'SF Mono', Monaco, monospace; font-size: 0.9em; }
.article-content pre { background: #1a1a2e; color: #eaeaea; padding: 16px; border-radius: 8px; overflow-x: auto; margin: 16px 0; }
.article-content pre code { background: none; padding: 0; color: inherit; }
.article-footer { margin-top: 48px; padding-top: 24px; border-top: 1px solid #f0f0f0; }
.article-footer h2 { font-size: 1.25rem; margin-bottom: 16px; }
.article-footer ul { list-style: none; }
.article-footer li { margin-bottom: 8px; padding-left: 16px; position: relative; }
.article-footer li::before { content: "▸"; position: absolute; left: 0; color: #2563eb; }
.site-footer { background: #1a1a2e; color: #888; padding: 40px 0; margin-top: 60px; }
.site-footer a { color: #2563eb; text-decoration: none; }
.site-footer a:hover { text-decoration: underline; }
.site-footer small { display: block; margin-top: 16px; opacity: 0.7; }
@media (max-width: 600px) {
    .hero h1 { font-size: 1.75rem; }
    .article-header h1 { font-size: 1.5rem; }
    .articles-grid { grid-template-columns: 1fr; }
}"""

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}")

def parse_markdown(filepath):
    """Parse markdown file with frontmatter."""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Extract frontmatter if present
    frontmatter = {}
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            for line in parts[1].strip().split("\n"):
                if ":" in line:
                    k, v = line.split(":", 1)
                    frontmatter[k.strip()] = v.strip()
            content = parts[2].strip()
    
    # Convert markdown to HTML (basic)
    html = content
    # Headers
    html = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
    html = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
    html = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)
    # Bold/italic
    html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
    html = re.sub(r'\*(.+?)\*', r'<em>\1</em>', html)
    # Links
    html = re.sub(r'\[(.+?)\]\((.+?)\)', r'<a href="\2">\1</a>', html)
    # Lists
    html = re.sub(r'^- (.+)$', r'<li>\1</li>', html, flags=re.MULTILINE)
    html = re.sub(r'(<li>.*</li>)', r'<ul>\1</ul>', html, flags=re.DOTALL)
    # Paragraphs
    html = re.sub(r'\n\n+', '</p><p>', html)
    html = '<p>' + html + '</p>'
    # Clean up
    html = html.replace('<p></p>', '').replace('<p><ul>', '<ul>').replace('</ul></p>', '</ul>')
    html = html.replace('<p><h2>', '<h2>').replace('</h2></p>', '</h2>')
    html = html.replace('<p><h3>', '<h3>').replace('</h3></p>', '</h3>')
    
    # Extract title from first h1 or filename
    title_match = re.search(r'<h1>(.+?)</h1>', html)
    title = title_match.group(1) if title_match else filepath.stem.replace("_", " ").title()
    if title_match:
        html = html.replace(title_match.group(0), '', 1)
    
    # Extract date from filename
    date_match = re.match(r'(\d{4}-\d{2}-\d{2})', filepath.name)
    if date_match:
        date_iso = date_match.group(1)
        date_fr = datetime.strptime(date_iso, "%Y-%m-%d").strftime("%d/%m/%Y")
    else:
        date_iso = datetime.now().strftime("%Y-%m-%d")
        date_fr = datetime.now().strftime("%d/%m/%Y")
    
    # Extract sources section
    sources = ""
    sources_match = re.search(r'## Sources\n(.+?)(?:\n##|$)', content, re.DOTALL)
    if sources_match:
        sources_text = sources_match.group(1).strip()
        # Convert to list items
        for line in sources_text.split('\n'):
            line = line.strip()
            if line and (line.startswith('-') or line.startswith('*') or re.match(r'^\d+\.', line)):
                sources += f"<li>{line.lstrip('- *0123456789. ')}</li>"
            elif line:
                sources += f"<li>{line}</li>"
    sources_html = f"<ul>{sources}</ul>" if sources else "<p>Aucune source listée.</p>"
    
    return {
        "title": title,
        "content": html,
        "sources": sources_html,
        "date_iso": date_iso,
        "date_fr": date_fr,
        "url": f"/articles/{filepath.stem}.html",
        "excerpt": re.sub(r'<[^>]+>', '', html)[:200] + "..."
    }

def render_template(template, **kwargs):
    """Simple template rendering."""
    result = template
    for key, value in kwargs.items():
        result = result.replace(f"{{{{{key}}}}}", str(value))
    return result

def main():
    log("=== Static Site Generator Starting ===")
    
    # Clean output
    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True)
    (OUTPUT_DIR / "articles").mkdir(parents=True)
    
    # Write CSS
    with open(OUTPUT_DIR / "style.css", "w", encoding="utf-8") as f:
        f.write(STYLE_CSS)
    
    # Parse all articles
    articles = []
    for md_file in sorted(CONTENT_DIR.glob("*.md"), reverse=True):
        log(f"Processing: {md_file.name}")
        article = parse_markdown(md_file)
        articles.append(article)
        
        # Render article page
        article_html = render_template(ARTICLE_TEMPLATE, **article)
        page_html = render_template(BASE_TEMPLATE,
            title=article["title"],
            description=article["excerpt"],
            canonical=f"https://techwatch.fr{article['url']}",
            content=article_html,
            year=datetime.now().year
        )
        with open(OUTPUT_DIR / "articles" / f"{md_file.stem}.html", "w", encoding="utf-8") as f:
            f.write(page_html)
    
    # Render index
    cards = ""
    for article in articles[:10]:
        cards += render_template(ARTICLE_CARD_TEMPLATE, **article)
    
    index_content = render_template(INDEX_TEMPLATE, articles=cards)
    index_html = render_template(BASE_TEMPLATE,
        title="TechWatch France — Veille Tech & Business",
        description="Articles quotidiens sur la tech française : SaaS, e-commerce, IA, fintech, healthtech. Générés automatiquement via Exa Research.",
        canonical="https://techwatch.fr/",
        content=index_content,
        year=datetime.now().year
    )
    with open(OUTPUT_DIR / "index.html", "w", encoding="utf-8") as f:
        f.write(index_html)
    
    # Render articles list page
    all_cards = ""
    for article in articles:
        all_cards += render_template(ARTICLE_CARD_TEMPLATE, **article)
    
    articles_content = render_template(INDEX_TEMPLATE.replace("Derniers articles", "Tous les articles").replace("hero", "articles-list"), articles=all_cards)
    articles_html = render_template(BASE_TEMPLATE,
        title="Tous les articles — TechWatch France",
        description="Liste complète des articles de veille tech France.",
        canonical="https://techwatch.fr/articles/",
        content=articles_content,
        year=datetime.now().year
    )
    with open(OUTPUT_DIR / "articles" / "index.html", "w", encoding="utf-8") as f:
        f.write(articles_html)
    
    # About page
    about_content = """<article class="article">
        <header class="article-header"><h1>À propos</h1></header>
        <div class="article-content">
            <h2>TechWatch France</h2>
            <p>Ce site est généré automatiquement par <strong>Hermes AI</strong>, un agent d'automatisation qui tourne 24/7 sur un PC personnel.</p>
            <h3>Comment ça marche</h3>
            <ul>
                <li><strong>Recherche :</strong> Exa AI (neural search) — 1000 req/mois gratuites</li>
                <li><strong>Génération :</strong> nemotron-3-ultra (OpenRouter free tier)</li>
                <li><strong>Publication :</strong> Site statique déployé sur GitHub Pages / Netlify / Vercel (gratuit)</li>
                <li><strong>Monitoring :</strong> Surveillance de 8 médias tech français toutes les 2h</li>
                <li><strong>Alertes :</strong> Discord webhook → notification mobile</li>
            </ul>
            <h3>Stack technique</h3>
            <ul>
                <li>Python 3.11+ (stdlib only — zero deps)</li>
                <li>Hermes Agent (orchestration)</li>
                <li>Windows Scheduled Tasks + pm2 (persistence boot)</li>
                <li>Cron jobs (Hermes built-in)</li>
            </ul>
            <h3>Disclaimer</h3>
            <p><em>Contenu généré par IA. À vérifier avant toute utilisation professionnelle. Les sources sont citées pour permettre la validation.</em></p>
        </div>
    </article>"""
    
    about_html = render_template(BASE_TEMPLATE,
        title="À propos — TechWatch France",
        description="Site de veille tech France généré automatiquement par Hermes AI.",
        canonical="https://techwatch.fr/a-propos/",
        content=about_content,
        year=datetime.now().year
    )
    (OUTPUT_DIR / "a-propos").mkdir(parents=True)
    with open(OUTPUT_DIR / "a-propos" / "index.html", "w", encoding="utf-8") as f:
        f.write(about_html)
    
    # Sitemap
    sitemap = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    <url><loc>https://techwatch.fr/</loc><changefreq>daily</changefreq><priority>1.0</priority></url>
    <url><loc>https://techwatch.fr/articles/</loc><changefreq>daily</changefreq><priority>0.8</priority></url>
    <url><loc>https://techwatch.fr/a-propos/</loc><changefreq>monthly</changefreq><priority>0.3</priority></url>
"""
    for article in articles:
        sitemap += f'    <url><loc>https://techwatch.fr{article["url"]}</loc><changefreq>weekly</changefreq><priority>0.6</priority></url>\n'
    sitemap += "</urlset>"
    with open(OUTPUT_DIR / "sitemap.xml", "w", encoding="utf-8") as f:
        f.write(sitemap)
    
    # Robots.txt
    with open(OUTPUT_DIR / "robots.txt", "w", encoding="utf-8") as f:
        f.write("User-agent: *\nAllow: /\nSitemap: https://techwatch.fr/sitemap.xml\n")
    
    log(f"Site generated: {OUTPUT_DIR} ({len(articles)} articles)")
    log("=== Site Generator Done ===")

if __name__ == "__main__":
    main()