#!/usr/bin/env python3
"""
MiGynae Blog Static Build Pipeline
=================================
Generates static, SEO-optimized, accessible HTML for the category-based MiGynae blog.
Ensures zero client-side "Loading articles..." delays, strict slug collision protection,
valid JSON-LD schemas, breadcrumbs, clean URLs (no /category/), and sitemap synchronization.

v2: Adds guide page rendering (migrated top-level articles), auto-discovering
    sitemap index (sitemap.xml -> sitemaps/pages-1.xml, sitemaps/guides-1.xml,
    sitemaps/articles-1.xml), and redirect stubs.
"""

import os
import sys
import json
import re
import math
import subprocess
from datetime import datetime

WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
SITE_URL = "https://migynaeapp.com"
RESERVED_ROUTES = {"page", "search", "tag", "feed", "rss", "sitemap", "index", "category", "admin", "api"}
POSTS_PER_PAGE = 12

# Guide slugs that use the full custom-HTML rendering path
GUIDE_SLUGS = {
    "irregular-periods-pcos-india", "free-period-tracker", "safe-period-method-pregnancy",
    "free-kick-tracker", "reduced-fetal-movement-when-to-worry",
    "labour-prep-guide", "pre-labour-prep-guide", "during-labour-guide",
    "epidural-guide", "caesarean-guide",
    "postpartum-recovery-guide", "post-delivery-guide",
    "partner-support-guide", "family-support-guide", "pregnancy-beauty-salon-guide"
}

def load_json(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)

def escape_html(text):
    if not text:
        return ""
    return (text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;")
                .replace("'", "&#39;"))

def format_date(iso_date):
    try:
        dt = datetime.strptime(iso_date, "%Y-%m-%d")
        return dt.strftime("%B %d, %Y")
    except Exception:
        return iso_date

def validate_and_check_collisions(taxonomy, posts):
    """
    Collision Protection:
    FAIL if any category slug equals any post slug or a reserved route.
    Print a clear error naming the conflict.
    Validate that every post has an existing category in taxonomy.
    """
    category_slugs = set()
    subcategory_slugs = {}
    categories_by_slug = {}

    for cat in taxonomy["categories"]:
        c_slug = cat["slug"]
        if c_slug in RESERVED_ROUTES:
            raise RuntimeError(f"BUILD ERROR: Collision detected! Category slug '{c_slug}' is a reserved route.")
        if c_slug in category_slugs:
            raise RuntimeError(f"BUILD ERROR: Duplicate category slug detected: '{c_slug}'.")
        category_slugs.add(c_slug)
        categories_by_slug[c_slug] = cat

        sub_slugs = set()
        for sub in cat.get("subcategories", []):
            s_slug = sub["slug"]
            if s_slug in RESERVED_ROUTES:
                raise RuntimeError(f"BUILD ERROR: Collision detected! Sub-category slug '{s_slug}' is a reserved route.")
            if s_slug in sub_slugs:
                raise RuntimeError(f"BUILD ERROR: Duplicate sub-category slug '{s_slug}' in category '{c_slug}'.")
            sub_slugs.add(s_slug)
        subcategory_slugs[c_slug] = sub_slugs

    category_paths = {f"/blog/{c_slug}" for c_slug in category_slugs}
    subcategory_paths = {
        f"/blog/{c_slug}/{s_slug}"
        for c_slug, subs in subcategory_slugs.items()
        for s_slug in subs
    }

    post_slugs = set()
    post_urls = set()
    for post in posts:
        p_id = post.get("id")
        if not p_id:
            raise ValueError("BUILD ERROR: Post missing 'id' (slug).")
        if p_id in RESERVED_ROUTES:
            raise RuntimeError(f"BUILD ERROR: Collision detected! Post slug '{p_id}' is a reserved route.")
        if p_id in post_slugs:
            raise RuntimeError(f"BUILD ERROR: Duplicate post slug detected: '{p_id}'.")
        if p_id in category_slugs:
            raise RuntimeError(f"BUILD ERROR: Collision detected! Post slug '{p_id}' conflicts with category slug '{p_id}'.")

        post_url = get_post_url(post).rstrip("/")
        if post_url in category_paths:
            raise RuntimeError(f"BUILD ERROR: Collision detected! Post '{p_id}' URL '{post_url}' conflicts with category URL '{post_url}'.")
        if post_url in subcategory_paths:
            raise RuntimeError(f"BUILD ERROR: Collision detected! Post '{p_id}' URL '{post_url}' conflicts with subcategory URL '{post_url}'.")
        if post_url in post_urls:
            raise RuntimeError(f"BUILD ERROR: Duplicate post URL detected: '{post_url}'.")

        post_slugs.add(p_id)
        post_urls.add(post_url)

        # Validate category
        cat_slug = post.get("category")
        if not cat_slug or cat_slug not in category_slugs:
            raise ValueError(f"BUILD ERROR: Post '{p_id}' has missing or unknown category '{cat_slug}'.")

        # Validate subcategory if present
        sub_slug = post.get("subcategory")
        if sub_slug and sub_slug not in subcategory_slugs[cat_slug]:
            raise ValueError(f"BUILD ERROR: Post '{p_id}' has unknown subcategory '{sub_slug}' under category '{cat_slug}'.")

    print(f"Validation successful: {len(category_slugs)} categories, {len(post_slugs)} posts. No collisions.")
    return categories_by_slug, subcategory_slugs

def build_mega_menu_html(taxonomy, visible_categories):
    """
    Renders accessible desktop mega-menu & mobile accordion HTML grouped by nav groups.
    Only shows visible categories.
    """
    visible_cat_map = {c["slug"]: c for c in visible_categories}
    groups = taxonomy["navGroups"]

    html = ['<div class="mega-menu" id="blogMegaMenu" role="menu" aria-label="Blog Topics">']
    html.append('  <div class="mega-menu-grid">')

    for grp in groups:
        # Collect visible categories for this group
        cats_in_grp = [
            c for c in taxonomy["categories"]
            if c["navGroup"] == grp["id"] and c["slug"] in visible_cat_map
        ]
        if not cats_in_grp:
            continue

        html.append('    <div class="mega-menu-col">')
        html.append(f'      <div class="mega-menu-col-title">{escape_html(grp["name"])}</div>')
        html.append('      <ul class="mega-menu-list">')
        for c in cats_in_grp:
            html.append(f'        <li><a href="/blog/{c["slug"]}">{escape_html(c["name"])}</a></li>')
        html.append('      </ul>')
        html.append('    </div>')

    html.append('  </div>')
    html.append('  <div class="mega-menu-footer">')
    html.append('    <span>Explore clinical guides, symptom relief &amp; trimester care</span>')
    html.append('    <a href="/blog">View All Blog Articles &rarr;</a>')
    html.append('  </div>')
    html.append('</div>')

    return "\n".join(html)

def build_footer_topics_html(visible_categories):
    html = ['<div class="footer-section">', '  <h4>Blog Topics</h4>']
    for c in visible_categories:
        html.append(f'  <a href="/blog/{c["slug"]}">{escape_html(c["name"])}</a>')
    html.append('</div>')
    return "\n".join(html)

def build_header_html(active_link, taxonomy, visible_categories, base_href="/"):
    mega_menu_html = build_mega_menu_html(taxonomy, visible_categories)
    blog_active = ' active' if active_link == 'blog' else ''
    home_active = ' class="active"' if active_link == 'home' else ''
    features_active = ' class="active"' if active_link == 'features' else ''
    hiw_active = ' class="active"' if active_link == 'how-it-works' else ''
    resources_active = ' class="active"' if active_link == 'resources' else ''
    guides_active = ' class="active"' if active_link == 'guides' else ''
    tools_active = ' active' if active_link == 'tools' else ''

    return f"""    <header>
        <nav class="container">
            <a href="/" class="logo" style="text-decoration:none;">
                <div class="logo-mark">M</div>
                <p class="logo-title" aria-label="MiGynae">MiGynae</p>
            </a>
            <ul class="nav-links">
                <li><a href="/"{home_active}>Home</a></li>
                <li><a href="/features"{features_active}>Features</a></li>
                <li><a href="/how-it-works"{hiw_active}>How It Works</a></li>
                <li><a href="/resources"{resources_active}>Resources</a></li>
                <li class="nav-item-has-menu">
                    <a href="/blog" class="mega-menu-trigger{blog_active}" aria-haspopup="true" aria-expanded="false">
                        Blog <i class="fas fa-chevron-down chevron-icon"></i>
                    </a>
                    {mega_menu_html}
                </li>
                <li><a href="/guides"{guides_active}>Guides</a></li>
                <li class="nav-tools">
                    <button type="button" class="nav-tools-trigger{tools_active}" aria-haspopup="true">Tools</button>
                    <ul class="nav-tools-menu">
                        <li><a href="/tools">All Free Tools</a></li>
                        <li><a href="/tools/period-calculator">Period Calculator</a></li>
                        <li><a href="/tools/ovulation-calculator">Ovulation Calculator</a></li>
                        <li><a href="/tools/safe-period-calculator">Safe Period Calculator</a></li>
                        <li><a href="/tools/implantation-calculator">Implantation Calculator</a></li>
                        <li><a href="/tools/pregnancy-due-date-calculator">Due Date Calculator</a></li>
                        <li><a href="/tools/ivf-due-date-calculator">IVF Due Date Calculator</a></li>
                        <li><a href="/tools/pregnancy-weeks-to-months-calculator">Weeks to Months</a></li>
                        <li><a href="/tools/kick-tracker">Kick Tracker</a></li>
                        <li><a href="/tools/contraction-timer">Contraction Timer</a></li>
                        <li><a href="/tools/pcos-quiz">PCOS Quiz</a></li>
                    </ul>
                </li>
            </ul>
            <div class="mobile-menu" aria-label="Toggle menu" aria-expanded="false" role="button" tabindex="0">
                <span></span>
                <span></span>
                <span></span>
            </div>
        </nav>
    </header>"""

def build_footer_html(visible_categories):
    topics_html = build_footer_topics_html(visible_categories)
    return f"""    <footer>
        <div class="container">
            <div class="footer-content">
                <div class="footer-brand">
                    <h3>MiGynae</h3>
                    <p>Professional pregnancy care platform trusted by healthcare professionals and expecting mothers worldwide.</p>
                </div>
                <div class="footer-section">
                    <h4>Quick Links</h4>
                    <a href="/">Home</a>
                    <a href="/features">Features</a>
                    <a href="/how-it-works">How It Works</a>
                    <a href="/resources">Resources</a>
                    <a href="/guides">Guides</a>
                    <a href="/blog">Blog Index</a>
                </div>
                {topics_html}
                <div class="footer-section">
                    <h4>Free Tools</h4>
                    <a href="/tools">All Free Tools</a>
                    <a href="/tools/period-calculator">Period Calculator</a>
                    <a href="/tools/ovulation-calculator">Ovulation Calculator</a>
                    <a href="/tools/safe-period-calculator">Safe Period Calculator</a>
                    <a href="/tools/implantation-calculator">Implantation Calculator</a>
                    <a href="/tools/pregnancy-due-date-calculator">Due Date Calculator</a>
                    <a href="/tools/ivf-due-date-calculator">IVF Due Date Calculator</a>
                    <a href="/tools/pregnancy-weeks-to-months-calculator">Weeks to Months</a>
                    <a href="/tools/kick-tracker">Kick Tracker</a>
                    <a href="/tools/contraction-timer">Contraction Timer</a>
                    <a href="/tools/pcos-quiz">PCOS Quiz</a>
                </div>
                <div class="footer-section">
                    <h4>Download</h4>
                    <a href="https://play.google.com/store/apps/details?id=com.mimedic.migynae" target="_blank" rel="noopener">Android App</a>
                    <a href="https://apps.apple.com/in/app/migynae/id6748379521" target="_blank" rel="noopener">iOS App</a>
                </div>
                <div class="footer-section">
                    <h4>Legal</h4>
                    <a href="/privacy-policy">Privacy Policy</a>
                    <a href="/terms-of-service">Terms of Service</a>
                </div>
            </div>
            <div class="footer-bottom">
                <p>&copy; 2026 MiGynae. All rights reserved.</p>
            </div>
        </div>
    </footer>"""

def build_app_cta_html():
    return """        <div class="app-cta-banner">
            <h2>Download MiGynae – Your Pregnancy Care Companion</h2>
            <p>Track baby kicks, time contractions, access personalized Indian nutrition charts, and get OBGYN-backed answers every day.</p>
            <div class="app-cta-buttons">
                <a href="https://play.google.com/store/apps/details?id=com.mimedic.migynae" class="app-cta-btn" target="_blank" rel="noopener">
                    <img src="/images/Playstore_button.png" alt="Get it on Google Play" height="52" width="175" loading="lazy">
                </a>
                <a href="https://apps.apple.com/in/app/migynae/id6748379521" class="app-cta-btn" target="_blank" rel="noopener">
                    <img src="/images/apple_logo_button_white.svg" alt="Download on the App Store" height="52" width="156" loading="lazy">
                </a>
            </div>
        </div>"""

def build_breadcrumbs_html(crumbs):
    """
    crumbs: list of (label, url) tuples. The last tuple is the current active page (url can be None).
    """
    items = []
    schema_items = []

    for idx, (label, url) in enumerate(crumbs):
        pos = idx + 1
        if url and idx < len(crumbs) - 1:
            items.append(f'<li><a href="{url}">{escape_html(label)}</a></li>')
            schema_items.append({
                "@type": "ListItem",
                "position": pos,
                "name": label,
                "item": f"{SITE_URL}{url}" if url.startswith("/") else url
            })
        else:
            items.append(f'<li aria-current="page">{escape_html(label)}</li>')
            schema_items.append({
                "@type": "ListItem",
                "position": pos,
                "name": label
            })

    list_html = "\n        ".join(items)
    json_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": schema_items
    }

    html = f"""    <nav class="blog-breadcrumbs" aria-label="Breadcrumb">
        <div class="container">
            <ol>
                {list_html}
            </ol>
        </div>
    </nav>"""
    return html, json.dumps(json_ld, indent=2)

def get_post_url(post):
    return post.get("urlPath", f"/blog/{post['id']}")

def build_article_card_html(post, category_name):
    img_url = "/" + post["image"] if not post["image"].startswith("/") else post["image"]
    post_url = get_post_url(post)
    return f"""                <article class="article-card">
                    <a href="{post_url}" class="article-card-thumb-wrap" aria-label="{escape_html(post['title'])}">
                        <img src="{img_url}" alt="{escape_html(post.get('imageAlt', post['title']))}" class="article-card-thumb" loading="lazy" width="400" height="225">
                    </a>
                    <div class="article-card-body">
                        <div class="article-card-meta">
                            <a href="/blog/{post['category']}" class="category-badge">{escape_html(category_name)}</a>
                            <span class="article-meta-date"><i class="far fa-calendar-alt"></i> {format_date(post['date'])}</span>
                        </div>
                        <h2 class="article-card-title">
                            <a href="{post_url}">{escape_html(post['title'])}</a>
                        </h2>
                        <p class="article-card-excerpt">{escape_html(post['excerpt'])}</p>
                        <div class="article-card-footer">
                            <span><i class="far fa-clock"></i> {escape_html(post.get('readTime', '8 min read'))}</span>
                            <a href="{post_url}" class="read-more-link">Read Article &rarr;</a>
                        </div>
                    </div>
                </article>"""

def build_pagination_html(base_url, current_page, total_pages):
    if total_pages <= 1:
        return ""

    links = []
    for p in range(1, total_pages + 1):
        url = base_url if p == 1 else f"{base_url}?page={p}"
        active = ' class="page-link active"' if p == current_page else ' class="page-link"'
        links.append(f'<a href="{url}"{active} aria-label="Page {p}">{p}</a>')

    return f"""        <nav class="pagination-nav" aria-label="Article pagination">
            {"".join(links)}
        </nav>"""

def render_blog_index(taxonomy, visible_categories, posts, current_page=1):
    total_posts = len(posts)
    total_pages = math.ceil(total_posts / POSTS_PER_PAGE) if total_posts > 0 else 1
    start_idx = (current_page - 1) * POSTS_PER_PAGE
    page_posts = posts[start_idx:start_idx + POSTS_PER_PAGE]

    cat_map = {c["slug"]: c for c in taxonomy["categories"]}

    # Category Chips
    chips_html = ['<div class="category-chips-nav" aria-label="Filter articles by category">']
    chips_html.append('  <a href="/blog" class="category-chip active">All Topics</a>')
    for c in visible_categories:
        chips_html.append(f'  <a href="/blog/{c["slug"]}" class="category-chip">{escape_html(c["name"])}</a>')
    chips_html.append('</div>')

    # BabyCenter Category Cards Grid
    cat_cards_html = []
    for c in visible_categories:
        c_posts = [p for p in posts if p["category"] == c["slug"]]
        links_html = []
        for p in c_posts[:4]:
            links_html.append(f'<li><a href="{get_post_url(p)}">{escape_html(p["title"])}</a></li>')
        # Also add a subcategory link if any
        if c.get("subcategories"):
            sub = c["subcategories"][0]
            links_html.append(f'<li><a href="/blog/{c["slug"]}/{sub["slug"]}">{escape_html(sub["name"])} &rarr;</a></li>')

        cat_cards_html.append(f"""            <div class="category-card">
                <div class="category-card-header">
                    <div class="category-card-icon"><i class="{c.get('icon', 'fas fa-heart')}"></i></div>
                    <h2 class="category-card-title"><a href="/blog/{c['slug']}">{escape_html(c['name'])}</a></h2>
                </div>
                <p class="category-card-desc">{escape_html(c['description'])}</p>
                <ul class="category-card-links">
                    {"".join(links_html)}
                </ul>
                <div class="category-card-action">
                    <a href="/blog/{c['slug']}" class="btn-see-all">See all {len(c_posts)} articles &rarr;</a>
                </div>
            </div>""")

    # Latest Articles Grid
    articles_html = []
    for p in page_posts:
        cat_name = cat_map.get(p["category"], {}).get("name", "Pregnancy")
        articles_html.append(build_article_card_html(p, cat_name))

    pagination_html = build_pagination_html("/blog", current_page, total_pages)
    header_html = build_header_html("blog", taxonomy, visible_categories)
    footer_html = build_footer_html(visible_categories)
    app_cta_html = build_app_cta_html()

    canonical_url = f"{SITE_URL}/blog" if current_page == 1 else f"{SITE_URL}/blog?page={current_page}"

    json_ld = {
        "@context": "https://schema.org",
        "@type": "Blog",
        "name": "MiGynae Pregnancy & Women's Health Blog",
        "url": canonical_url,
        "description": "Doctor-reviewed pregnancy insights, period health, fetal development guides, and prenatal nutrition for Indian mothers.",
        "publisher": {
            "@type": "Organization",
            "name": "MiGynae",
            "url": SITE_URL,
            "logo": {
                "@type": "ImageObject",
                "url": f"{SITE_URL}/favicon-180.png"
            }
        }
    }

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <!-- Microsoft Clarity -->
    <script type="text/javascript">
        (function(c,l,a,r,i,t,y){{
            c[a]=c[a]||function(){{(c[a].q=c[a].q||[]).push(arguments)}};
            t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;
            y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);
        }})(window, document, "clarity", "script", "zqjxe5hnwn");
    </script>
    <base href="/">
    <meta charset="UTF-8">
    <script>
      (function () {{
        var p = window.location.pathname;
        if (p.endsWith('.html')) {{
          var c = p.replace(/\\.html$/, '');
          if (c === '/index' || c.endsWith('/index')) c = c.slice(0, -5) || '/';
          window.location.replace(c + window.location.search + window.location.hash);
        }}
      }})();
    </script>

    <!-- Google tag (gtag.js) -->
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-YRTYHVLS8B"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){{dataLayer.push(arguments);}}
      gtag('js', new Date());
      gtag('config', 'G-YRTYHVLS8B');
    </script>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="icon" href="/favicon.ico" sizes="any">
    <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
    <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16.png">
    <link rel="apple-touch-icon" sizes="180x180" href="/favicon-180.png">
    <title>MiGynae Pregnancy Blog — Expert Tips for Every Trimester</title>
    <meta name="description" content="Expert pregnancy tips, OBGYN-backed advice, nutrition guides, and trimester-by-trimester support from the MiGynae medical team. Free to read.">
    <link rel="canonical" href="{canonical_url}">
    <meta property="og:type" content="website">
    <meta property="og:url" content="{canonical_url}">
    <meta property="og:title" content="MiGynae Pregnancy Blog — Expert Tips for Every Trimester">
    <meta property="og:description" content="Expert pregnancy tips, OBGYN-backed advice, nutrition guides, and trimester-by-trimester support from the MiGynae team. Free to read.">
    <meta property="og:image" content="{SITE_URL}/images/weekly_updates_screen.webp">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="MiGynae Pregnancy Blog — Expert Tips for Every Trimester">
    <meta name="twitter:description" content="Expert pregnancy tips, OBGYN-backed advice, nutrition guides, and trimester-by-trimester support from the MiGynae team. Free to read.">
    <script type="application/ld+json">
{json.dumps(json_ld, indent=4)}
    </script>
    <link rel="stylesheet" href="css/index.min.css">
    <link rel="stylesheet" href="css/landing.min.css">
    <link rel="stylesheet" href="css/blog-redesign.css">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body class="blog-page">
{header_html}

    <main>
        <section class="hub-header">
            <div class="container">
                <div class="hub-header-inner">
                    <span class="hub-eyebrow">Evidence-Based Pregnancy &amp; Health</span>
                    <h1 class="hub-title">Pregnancy Insights &amp; Expert Advice</h1>
                    <p class="hub-intro">Medically reviewed articles, symptom guides, and nutrition advice to support your conception, pregnancy, and postpartum journey in India.</p>
                    {"".join(chips_html)}
                </div>
            </div>
        </section>

        <section class="category-showcase-section">
            <div class="container">
                <div class="section-header">
                    <h2>Explore by Health Category</h2>
                    <p>Select a category below to explore focused topics, doctor checklists, and symptom relief guides.</p>
                </div>
                <div class="category-showcase-grid">
{"".join(cat_cards_html)}
                </div>
            </div>
        </section>

        <section class="articles-section">
            <div class="container">
                <div class="section-header">
                    <h2>Latest Medical Articles</h2>
                    <p>Reliable healthcare guidance written and reviewed by certified gynecologists.</p>
                </div>
                <div class="articles-grid">
{"".join(articles_html)}
                </div>
{pagination_html}
{app_cta_html}
            </div>
        </section>
    </main>

{footer_html}

    <script>
        (function () {{
            var toggle = document.querySelector('.mobile-menu');
            var nav = document.querySelector('.nav-links');
            var megaTrigger = document.querySelector('.mega-menu-trigger');
            var navMenuHasSub = document.querySelector('.nav-item-has-menu');

            if (toggle && nav) {{
                function setOpen(open) {{
                    nav.classList.toggle('open', open);
                    toggle.classList.toggle('open', open);
                    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
                }}

                toggle.addEventListener('click', function () {{
                    setOpen(!nav.classList.contains('open'));
                }});

                toggle.addEventListener('keydown', function (e) {{
                    if (e.key === 'Enter' || e.key === ' ') {{
                        e.preventDefault();
                        setOpen(!nav.classList.contains('open'));
                    }}
                }});
            }}

            if (megaTrigger && navMenuHasSub) {{
                // Accessibility keyboard support
                megaTrigger.addEventListener('click', function (e) {{
                    if (window.innerWidth <= 900) {{
                        e.preventDefault();
                        navMenuHasSub.classList.toggle('mobile-open');
                        var expanded = navMenuHasSub.classList.contains('mobile-open');
                        megaTrigger.setAttribute('aria-expanded', expanded ? 'true' : 'false');
                    }}
                }});

                document.addEventListener('keydown', function (e) {{
                    if (e.key === 'Escape') {{
                        navMenuHasSub.classList.remove('mobile-open');
                        var mm = document.getElementById('blogMegaMenu');
                        if (mm) mm.classList.remove('is-open');
                        megaTrigger.setAttribute('aria-expanded', 'false');
                    }}
                }});
            }}
        }})();
    </script>
</body>
</html>"""

def render_category_page(category, taxonomy, visible_categories, posts, subcategory_filter=None):
    cat_slug = category["slug"]
    sub_slug = subcategory_filter["slug"] if subcategory_filter else None

    if sub_slug:
        cat_posts = [p for p in posts if p["category"] == cat_slug and p.get("subcategory") == sub_slug]
        page_title = f"{subcategory_filter['name']} — {category['name']} | MiGynae"
        page_h1 = subcategory_filter["name"]
        intro_copy = subcategory_filter["intro"]
        meta_desc = subcategory_filter["description"]
        canonical_path = f"/blog/{cat_slug}/{sub_slug}"
        crumbs = [
            ("Home", "/"),
            ("Blog", "/blog"),
            (category["name"], f"/blog/{cat_slug}"),
            (subcategory_filter["name"], None)
        ]
    else:
        cat_posts = [p for p in posts if p["category"] == cat_slug]
        page_title = f"{category['name']} Guide — Symptoms, Care & Health | MiGynae"
        page_h1 = category["name"]
        intro_copy = category["intro"]
        meta_desc = category["description"]
        canonical_path = f"/blog/{cat_slug}"
        crumbs = [
            ("Home", "/"),
            ("Blog", "/blog"),
            (category["name"], None)
        ]

    if len(meta_desc) > 155:
        meta_desc = meta_desc[:152] + "..."

    breadcrumbs_html, breadcrumbs_json_ld = build_breadcrumbs_html(crumbs)

    # Sub-category filter chips
    subchips_html = []
    if category.get("subcategories"):
        all_active = ' active' if not sub_slug else ''
        subchips_html.append(f'<a href="/blog/{cat_slug}" class="category-chip{all_active}">All {escape_html(category["name"])}</a>')
        for s in category["subcategories"]:
            active = ' active' if sub_slug == s["slug"] else ''
            subchips_html.append(f'<a href="/blog/{cat_slug}/{s["slug"]}" class="category-chip{active}">{escape_html(s["name"])}</a>')

    # Articles
    articles_html = []
    for p in cat_posts:
        articles_html.append(build_article_card_html(p, category["name"]))

    if not articles_html:
        articles_content = f"""                <div class="no-results" style="grid-column: 1/-1; text-align: center; padding: 60px 20px;">
                    <h3>Articles Coming Soon</h3>
                    <p>Our medical team is currently reviewing new guides for this section. Check back shortly!</p>
                    {f'<p style="margin-top: 16px;"><a href="{category.get("hubLink")}" class="btn-primary" style="display:inline-block; max-width:280px; margin:0 auto;">{category.get("hubLinkLabel", "View Guide")}</a></p>' if category.get("hubLink") else ''}
                </div>"""
    else:
        articles_content = "\n".join(articles_html)

    header_html = build_header_html("blog", taxonomy, visible_categories)
    footer_html = build_footer_html(visible_categories)
    app_cta_html = build_app_cta_html()

    canonical_url = f"{SITE_URL}{canonical_path}"

    # Schema CollectionPage + ItemList
    item_list_elements = []
    for idx, p in enumerate(cat_posts):
        item_list_elements.append({
            "@type": "ListItem",
            "position": idx + 1,
            "url": f"{SITE_URL}{get_post_url(p)}",
            "name": p["title"]
        })

    collection_schema = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": page_h1,
        "url": canonical_url,
        "description": meta_desc,
        "publisher": {
            "@type": "Organization",
            "name": "MiGynae",
            "url": SITE_URL
        },
        "mainEntity": {
            "@type": "ItemList",
            "itemListElement": item_list_elements
        }
    }

    # Meta robots: if empty, noindex
    robots_meta = '<meta name="robots" content="noindex, follow">' if len(cat_posts) == 0 else '<meta name="robots" content="index, follow">'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <!-- Microsoft Clarity -->
    <script type="text/javascript">
        (function(c,l,a,r,i,t,y){{
            c[a]=c[a]||function(){{(c[a].q=c[a].q||[]).push(arguments)}};
            t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;
            y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);
        }})(window, document, "clarity", "script", "zqjxe5hnwn");
    </script>
    <base href="/">
    <meta charset="UTF-8">
    <script>
      (function () {{
        var p = window.location.pathname;
        if (p.endsWith('.html')) {{
          var c = p.replace(/\\.html$/, '');
          if (c === '/index' || c.endsWith('/index')) c = c.slice(0, -5) || '/';
          window.location.replace(c + window.location.search + window.location.hash);
        }}
      }})();
    </script>

    <!-- Google tag (gtag.js) -->
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-YRTYHVLS8B"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){{dataLayer.push(arguments);}}
      gtag('js', new Date());
      gtag('config', 'G-YRTYHVLS8B');
    </script>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="icon" href="/favicon.ico" sizes="any">
    <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
    <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16.png">
    <link rel="apple-touch-icon" sizes="180x180" href="/favicon-180.png">
    <title>{escape_html(page_title)}</title>
    <meta name="description" content="{escape_html(meta_desc)}">
    {robots_meta}
    <link rel="canonical" href="{canonical_url}">
    <meta property="og:type" content="website">
    <meta property="og:url" content="{canonical_url}">
    <meta property="og:title" content="{escape_html(page_title)}">
    <meta property="og:description" content="{escape_html(meta_desc)}">
    <meta property="og:image" content="{SITE_URL}/images/weekly_updates_screen.webp">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{escape_html(page_title)}">
    <meta name="twitter:description" content="{escape_html(meta_desc)}">
    <script type="application/ld+json">
{breadcrumbs_json_ld}
    </script>
    <script type="application/ld+json">
{json.dumps(collection_schema, indent=4)}
    </script>
    <link rel="stylesheet" href="css/index.min.css">
    <link rel="stylesheet" href="css/landing.min.css">
    <link rel="stylesheet" href="css/blog-redesign.css">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body class="blog-page">
{header_html}

    <main style="padding-top: 90px;">
        {breadcrumbs_html}

        <section class="hub-header" style="padding-top: 20px;">
            <div class="container">
                <div class="hub-header-inner">
                    <span class="hub-eyebrow">Health Category</span>
                    <h1 class="hub-title">{escape_html(page_h1)}</h1>
                    <p class="hub-intro">{escape_html(intro_copy)}</p>
                    {f'<div class="category-chips-nav">{"".join(subchips_html)}</div>' if subchips_html else ''}
                </div>
            </div>
        </section>

        <section class="articles-section">
            <div class="container">
                <div class="section-header">
                    <h2>Articles in {escape_html(page_h1)}</h2>
                    <p>Evidence-based guides, symptoms checklists, and clinical advice.</p>
                </div>
                <div class="articles-grid">
{articles_content}
                </div>
{app_cta_html}
            </div>
        </section>
    </main>

{footer_html}

    <script>
        (function () {{
            var toggle = document.querySelector('.mobile-menu');
            var nav = document.querySelector('.nav-links');
            var megaTrigger = document.querySelector('.mega-menu-trigger');
            var navMenuHasSub = document.querySelector('.nav-item-has-menu');

            if (toggle && nav) {{
                function setOpen(open) {{
                    nav.classList.toggle('open', open);
                    toggle.classList.toggle('open', open);
                    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
                }}

                toggle.addEventListener('click', function () {{
                    setOpen(!nav.classList.contains('open'));
                }});

                toggle.addEventListener('keydown', function (e) {{
                    if (e.key === 'Enter' || e.key === ' ') {{
                        e.preventDefault();
                        setOpen(!nav.classList.contains('open'));
                    }}
                }});
            }}

            if (megaTrigger && navMenuHasSub) {{
                megaTrigger.addEventListener('click', function (e) {{
                    if (window.innerWidth <= 900) {{
                        e.preventDefault();
                        navMenuHasSub.classList.toggle('mobile-open');
                        var expanded = navMenuHasSub.classList.contains('mobile-open');
                        megaTrigger.setAttribute('aria-expanded', expanded ? 'true' : 'false');
                    }}
                }});

                document.addEventListener('keydown', function (e) {{
                    if (e.key === 'Escape') {{
                        navMenuHasSub.classList.remove('mobile-open');
                        var mm = document.getElementById('blogMegaMenu');
                        if (mm) mm.classList.remove('is-open');
                        megaTrigger.setAttribute('aria-expanded', 'false');
                    }}
                }});
            }}
        }})();
    </script>
</body>
</html>"""

def render_post_page(post, category, subcategory, taxonomy, visible_categories, all_posts):
    post_id = post["id"]
    cat_slug = category["slug"]
    sub_slug = subcategory["slug"] if subcategory else None

    crumbs = [
        ("Home", "/"),
        ("Blog", "/blog"),
        (category["name"], f"/blog/{cat_slug}")
    ]
    if subcategory:
        crumbs.append((subcategory["name"], f"/blog/{cat_slug}/{sub_slug}"))
    crumbs.append((post["title"], None))

    breadcrumbs_html, breadcrumbs_json_ld = build_breadcrumbs_html(crumbs)

    # More in category posts (3-4 posts, prefer same subcategory, then category, then others)
    same_sub = [p for p in all_posts if p["id"] != post_id and p["category"] == cat_slug and p.get("subcategory") == sub_slug]
    same_cat = [p for p in all_posts if p["id"] != post_id and p["category"] == cat_slug and p not in same_sub]
    others = [p for p in all_posts if p["id"] != post_id and p not in same_sub and p not in same_cat]

    related_posts = (same_sub + same_cat + others)[:3]
    related_cards = []
    for rp in related_posts:
        related_cards.append(build_article_card_html(rp, category["name"]))

    header_html = build_header_html("blog", taxonomy, visible_categories)
    footer_html = build_footer_html(visible_categories)
    app_cta_html = build_app_cta_html()

    canonical_url = f"{SITE_URL}{get_post_url(post)}"
    img_url = f"{SITE_URL}/{post['image']}" if not post['image'].startswith("http") else post['image']

    meta_title = post.get("metaTitle") or f"{post['title']} | MiGynae"
    meta_desc = post.get("metaDescription") or post["excerpt"]
    if len(meta_desc) > 155:
        meta_desc = meta_desc[:152] + "..."
    meta_keywords = post.get("metaKeywords", "").strip()
    meta_keywords_tag = f'\n    <meta name="keywords" content="{escape_html(meta_keywords)}">' if meta_keywords else ""
    seo_comment_block = f"\n    <!--\n{post['seoComment'].strip()}\n    -->" if post.get("seoComment") else ""
    image_alt = post.get("imageAlt") or post["title"]

    post_lang = post.get("lang", "en")
    lang_attr = f'lang="{post_lang}"' + (' dir="ltr"' if post_lang == "hi" else '')

    hreflang_tags = ""
    if post.get("hreflang_en"):
        en_url = f"{SITE_URL}{post['hreflang_en']}"
        hi_url = canonical_url
        hreflang_tags = f"""    <link rel="alternate" hreflang="hi" href="{hi_url}">
    <link rel="alternate" hreflang="en" href="{en_url}">
    <link rel="alternate" hreflang="x-default" href="{en_url}">"""
    elif post.get("hreflang_hi"):
        hi_url = f"{SITE_URL}{post['hreflang_hi']}"
        en_url = canonical_url
        hreflang_tags = f"""    <link rel="alternate" hreflang="en" href="{en_url}">
    <link rel="alternate" hreflang="hi" href="{hi_url}">
    <link rel="alternate" hreflang="x-default" href="{en_url}">"""

    lang_toggle_html = ""
    if post.get("hreflang_en"):
        lang_toggle_html = f"""            <div class="lang-switch-bar" style="margin: 14px 0 20px; padding: 10px 16px; background: #fff5f7; border: 1px solid #fecdd3; border-radius: 10px; display: inline-flex; align-items: center; gap: 10px; font-size: 14.5px;">
                <span>🌐 यह लेख <strong>हिन्दी</strong> में है।</span>
                <a href="{post['hreflang_en']}" style="color: #cf3476; font-weight: 600; text-decoration: underline;">Read in English →</a>
            </div>"""
    elif post.get("hreflang_hi"):
        lang_toggle_html = f"""            <div class="lang-switch-bar" style="margin: 14px 0 20px; padding: 10px 16px; background: #fff5f7; border: 1px solid #fecdd3; border-radius: 10px; display: inline-flex; align-items: center; gap: 10px; font-size: 14.5px;">
                <span>🌐 This article is also available in Hindi.</span>
                <a href="{post['hreflang_hi']}" style="color: #cf3476; font-weight: 600; text-decoration: underline;">हिन्दी में पढ़ें →</a>
            </div>"""

    article_schema = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "inLanguage": post_lang,
        "headline": post.get("metaTitle", post["title"]),
        "description": meta_desc,
        "image": img_url,
        "datePublished": post["date"],
        "dateModified": post["date"],
        "mainEntityOfPage": {
            "@type": "WebPage",
            "@id": canonical_url
        },
        "author": {
            "@type": "Physician",
            "name": post.get("medicalReviewer", "Dr. Shuchita Batra, MBBS, MD (Obstetrics & Gynaecology)")
        },
        "publisher": {
            "@type": "Organization",
            "name": "MiGynae",
            "url": SITE_URL,
            "logo": {
                "@type": "ImageObject",
                "url": f"{SITE_URL}/favicon-180.png"
            }
        }
    }
    if meta_keywords:
        article_schema["keywords"] = meta_keywords

    medical_webpage_script = ""
    if post.get("medicalEntity"):
        reviewer_obj = {
            "@type": "Person",
            "name": post.get("medicalReviewer", "Dr. Shuchita Batra, MBBS, MD (Obstetrics & Gynaecology)"),
            "jobTitle": "Obstetrician & Gynaecologist"
        }
        plain_words = len(re.sub(r"<[^>]+>", " ", post.get("content", "")).split())
        article_schema["articleSection"] = category.get("name", category.get("slug", ""))
        article_schema["wordCount"] = plain_words
        article_schema["reviewedBy"] = reviewer_obj
        article_schema["about"] = post["medicalEntity"]
        article_schema["speakable"] = {
            "@type": "SpeakableSpecification",
            "cssSelector": [".post-title", ".quick-answer-box"]
        }
        medical_webpage = {
            "@context": "https://schema.org",
            "@type": "MedicalWebPage",
            "name": post["title"],
            "url": canonical_url,
            "inLanguage": post_lang,
            "datePublished": post["date"],
            "dateModified": post["date"],
            "lastReviewed": post["date"],
            "reviewedBy": reviewer_obj,
            "medicalAudience": {
                "@type": "PeopleAudience",
                "audienceType": "Patients"
            },
            "specialty": "Obstetrics and Gynaecology",
            "about": post["medicalEntity"],
            "speakable": {
                "@type": "SpeakableSpecification",
                "cssSelector": [".post-title", ".quick-answer-box"]
            }
        }
        medical_webpage_script = f"""    <script type="application/ld+json">
{json.dumps(medical_webpage, indent=4)}
    </script>
"""

    faq_schema_script = ""
    if post.get("faqs"):
        faq_schema = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "inLanguage": post_lang,
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q["question"],
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": q["answer"]
                    }
                }
                for q in post["faqs"]
            ]
        }
        faq_schema_script = f"""    <script type="application/ld+json">
{json.dumps(faq_schema, indent=4)}
    </script>"""

    return f"""<!DOCTYPE html>
<html {lang_attr}>
<head>
    <!-- Microsoft Clarity -->
    <script type="text/javascript">
        (function(c,l,a,r,i,t,y){{
            c[a]=c[a]||function(){{(c[a].q=c[a].q||[]).push(arguments)}};
            t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;
            y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);
        }})(window, document, "clarity", "script", "zqjxe5hnwn");
    </script>
    <base href="/">
    <meta charset="UTF-8">
    <script>
      (function () {{
        var p = window.location.pathname;
        if (p.endsWith('.html')) {{
          var c = p.replace(/\\.html$/, '');
          if (c === '/index' || c.endsWith('/index')) c = c.slice(0, -5) || '/';
          window.location.replace(c + window.location.search + window.location.hash);
        }}
      }})();
    </script>

    <!-- Google tag (gtag.js) -->
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-YRTYHVLS8B"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){{dataLayer.push(arguments);}}
      gtag('js', new Date());
      gtag('config', 'G-YRTYHVLS8B');
    </script>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="icon" href="/favicon.ico" sizes="any">
    <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
    <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16.png">
    <link rel="apple-touch-icon" sizes="180x180" href="/favicon-180.png">
    <title>{escape_html(meta_title)}</title>
    <meta name="description" content="{escape_html(meta_desc)}">{meta_keywords_tag}{seo_comment_block}
    <link rel="canonical" href="{canonical_url}">
{hreflang_tags}
    <meta property="og:type" content="article">
    <meta property="og:url" content="{canonical_url}">
    <meta property="og:title" content="{escape_html(meta_title)}">
    <meta property="og:description" content="{escape_html(meta_desc)}">
    <meta property="og:image" content="{img_url}">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{escape_html(meta_title)}">
    <meta name="twitter:description" content="{escape_html(meta_desc)}">
    <script type="application/ld+json">
{breadcrumbs_json_ld}
    </script>
    <script type="application/ld+json">
{json.dumps(article_schema, indent=4)}
    </script>
{medical_webpage_script}{faq_schema_script}
    <link rel="stylesheet" href="css/index.min.css">
    <link rel="stylesheet" href="css/landing.min.css">
    <link rel="stylesheet" href="css/blog-redesign.css">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        .post-banner {{
            width: 100%;
            height: auto;
            border-radius: 20px;
            margin: 20px 0 30px;
            background: #f8f9fa;
            display: block;
        }}
        .post-content-wrap {{
            max-width: 820px;
            margin: 0 auto;
            background: #ffffff;
            padding: 30px 20px 60px;
        }}
        .post-title {{
            font-size: 2.5rem;
            font-weight: 800;
            color: #2c3e50;
            line-height: 1.25;
            margin: 16px 0 20px;
        }}
        .post-body {{
            font-size: 1.1rem;
            line-height: 1.8;
            color: #374151;
            margin-top: 30px;
        }}
        .post-body[lang="hi"], html[lang="hi"] .post-body, html[lang="hi"] .post-title {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Kohinoor Devanagari', 'Noto Sans Devanagari', 'Segoe UI', Roboto, sans-serif;
            line-height: 1.85;
        }}
        .post-body h2 {{
            font-size: 1.75rem;
            color: #1f2937;
            margin: 36px 0 16px;
        }}
        .post-body h3 {{
            font-size: 1.35rem;
            color: #374151;
            margin: 28px 0 12px;
        }}
        .post-body p {{
            margin-bottom: 20px;
        }}
        .post-body ul {{
            margin-bottom: 24px;
            padding-left: 24px;
        }}
        .post-body li {{
            margin-bottom: 10px;
        }}
    </style>
</head>
<body class="blog-page">
{header_html}

    <main style="padding-top: 90px;">
        {breadcrumbs_html}

        <article class="post-content-wrap">
            <div class="post-meta-top">
                <a href="/blog/{category['slug']}" class="category-badge">{escape_html(category['name'])}</a>
                <span style="font-size: 14px; color: #9ca3af; margin-left: 12px;">
                    <i class="far fa-calendar-alt"></i> {format_date(post['date'])} · <i class="far fa-clock"></i> {escape_html(post.get('readTime', '8 min read'))}
                </span>
            </div>

{lang_toggle_html}

            <h1 class="post-title">{escape_html(post['title'])}</h1>

            <div class="medical-reviewer-banner">
                <i class="fas fa-user-md"></i>
                <span>Medically reviewed by {escape_html(post.get('medicalReviewer', 'Dr. Shuchita Batra, MBBS, MD (Obstetrics & Gynaecology)'))}</span>
            </div>

            <img src="/{post['image'].lstrip('/')}" alt="{escape_html(image_alt)}" class="post-banner" width="820" height="440">

            <div class="post-body">
                {post['content']}
            </div>

            <section class="more-in-category-section">
                <h2 class="more-in-category-title">More in {escape_html(category['name'])}</h2>
                <div class="articles-grid">
                    {"".join(related_cards)}
                </div>
            </section>

{app_cta_html}
        </article>
    </main>

{footer_html}

    <script>
        (function () {{
            var toggle = document.querySelector('.mobile-menu');
            var nav = document.querySelector('.nav-links');
            var megaTrigger = document.querySelector('.mega-menu-trigger');
            var navMenuHasSub = document.querySelector('.nav-item-has-menu');

            if (toggle && nav) {{
                function setOpen(open) {{
                    nav.classList.toggle('open', open);
                    toggle.classList.toggle('open', open);
                    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
                }}

                toggle.addEventListener('click', function () {{
                    setOpen(!nav.classList.contains('open'));
                }});

                toggle.addEventListener('keydown', function (e) {{
                    if (e.key === 'Enter' || e.key === ' ') {{
                        e.preventDefault();
                        setOpen(!nav.classList.contains('open'));
                    }}
                }});
            }}

            if (megaTrigger && navMenuHasSub) {{
                megaTrigger.addEventListener('click', function (e) {{
                    if (window.innerWidth <= 900) {{
                        e.preventDefault();
                        navMenuHasSub.classList.toggle('mobile-open');
                        var expanded = navMenuHasSub.classList.contains('mobile-open');
                        megaTrigger.setAttribute('aria-expanded', expanded ? 'true' : 'false');
                    }}
                }});

                document.addEventListener('keydown', function (e) {{
                    if (e.key === 'Escape') {{
                        navMenuHasSub.classList.remove('mobile-open');
                        var mm = document.getElementById('blogMegaMenu');
                        if (mm) mm.classList.remove('is-open');
                        megaTrigger.setAttribute('aria-expanded', 'false');
                    }}
                }});
            }}
        }})();
    </script>
</body>
</html>"""

def render_guide_page(post, category, subcategory, taxonomy, visible_categories, all_posts, guides_meta):
    """
    Renders a migrated guide page at /blog/<slug> with full featured banner,
    H1 heading, medical reviewer badge, scoped guide widget & typography CSS,
    complete on-page SEO tags, BlogPosting + FAQPage schemas, hreflang tags,
    breadcrumbs, and "More in Category" + App CTA blocks.
    """
    post_id = post["id"]
    cat_slug = category["slug"]
    sub_slug = subcategory["slug"] if subcategory else None

    crumbs = [
        ("Home", "/"),
        ("Blog", "/blog"),
        (category["name"], f"/blog/{cat_slug}")
    ]
    if subcategory:
        crumbs.append((subcategory["name"], f"/blog/{cat_slug}/{sub_slug}"))
    crumbs.append((post["title"], None))

    breadcrumbs_html, breadcrumbs_json_ld = build_breadcrumbs_html(crumbs)

    # Related posts
    same_sub = [p for p in all_posts if p["id"] != post_id and p["category"] == cat_slug and p.get("subcategory") == sub_slug]
    same_cat = [p for p in all_posts if p["id"] != post_id and p["category"] == cat_slug and p not in same_sub]
    others = [p for p in all_posts if p["id"] != post_id and p not in same_sub and p not in same_cat]
    related_posts = (same_sub + same_cat + others)[:3]
    related_cards = [build_article_card_html(rp, category["name"]) for rp in related_posts]

    header_html = build_header_html("blog", taxonomy, visible_categories)
    footer_html = build_footer_html(visible_categories)
    app_cta_html = build_app_cta_html()

    canonical_url = f"{SITE_URL}{get_post_url(post)}"
    img_url = f"{SITE_URL}/{post['image'].lstrip('/')}" if not post["image"].startswith("http") else post["image"]

    meta_title = post.get("metaTitle") or f"{post['title']} | MiGynae"
    meta_desc = post.get("metaDescription") or post["excerpt"]
    if len(meta_desc) > 155:
        meta_desc = meta_desc[:152] + "..."
    meta_keywords = post.get("metaKeywords", "").strip()
    meta_keywords_tag = f'\n    <meta name="keywords" content="{escape_html(meta_keywords)}">' if meta_keywords else ""
    seo_comment_block = f"\n    <!--\n{post['seoComment'].strip()}\n    -->" if post.get("seoComment") else ""
    image_alt = post.get("imageAlt") or post["title"]

    post_lang = post.get("lang", "en")
    lang_attr = f'lang="{post_lang}"' + (' dir="ltr"' if post_lang == "hi" else '')

    hreflang_tags = ""
    if post.get("hreflang_hi"):
        hi_url = f"{SITE_URL}{post['hreflang_hi']}"
        en_url = canonical_url
        hreflang_tags = f"""\n    <link rel="alternate" hreflang="en" href="{en_url}">
    <link rel="alternate" hreflang="hi" href="{hi_url}">
    <link rel="alternate" hreflang="x-default" href="{en_url}">"""

    lang_toggle_html = ""
    if post.get("hreflang_hi"):
        lang_toggle_html = f"""            <div class="lang-switch-bar" style="margin: 14px 0 20px; padding: 10px 16px; background: #fff5f7; border: 1px solid #fecdd3; border-radius: 10px; display: inline-flex; align-items: center; gap: 10px; font-size: 14.5px;">
                <span>🌐 This article is also available in Hindi.</span>
                <a href="{post['hreflang_hi']}" style="color: #cf3476; font-weight: 600; text-decoration: underline;">हिन्दी में पढ़ें →</a>
            </div>"""

    # BlogPosting schema
    article_schema = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "inLanguage": post_lang,
        "headline": meta_title,
        "description": meta_desc,
        "image": img_url,
        "datePublished": post.get("date", "2026-09-15"),
        "dateModified": post.get("date", "2026-12-02"),
        "mainEntityOfPage": {
            "@type": "WebPage",
            "@id": canonical_url
        },
        "author": {
            "@type": "Physician",
            "name": post.get("medicalReviewer", "Dr. Shuchita Batra, MBBS, MD (Obstetrics & Gynaecology)")
        },
        "publisher": {
            "@type": "Organization",
            "name": "MiGynae",
            "url": SITE_URL,
            "logo": {
                "@type": "ImageObject",
                "url": f"{SITE_URL}/favicon-180.png"
            }
        }
    }
    if meta_keywords:
        article_schema["keywords"] = meta_keywords

    medical_webpage_script = ""
    if post.get("medicalEntity"):
        reviewer_obj = {
            "@type": "Person",
            "name": post.get("medicalReviewer", "Dr. Shuchita Batra, MBBS, MD (Obstetrics & Gynaecology)"),
            "jobTitle": "Obstetrician & Gynaecologist"
        }
        plain_words = len(re.sub(r"<[^>]+>", " ", post.get("content", "")).split())
        article_schema["articleSection"] = category.get("name", category.get("slug", ""))
        article_schema["wordCount"] = plain_words
        article_schema["reviewedBy"] = reviewer_obj
        article_schema["about"] = post["medicalEntity"]
        article_schema["speakable"] = {
            "@type": "SpeakableSpecification",
            "cssSelector": [".post-title", ".quick-answer-box"]
        }
        medical_webpage = {
            "@context": "https://schema.org",
            "@type": "MedicalWebPage",
            "name": post["title"],
            "url": canonical_url,
            "inLanguage": post_lang,
            "datePublished": post["date"],
            "dateModified": post["date"],
            "lastReviewed": post["date"],
            "reviewedBy": reviewer_obj,
            "medicalAudience": {
                "@type": "PeopleAudience",
                "audienceType": "Patients"
            },
            "specialty": "Obstetrics and Gynaecology",
            "about": post["medicalEntity"],
            "speakable": {
                "@type": "SpeakableSpecification",
                "cssSelector": [".post-title", ".quick-answer-box"]
            }
        }
        medical_webpage_script = f"""    <script type="application/ld+json">
{json.dumps(medical_webpage, indent=4)}
    </script>
"""

    faq_schema_script = ""
    if post.get("faqs"):
        faq_schema = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "inLanguage": post_lang,
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q["question"],
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": q["answer"]
                    }
                }
                for q in post["faqs"]
            ]
        }
        faq_schema_script = f"""\n    <script type="application/ld+json">
{json.dumps(faq_schema, indent=4)}
    </script>"""

    # Guide-specific metadata (custom styles + original schemas if populated)
    meta = guides_meta.get(post_id, {})
    custom_styles = meta.get("custom_styles", "")
    custom_schemas = meta.get("custom_schemas", [])

    extra_schema_tags = ""
    for schema in custom_schemas:
        schema_str = json.dumps(schema, indent=4)
        extra_schema_tags += f'\n    <script type="application/ld+json">\n{schema_str}\n    </script>'

    custom_style_tag = f"\n    <style>\n{custom_styles}\n    </style>" if custom_styles else ""

    date_str = format_date(post.get("date", ""))
    read_time = escape_html(post.get("readTime", "8 min read"))

    more_section = ""
    if related_cards:
        more_section = f"""
            <section class="more-in-category-section">
                <h2 class="more-in-category-title">More in {escape_html(category["name"])}</h2>
                <div class="articles-grid">
                    {"".join(related_cards)}
                </div>
            </section>"""

    return f"""<!DOCTYPE html>
<html {lang_attr}>
<head>
    <!-- Microsoft Clarity -->
    <script type="text/javascript">
        (function(c,l,a,r,i,t,y){{
            c[a]=c[a]||function(){{(c[a].q=c[a].q||[]).push(arguments)}};
            t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;
            y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);
        }})(window, document, "clarity", "script", "zqjxe5hnwn");
    </script>
    <base href="/">
    <meta charset="UTF-8">
    <script>
      (function () {{
        var p = window.location.pathname;
        if (p.endsWith('.html')) {{
          var c = p.replace(/\\.html$/, '');
          if (c === '/index' || c.endsWith('/index')) c = c.slice(0, -5) || '/';
          window.location.replace(c + window.location.search + window.location.hash);
        }}
      }})();
    </script>

    <!-- Google tag (gtag.js) -->
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-YRTYHVLS8B"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){{dataLayer.push(arguments);}}
      gtag('js', new Date());
      gtag('config', 'G-YRTYHVLS8B');
    </script>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="icon" href="/favicon.ico" sizes="any">
    <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
    <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16.png">
    <link rel="apple-touch-icon" sizes="180x180" href="/favicon-180.png">
    <title>{escape_html(meta_title)}</title>
    <meta name="description" content="{escape_html(meta_desc)}">{meta_keywords_tag}{seo_comment_block}
    <link rel="canonical" href="{canonical_url}">{hreflang_tags}
    <meta property="og:type" content="article">
    <meta property="og:url" content="{canonical_url}">
    <meta property="og:title" content="{escape_html(meta_title)}">
    <meta property="og:description" content="{escape_html(meta_desc)}">
    <meta property="og:image" content="{img_url}">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{escape_html(meta_title)}">
    <meta name="twitter:description" content="{escape_html(meta_desc)}">
    <script type="application/ld+json">
{breadcrumbs_json_ld}
    </script>
    <script type="application/ld+json">
{json.dumps(article_schema, indent=4)}
    </script>{faq_schema_script}{extra_schema_tags}
    <link rel="stylesheet" href="css/index.min.css">
    <link rel="stylesheet" href="css/landing.min.css">
    <link rel="stylesheet" href="css/blog-redesign.css">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        .post-content-wrap {{
            max-width: 820px;
            margin: 0 auto;
            background: #ffffff;
            padding: 30px 20px 60px;
        }}
        .post-title {{
            font-size: 2.35rem;
            font-weight: 800;
            color: #2c3e50;
            line-height: 1.25;
            margin: 16px 0 20px;
        }}
        .post-banner {{
            width: 100%;
            height: auto;
            border-radius: 20px;
            margin: 20px 0 30px;
            background: #f8f9fa;
            display: block;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.06);
        }}
        /* ---- Scoped Guide Body Typography & Spacing ---- */
        .guide-body {{
            --g-primary: #cf3476;
            --g-primary-dark: #7b4f9e;
            --g-primary-light: #fff5f7;
            --g-text-dark: #1f2937;
            --g-text-body: #374151;
            --g-text-muted: #6b7280;
            --g-green: #16a34a;
            --g-green-dark: #166534;
            --g-green-light: #f0fdf4;
            --g-red: #dc2626;
            --g-red-light: #fef2f2;
            --g-amber: #d97706;
            --g-amber-light: #fffbeb;
            font-size: 1.07rem;
            line-height: 1.8;
            color: var(--g-text-body);
            margin-top: 24px;
        }}
        .guide-body p {{
            margin: 0 0 18px;
            line-height: 1.8;
            color: var(--g-text-body);
        }}
        .guide-body p:last-child {{
            margin-bottom: 0;
        }}
        .guide-body a {{
            color: var(--g-primary);
            font-weight: 600;
            text-decoration: underline;
            text-underline-offset: 2px;
        }}
        .guide-body a:hover {{
            color: #9f1239;
        }}
        .guide-body h2 {{
            font-size: 1.65rem;
            font-weight: 800;
            color: var(--g-text-dark);
            margin: 36px 0 16px;
            line-height: 1.3;
        }}
        .guide-body h3 {{
            font-size: 1.25rem;
            font-weight: 700;
            color: #2c3e50;
            margin: 24px 0 12px;
            line-height: 1.35;
        }}
        .guide-body ul, .guide-body ol {{
            margin: 0 0 20px;
            padding-left: 24px;
        }}
        .guide-body li {{
            margin-bottom: 10px;
            line-height: 1.75;
        }}
        .guide-body .article-body {{
            margin-top: 12px;
        }}
        .guide-body .article-body h2 {{
            font-size: 1.65rem;
            color: #1f2937;
            margin: 36px 0 14px;
        }}
        .guide-body .article-body p {{
            margin-bottom: 18px;
        }}
        .guide-body .highlight {{
            color: var(--g-primary-dark);
            font-weight: 600;
        }}

        /* ---- Intro Callout Card ---- */
        .guide-body .intro-card {{
            background: #fff5f7;
            border: 1px solid #fecdd3;
            border-left: 4px solid var(--g-primary);
            border-radius: 12px;
            padding: 20px 24px;
            margin: 0 0 28px;
            font-size: 1.05rem;
            line-height: 1.75;
            color: #374151;
        }}
        .guide-body .intro-card strong {{
            color: #9f1239;
            font-weight: 700;
        }}

        /* ---- Numbered Section Cards ---- */
        .guide-body .section {{
            margin: 30px 0;
            border-radius: 16px;
            border: 1px solid #f1e6ef;
            box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
            overflow: hidden;
            background: #ffffff;
        }}
        .guide-body .section-header {{
            background: linear-gradient(135deg, #cf3476 0%, #8b5cf6 100%);
            color: #ffffff;
            padding: 16px 22px;
            margin: 0;
            text-align: left;
            display: flex;
            align-items: center;
            gap: 14px;
        }}
        .guide-body .section-number {{
            background: rgba(255, 255, 255, 0.24);
            width: 34px;
            height: 34px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 800;
            font-size: 15px;
            flex-shrink: 0;
        }}
        .guide-body .section-header h2 {{
            margin: 0;
            font-size: 1.25rem;
            font-weight: 700;
            color: #ffffff;
            line-height: 1.3;
        }}
        .guide-body .section-body {{
            padding: 24px 24px;
            background: #ffffff;
        }}
        .guide-body .section-body > p {{
            margin-bottom: 16px;
        }}
        .guide-body .section-body > p:last-child {{
            margin-bottom: 0;
        }}

        /* ---- Inner Cards & Two-Column Grid ---- */
        .guide-body .card {{
            background: #fdf8fa;
            border: 1px solid #f5dde8;
            border-radius: 12px;
            padding: 18px 20px;
            margin: 16px 0;
        }}
        .guide-body .card:first-child {{
            margin-top: 0;
        }}
        .guide-body .card:last-child {{
            margin-bottom: 0;
        }}
        .guide-body .card-title {{
            font-weight: 700;
            font-size: 0.92rem;
            color: var(--g-primary-dark);
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .guide-body .card p {{
            font-size: 1rem;
            margin-bottom: 12px;
        }}
        .guide-body .card p:last-child {{
            margin-bottom: 0;
        }}
        .guide-body .card.ok {{
            background: var(--g-green-light);
            border-color: #bbf7d0;
        }}
        .guide-body .card.ok .card-title {{
            color: var(--g-green-dark);
        }}
        .guide-body .card.no {{
            background: var(--g-red-light);
            border-color: #fecaca;
        }}
        .guide-body .card.no .card-title {{
            color: var(--g-red);
        }}
        .guide-body .card.warn-soft {{
            background: var(--g-amber-light);
            border-color: #fde68a;
        }}
        .guide-body .card.warn-soft .card-title {{
            color: #b45309;
        }}
        .guide-body .two-col {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 16px;
            margin: 16px 0;
        }}
        .guide-body .two-col > .card {{
            margin: 0;
        }}

        /* ---- Custom Lists ---- */
        .guide-body ul.check-list,
        .guide-body ul.cross-list,
        .guide-body ul.dot-list,
        .guide-body ul.privacy-list {{
            list-style: none;
            padding-left: 0;
            margin: 8px 0 14px;
        }}
        .guide-body ul.check-list li,
        .guide-body ul.cross-list li,
        .guide-body ul.privacy-list li {{
            padding: 6px 0 6px 26px;
            position: relative;
            margin-bottom: 6px;
            font-size: 1rem;
        }}
        .guide-body ul.check-list li::before,
        .guide-body ul.privacy-list li::before {{
            content: "\\2713";
            position: absolute;
            left: 0;
            top: 6px;
            color: var(--g-green);
            font-weight: 800;
        }}
        .guide-body ul.cross-list li::before {{
            content: "\\2715";
            position: absolute;
            left: 0;
            top: 6px;
            color: var(--g-red);
            font-weight: 800;
        }}
        .guide-body ul.dot-list li {{
            padding: 6px 0 6px 20px;
            position: relative;
            margin-bottom: 6px;
            font-size: 1rem;
        }}
        .guide-body ul.dot-list li::before {{
            content: "";
            position: absolute;
            left: 2px;
            top: 16px;
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: var(--g-primary);
        }}
        .guide-body ul.dot-list li b {{
            color: #1f2937;
        }}

        /* ---- Numbered Tips & Doctor Questions ---- */
        .guide-body .tip {{
            display: flex;
            gap: 14px;
            align-items: flex-start;
            padding: 14px 0;
            border-top: 1px solid #f1f5f9;
        }}
        .guide-body .tip:first-of-type {{
            border-top: none;
            padding-top: 4px;
        }}
        .guide-body .tip .n {{
            flex: none;
            width: 30px;
            height: 30px;
            border-radius: 50%;
            background: linear-gradient(135deg, #cf3476, #8b5cf6);
            color: #ffffff;
            font-weight: 800;
            font-size: 14px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-top: 2px;
        }}
        .guide-body .tip .tip-body strong {{
            display: block;
            font-size: 1.03rem;
            color: #1f2937;
            margin-bottom: 4px;
        }}
        .guide-body .tip .tip-body span {{
            font-size: 0.98rem;
            color: #4b5563;
            line-height: 1.65;
        }}
        .guide-body ol.q-list {{
            list-style: none;
            counter-reset: q;
            padding-left: 0;
            margin: 8px 0 12px;
        }}
        .guide-body ol.q-list li {{
            position: relative;
            padding: 10px 0 10px 38px;
            border-top: 1px solid #f1f5f9;
            margin-bottom: 0;
        }}
        .guide-body ol.q-list li:first-child {{
            border-top: none;
        }}
        .guide-body ol.q-list li::before {{
            counter-increment: q;
            content: counter(q);
            position: absolute;
            left: 0;
            top: 10px;
            width: 26px;
            height: 26px;
            border-radius: 50%;
            background: #fce7f3;
            color: #9d174d;
            font-weight: 700;
            font-size: 13px;
            display: flex;
            align-items: center;
            justify-content: center;
        }}

        /* ---- Myths vs Facts ---- */
        .guide-body .mf-item {{
            padding: 14px 0;
            border-top: 1px solid #f1f5f9;
        }}
        .guide-body .mf-item:first-child {{
            border-top: none;
            padding-top: 4px;
        }}
        .guide-body .mf-line {{
            font-size: 1rem;
            line-height: 1.65;
        }}
        .guide-body .mf-line + .mf-line {{
            margin-top: 8px;
        }}
        .guide-body .mf-tag {{
            display: inline-block;
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 0.5px;
            text-transform: uppercase;
            padding: 2px 9px;
            border-radius: 12px;
            margin-right: 8px;
            vertical-align: middle;
        }}
        .guide-body .mf-tag.myth {{
            background: #fee2e2;
            color: #b91c1c;
        }}
        .guide-body .mf-tag.fact {{
            background: #dcfce7;
            color: #166534;
        }}

        /* ---- Callout Boxes: Warning, Danger, Reassure, Goal, Quote ---- */
        .guide-body .warning-box {{
            background: var(--g-amber-light);
            border: 1px solid #fde68a;
            border-left: 4px solid var(--g-amber);
            border-radius: 10px;
            padding: 18px 20px;
            margin: 18px 0;
        }}
        .guide-body .warning-box .warning-title {{
            font-weight: 700;
            color: #92400e;
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 1.02rem;
        }}
        .guide-body .warning-box ul {{
            list-style: none;
            padding-left: 0;
            margin: 0;
        }}
        .guide-body .warning-box li {{
            padding: 4px 0 4px 18px;
            position: relative;
            margin-bottom: 4px;
        }}
        .guide-body .warning-box li::before {{
            content: "\\2022";
            position: absolute;
            left: 2px;
            color: var(--g-amber);
            font-weight: 800;
        }}
        .guide-body .danger-box {{
            background: var(--g-red-light);
            border: 1px solid #fecaca;
            border-left: 4px solid var(--g-red);
            border-radius: 10px;
            padding: 18px 20px;
            margin: 18px 0;
        }}
        .guide-body .danger-box .danger-title {{
            font-weight: 700;
            color: #991b1b;
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 1.02rem;
        }}
        .guide-body .reassure {{
            background: var(--g-green-light);
            border: 1px solid #bbf7d0;
            border-radius: 12px;
            padding: 18px 20px;
            margin: 18px 0;
        }}
        .guide-body .reassure .r-title {{
            font-weight: 700;
            color: var(--g-green-dark);
            margin-bottom: 6px;
        }}
        .guide-body .goal-box {{
            background: #f5f3ff;
            border: 1px solid #ddd6fe;
            border-left: 4px solid #7c3aed;
            border-radius: 10px;
            padding: 16px 20px;
            margin: 16px 0;
            font-size: 1rem;
        }}
        .guide-body .goal-box strong {{
            color: #5b21b6;
        }}
        .guide-body .note-quote {{
            background: linear-gradient(135deg, #fff5f7, #ffffff);
            border: 1px solid #fecdd3;
            border-left: 4px solid var(--g-primary);
            border-radius: 12px;
            padding: 18px 22px;
            margin: 22px 0;
            font-style: italic;
            font-size: 1.03rem;
        }}

        /* ---- Chips & Timelines ---- */
        .guide-body .chips {{
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin: 10px 0 6px;
        }}
        .guide-body .chip {{
            background: #fdf2f8;
            border: 1px solid #fbcfe8;
            color: #9d174d;
            font-size: 0.9rem;
            font-weight: 600;
            padding: 7px 14px;
            border-radius: 20px;
        }}
        .guide-body .timeline {{
            position: relative;
            margin: 12px 0 8px 6px;
        }}
        .guide-body .timeline::before {{
            content: "";
            position: absolute;
            left: 5px;
            top: 8px;
            bottom: 10px;
            width: 2px;
            background: #fbcfe8;
        }}
        .guide-body .tl-node {{
            position: relative;
            padding: 0 0 18px 28px;
        }}
        .guide-body .tl-node:last-child {{
            padding-bottom: 0;
        }}
        .guide-body .tl-node::before {{
            content: "";
            position: absolute;
            left: 0;
            top: 6px;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            background: var(--g-primary);
            border: 2px solid #ffffff;
            box-shadow: 0 0 0 2px #fbcfe8;
        }}
        .guide-body .tl-1 {{
            font-weight: 700;
            font-size: 1rem;
            color: #1f2937;
            margin-bottom: 4px;
        }}
        .guide-body .tl-2 {{
            font-size: 0.96rem;
            color: #4b5563;
            line-height: 1.65;
        }}

        /* ---- Week Blocks, Exercises, Routines, Q&A Items, Care Tables ---- */
        .guide-body .week-block {{
            border: 1px solid #e9d5ff;
            border-radius: 12px;
            overflow: hidden;
            margin: 16px 0;
            background: #ffffff;
        }}
        .guide-body .week-block-header {{
            background: #faf5ff;
            padding: 12px 18px;
            border-bottom: 1px solid #e9d5ff;
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            font-weight: 700;
            color: #6b21a8;
        }}
        .guide-body .week-focus {{
            font-size: 0.85rem;
            font-weight: 600;
            background: #f3e8ff;
            color: #7e22ce;
            padding: 3px 10px;
            border-radius: 999px;
        }}
        .guide-body .week-block-body {{
            padding: 16px 18px;
        }}
        .guide-body .exercise-item {{
            display: flex;
            gap: 14px;
            align-items: flex-start;
            padding: 12px 0;
            border-bottom: 1px solid #f1f5f9;
        }}
        .guide-body .exercise-item:last-child {{
            border-bottom: none;
            padding-bottom: 0;
        }}
        .guide-body .exercise-icon {{
            width: 38px;
            height: 38px;
            border-radius: 10px;
            background: #fdf2f8;
            color: var(--g-primary);
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            font-size: 16px;
        }}
        .guide-body .exercise-text strong {{
            display: block;
            color: #1f2937;
            margin-bottom: 3px;
        }}
        .guide-body .exercise-text span {{
            color: #4b5563;
            font-size: 0.96rem;
            line-height: 1.6;
        }}
        .guide-body .routine-row {{
            display: flex;
            gap: 16px;
            padding: 12px 0;
            border-bottom: 1px solid #f1f5f9;
        }}
        .guide-body .routine-row:last-child {{
            border-bottom: none;
        }}
        .guide-body .routine-time {{
            min-width: 110px;
            font-weight: 700;
            color: var(--g-primary-dark);
            font-size: 0.95rem;
        }}
        .guide-body .routine-text {{
            flex: 1;
            color: #374151;
            font-size: 0.98rem;
        }}
        .guide-body .qa-item {{
            position: relative;
            padding: 12px 16px 12px 36px;
            background: #fdf8fa;
            border: 1px solid #f5dde8;
            border-radius: 10px;
            margin-bottom: 10px;
            font-weight: 500;
            color: #1f2937;
        }}
        .guide-body .qa-item::before {{
            content: "?";
            position: absolute;
            left: 12px;
            top: 12px;
            width: 18px;
            height: 18px;
            border-radius: 50%;
            background: var(--g-primary);
            color: #ffffff;
            font-size: 12px;
            font-weight: 800;
            display: flex;
            align-items: center;
            justify-content: center;
        }}
        .guide-body .care-table-wrap {{
            overflow-x: auto;
            margin: 18px 0;
        }}
        .guide-body table.care-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.96rem;
            border: 1px solid #f3d5de;
            border-radius: 10px;
            overflow: hidden;
        }}
        .guide-body table.care-table th,
        .guide-body table.care-table td {{
            padding: 12px 14px;
            text-align: left;
            vertical-align: top;
            border-bottom: 1px solid #f1f5f9;
            line-height: 1.6;
        }}
        .guide-body table.care-table thead th {{
            background: #fff1f2;
            color: #881337;
            font-weight: 700;
            border-bottom: 2px solid #fecdd3;
        }}
        .guide-body table.care-table tbody th {{
            background: #fdf8f9;
            font-weight: 700;
            color: #1f2937;
        }}
        .guide-body table.care-table ul {{
            margin: 0;
            padding-left: 18px;
        }}
        .guide-body table.care-table li {{
            margin-bottom: 6px;
        }}

        /* ---- Inline & Box CTA Widgets ---- */
        .guide-body .cta-inline {{
            background: linear-gradient(135deg, #fff5f7 0%, #fef2f4 100%);
            border: 1px solid #fecdd3;
            border-left: 4px solid var(--g-primary);
            border-radius: 14px;
            padding: 20px 24px;
            margin: 28px 0;
        }}
        .guide-body .cta-inline blockquote,
        .guide-body .cta-inline p {{
            font-style: italic;
            color: #881337;
            font-size: 1.04rem;
            font-weight: 600;
            margin: 0 0 14px;
        }}
        .guide-body .cta-box,
        .guide-body .cta-section {{
            background: linear-gradient(135deg, #fff5f7 0%, #fce7f3 100%);
            border: 1px solid #fbcfe8;
            border-radius: 16px;
            padding: 28px 24px;
            text-align: center;
            margin: 34px 0 24px;
        }}
        .guide-body .cta-section::before {{
            display: none;
        }}
        .guide-body .cta-box h3,
        .guide-body .cta-section h3 {{
            margin: 0 0 10px;
            font-size: 1.35rem;
            font-weight: 800;
            color: #881337;
        }}
        .guide-body .cta-box p,
        .guide-body .cta-section p {{
            color: #4b5563;
            font-size: 1rem;
            max-width: 560px;
            margin: 0 auto 20px;
        }}
        .guide-body .dl-row,
        .guide-body .cta-buttons {{
            display: flex;
            flex-wrap: wrap;
            gap: 12px;
            justify-content: flex-start;
            align-items: center;
        }}
        .guide-body .cta-box .dl-row,
        .guide-body .cta-section .cta-buttons {{
            justify-content: center;
        }}
        .guide-body a.dl-btn,
        .guide-body a.cta-btn {{
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            padding: 11px 20px;
            border-radius: 10px;
            font-weight: 700;
            font-size: 0.92rem;
            text-decoration: none;
            transition: transform 0.15s ease, opacity 0.2s ease;
        }}
        .guide-body a.dl-btn:hover,
        .guide-body a.cta-btn:hover {{
            opacity: 0.9;
            transform: translateY(-1px);
        }}
        .guide-body .dl-btn-android,
        .guide-body .cta-btn-android {{
            background: #111827;
            color: #ffffff;
        }}
        .guide-body .dl-btn-ios,
        .guide-body .cta-btn-ios {{
            background: var(--g-primary);
            color: #ffffff;
        }}

        /* ---- Interactive FAQ Accordions ---- */
        .guide-body .faq-block {{
            margin: 36px 0 24px;
            padding-top: 24px;
            border-top: 2px solid #fce7e7;
        }}
        .guide-body .faq-block h2 {{
            margin-top: 0;
            margin-bottom: 18px;
        }}
        .guide-body .faq-block details {{
            margin-bottom: 12px;
            border: 1px solid #f1f3f4;
            border-radius: 10px;
            padding: 14px 18px;
            background: #ffffff;
        }}
        .guide-body .faq-block summary {{
            font-weight: 600;
            cursor: pointer;
            color: #2c3e50;
            font-size: 15.5px;
            line-height: 1.5;
        }}
        .guide-body .faq-block details[open] summary {{
            color: var(--g-primary);
        }}
        .guide-body .faq-block .faq-ans,
        .guide-body .faq-block details p {{
            margin: 12px 0 4px;
            color: #4b5563;
            font-size: 15px;
            line-height: 1.75;
        }}

        /* ---- Related Reading Widget ---- */
        .guide-body .related-reading {{
            margin: 34px 0 24px;
            padding: 24px;
            background: #fdf5f5;
            border-radius: 12px;
            border-left: 4px solid #f27289;
        }}
        .guide-body .related-reading h3 {{
            margin: 0 0 14px;
            color: #2c3e50;
            font-size: 1.25rem;
        }}
        .guide-body .related-reading ul {{
            margin: 0;
            padding-left: 20px;
        }}
        .guide-body .related-reading li {{
            margin-bottom: 8px;
        }}
        .guide-body .related-reading li:last-child {{
            margin-bottom: 0;
        }}
        .guide-body .related-reading a {{
            color: #cf3476;
            font-weight: 600;
            text-decoration: none;
        }}
        .guide-body .related-reading a:hover {{
            text-decoration: underline;
        }}

        /* ---- Medical Disclaimer ---- */
        .guide-body .disclaimer {{
            margin: 28px 0 12px;
            padding: 16px 20px;
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            font-size: 0.88rem;
            color: #64748b;
            line-height: 1.65;
        }}

        @media (max-width: 700px) {{
            .post-title {{
                font-size: 1.8rem;
            }}
            .guide-body .two-col {{
                grid-template-columns: 1fr;
            }}
            .guide-body .routine-row {{
                flex-direction: column;
                gap: 4px;
            }}
            .guide-body .section-body {{
                padding: 18px 16px;
            }}
        }}
    </style>{custom_style_tag}
</head>
<body class="blog-page">
{header_html}

    <main style="padding-top: 90px;">
        {breadcrumbs_html}

        <article class="post-content-wrap">
            <div class="post-meta-top">
                <a href="/blog/{category["slug"]}" class="category-badge">{escape_html(category["name"])}</a>
                <span style="font-size: 14px; color: #9ca3af; margin-left: 12px;">
                    <i class="far fa-calendar-alt"></i> {date_str} · <i class="far fa-clock"></i> {read_time}
                </span>
            </div>

{lang_toggle_html}

            <h1 class="post-title">{escape_html(post["title"])}</h1>

            <div class="medical-reviewer-banner">
                <i class="fas fa-user-md"></i>
                <span>Medically reviewed by {escape_html(post.get("medicalReviewer", "Dr. Shuchita Batra, MBBS, MD (Obstetrics & Gynaecology)"))}</span>
            </div>

            <img src="/{post['image'].lstrip('/')}" alt="{escape_html(image_alt)}" class="post-banner" width="820" height="440">

            <div class="post-body guide-body">
                {post.get("content", "")}
            </div>

{more_section}

{app_cta_html}
        </article>
    </main>

{footer_html}

    <script>
        (function () {{
            var toggle = document.querySelector('.mobile-menu');
            var nav = document.querySelector('.nav-links');
            var megaTrigger = document.querySelector('.mega-menu-trigger');
            var navMenuHasSub = document.querySelector('.nav-item-has-menu');

            if (toggle && nav) {{
                function setOpen(open) {{
                    nav.classList.toggle('open', open);
                    toggle.classList.toggle('open', open);
                    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
                }}

                toggle.addEventListener('click', function () {{
                    setOpen(!nav.classList.contains('open'));
                }});

                toggle.addEventListener('keydown', function (e) {{
                    if (e.key === 'Enter' || e.key === ' ') {{
                        e.preventDefault();
                        setOpen(!nav.classList.contains('open'));
                    }}
                }});
            }}

            if (megaTrigger && navMenuHasSub) {{
                megaTrigger.addEventListener('click', function (e) {{
                    if (window.innerWidth <= 900) {{
                        e.preventDefault();
                        navMenuHasSub.classList.toggle('mobile-open');
                        var expanded = navMenuHasSub.classList.contains('mobile-open');
                        megaTrigger.setAttribute('aria-expanded', expanded ? 'true' : 'false');
                    }}
                }});

                document.addEventListener('keydown', function (e) {{
                    if (e.key === 'Escape') {{
                        navMenuHasSub.classList.remove('mobile-open');
                        var mm = document.getElementById('blogMegaMenu');
                        if (mm) mm.classList.remove('is-open');
                        megaTrigger.setAttribute('aria-expanded', 'false');
                    }}
                }});
            }}
        }})();
    </script>
</body>
</html>"""


def update_legacy_post(file_path, taxonomy, visible_categories):
    """
    Updates legacy post file (e.g. blog/9th-month-nutrition-guide.html) with the
    new header mega-menu, footer, and blog-redesign.css WITHOUT changing its
    existing body, meta tags, or reviewer line.
    """
    if not os.path.exists(file_path):
        return

    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Ensure blog-redesign.css is included (root-relative so trailing-slash index.html works)
    if "css/blog-redesign.css" not in content:
        content = content.replace('</head>', '    <link rel="stylesheet" href="/css/blog-redesign.css">\n</head>')

    # Replace <header>...</header> with new header
    header_html = build_header_html("blog", taxonomy, visible_categories)
    content = re.sub(r'<header>.*?</header>', header_html, content, flags=re.DOTALL)

    # Replace <footer>...</footer> with new footer
    footer_html = build_footer_html(visible_categories)
    content = re.sub(r'<footer>.*?</footer>', footer_html, content, flags=re.DOTALL)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

def update_standalone_page_nav(file_path, active_tab, taxonomy, visible_categories):
    """
    Updates header and footer on standalone root pages like index.html, features.html, etc.
    """
    if not os.path.exists(file_path):
        return

    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Ensure blog-redesign.css is included (root-relative so trailing-slash index.html works)
    if "css/blog-redesign.css" not in content:
        content = content.replace('</head>', '    <link rel="stylesheet" href="/css/blog-redesign.css">\n</head>')

    header_html = build_header_html(active_tab, taxonomy, visible_categories)
    content = re.sub(r'[ \t]*<header>.*?</header>', header_html, content, flags=re.DOTALL)

    footer_html = build_footer_html(visible_categories)
    content = re.sub(r'[ \t]*<footer>.*?</footer>', footer_html, content, flags=re.DOTALL)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

def write_dual_file(path_single, path_index, html_content):
    """
    Writes both blog/<slug>.html and blog/<slug>/index.html for universal routing.
    """
    os.makedirs(os.path.dirname(path_single), exist_ok=True)
    with open(path_single, "w", encoding="utf-8") as f:
        f.write(html_content)

    os.makedirs(os.path.dirname(path_index), exist_ok=True)
    with open(path_index, "w", encoding="utf-8") as f:
        f.write(html_content)

SITEMAP_SKIP_DIRS = {
    ".git", ".github", "css", "demos", "images", "js", "sitemaps",
    "node_modules", ".well-known", "__pycache__",
}
SITEMAP_EXCLUDED_ROUTES = {"/404", "/blog-post", "/demos/pcos-quiz"}
SITEMAP_GOOGLE_VERIFY_RE = re.compile(r"^/google[0-9a-f]+$", re.I)
SITEMAP_MAX_URLS_PER_FILE = 45000

CORE_PAGE_DEFAULTS = [
    ("/", "weekly", "1.0"),
    ("/tools", "weekly", "0.9"),
    ("/tools/period-calculator", "monthly", "0.9"),
    ("/tools/ovulation-calculator", "monthly", "0.9"),
    ("/tools/safe-period-calculator", "monthly", "0.9"),
    ("/tools/implantation-calculator", "monthly", "0.9"),
    ("/tools/pregnancy-due-date-calculator", "monthly", "0.9"),
    ("/tools/ivf-due-date-calculator", "monthly", "0.9"),
    ("/tools/pregnancy-weeks-to-months-calculator", "monthly", "0.9"),
    ("/tools/kick-tracker", "monthly", "0.9"),
    ("/tools/contraction-timer", "monthly", "0.9"),
    ("/tools/pcos-quiz", "monthly", "0.9"),
    ("/features", "monthly", "0.8"),
    ("/how-it-works", "monthly", "0.8"),
    ("/resources", "weekly", "0.8"),
    ("/guides", "monthly", "0.8"),
    ("/privacy-policy", "yearly", "0.3"),
    ("/terms-of-service", "yearly", "0.3"),
]

GUIDE_PAGE_DEFAULTS = [
    ("/irregular-periods-pcos-india", "monthly", "0.8"),
    ("/free-period-tracker", "monthly", "0.8"),
    ("/free-kick-tracker", "monthly", "0.8"),
    ("/labour-prep-guide", "monthly", "0.8"),
    ("/postpartum-recovery-guide", "monthly", "0.8"),
    ("/pre-labour-prep-guide", "monthly", "0.7"),
    ("/during-labour-guide", "monthly", "0.7"),
    ("/epidural-guide", "monthly", "0.7"),
    ("/caesarean-guide", "monthly", "0.7"),
    ("/post-delivery-guide", "monthly", "0.7"),
    ("/partner-support-guide", "monthly", "0.7"),
    ("/family-support-guide", "monthly", "0.7"),
    ("/pregnancy-beauty-salon-guide", "monthly", "0.8"),
    ("/reduced-fetal-movement-when-to-worry", "monthly", "0.8"),
    ("/safe-period-method-pregnancy", "monthly", "0.8"),
]

LEGACY_BLOG_POST_SLUGS = [
    "9th-month-nutrition-guide",
    "first-trimester-diet-guide",
    "nausea-friendly-diet",
    "pregnancy-101",
    "pregnancy-exercises",
    "leaking-vs-labour",
]


def _extract_tag_attr(tag_html, attr_name):
    match = re.search(rf'\b{attr_name}\s*=\s*(["\'])(.*?)\1', tag_html, re.I | re.S)
    return match.group(2).strip() if match else None


def extract_html_route_metadata(filepath):
    """Inspect an HTML file to determine indexability, canonical URL, and sitemap bucket."""
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        html = f.read()

    is_noindex = False
    is_refresh = False
    og_type = ""
    canonical = None

    for meta_tag in re.findall(r"<meta\b[^>]*>", html, re.I):
        name = (_extract_tag_attr(meta_tag, "name") or "").lower()
        prop = (_extract_tag_attr(meta_tag, "property") or "").lower()
        http_equiv = (_extract_tag_attr(meta_tag, "http-equiv") or "").lower()
        content = (_extract_tag_attr(meta_tag, "content") or "").strip()

        if name == "robots" and "noindex" in content.lower():
            is_noindex = True
        if http_equiv == "refresh":
            is_refresh = True
        if prop == "og:type":
            og_type = content.lower()

    for link_tag in re.findall(r"<link\b[^>]*>", html, re.I):
        rel = (_extract_tag_attr(link_tag, "rel") or "").lower()
        if "canonical" in rel.split():
            canonical = _extract_tag_attr(link_tag, "href")
            break

    has_article_schema = bool(
        re.search(r'"@type"\s*:\s*"(MedicalWebPage|Article|BlogPosting)"', html)
    )
    has_page_skeleton = bool(re.search(r"<title\b", html, re.I) and re.search(r"<body\b", html, re.I))

    return {
        "is_noindex": is_noindex,
        "is_refresh": is_refresh,
        "canonical": canonical,
        "og_type": og_type,
        "has_article_schema": has_article_schema,
        "has_page_skeleton": has_page_skeleton,
    }


def get_git_lastmod_map(workspace_dir, today):
    """Return a {rel_posix_path: YYYY-MM-DD} map using git history + local uncommitted changes."""
    lastmod_map = {}
    try:
        log_out = subprocess.check_output(
            ["git", "log", "--name-only", "--format=COMMIT_DATE:%cs"],
            cwd=workspace_dir,
            text=True,
            stderr=subprocess.DEVNULL,
        )
        current_date = None
        for line in log_out.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("COMMIT_DATE:"):
                current_date = line.split(":", 1)[1].strip()
            elif current_date and line not in lastmod_map:
                lastmod_map[line] = current_date

        status_out = subprocess.check_output(
            ["git", "status", "--porcelain"],
            cwd=workspace_dir,
            text=True,
            stderr=subprocess.DEVNULL,
        )
        for line in status_out.splitlines():
            if len(line) < 4:
                continue
            rel = line[3:].strip()
            if " -> " in rel:
                rel = rel.split(" -> ", 1)[1].strip()
            rel = rel.strip('"')
            if rel:
                lastmod_map[rel] = today
    except Exception:
        pass
    return lastmod_map


def route_to_lastmod(route, backing_files, lastmod_map, today):
    """Resolve the most recent YYYY-MM-DD lastmod date for a clean site route."""
    candidates = list(backing_files or [])
    if not candidates:
        clean = route.strip("/")
        if not clean:
            candidates = ["index.html"]
        else:
            candidates = [f"{clean}.html", f"{clean}/index.html"]

    dates = [lastmod_map[c] for c in candidates if c in lastmod_map]
    return max(dates) if dates else today


def discover_indexable_html_routes(workspace_dir):
    """
    Auto-discover all indexable HTML routes on disk and classify them into
    'pages', 'guides', or 'articles' so any newly published page/guide/article
    is automatically picked up into the right sitemap.
    """
    route_files = {}
    for root_dir, dirs, files in os.walk(workspace_dir):
        dirs[:] = sorted(d for d in dirs if d not in SITEMAP_SKIP_DIRS and not d.startswith("."))
        for fname in sorted(files):
            if not fname.endswith(".html"):
                continue
            full_path = os.path.join(root_dir, fname)
            rel_path = os.path.relpath(full_path, workspace_dir).replace(os.sep, "/")
            if rel_path == "index.html":
                route = "/"
            elif fname == "index.html":
                route = "/" + os.path.dirname(rel_path)
            else:
                route = "/" + rel_path[:-5]
            route_files.setdefault(route, []).append(rel_path)

    discovered = {"pages": {}, "guides": {}, "articles": {}}
    guide_default_paths = {p for p, _, _ in GUIDE_PAGE_DEFAULTS}
    core_default_paths = {p for p, _, _ in CORE_PAGE_DEFAULTS}

    for route, rel_paths in sorted(route_files.items()):
        if route in SITEMAP_EXCLUDED_ROUTES:
            continue
        if SITEMAP_GOOGLE_VERIFY_RE.match(route):
            continue
        if route == "/blog/page" or route.startswith("/blog/page/"):
            continue

        # Prefer standalone <slug>.html over <slug>/index.html when reading metadata
        primary_rel = sorted(rel_paths, key=lambda p: (p.endswith("/index.html"), p))[0]
        meta = extract_html_route_metadata(os.path.join(workspace_dir, primary_rel))

        if meta["is_noindex"] or meta["is_refresh"]:
            continue

        expected_canonical = f"{SITE_URL}{'' if route == '/' else route}".rstrip("/")
        canonical = meta["canonical"].rstrip("/") if meta["canonical"] else None

        if canonical is not None:
            if canonical != expected_canonical:
                # Orphaned duplicate or alternate URL whose canonical points elsewhere
                continue
        else:
            # Under /blog/, require self-canonical so stray fragments/duplicates stay out;
            # outside /blog/, allow valid full HTML documents even if canonical was omitted.
            if route.startswith("/blog/") or not meta["has_page_skeleton"]:
                continue

        if route == "/blog" or route.startswith("/blog/"):
            bucket = "articles"
        elif route == "/tools" or route.startswith("/tools/") or route in core_default_paths:
            bucket = "pages"
        elif route in guide_default_paths or route.strip("/") in GUIDE_SLUGS:
            bucket = "guides"
        else:
            # All newly published non-blog pages, tools, quizzes & features go into sitemaps/pages-1.xml
            bucket = "pages"

        discovered[bucket][route] = rel_paths

    return discovered


def build_sitemap_xml(urls):
    """Build a readable, indented urlset XML string from (path, lastmod, freq, priority) tuples."""
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path, lastmod, freq, prio in urls:
        lines.append('  <url>')
        lines.append(f'    <loc>{SITE_URL}{path}</loc>')
        lines.append(f'    <lastmod>{lastmod}</lastmod>')
        lines.append(f'    <changefreq>{freq}</changefreq>')
        lines.append(f'    <priority>{prio}</priority>')
        lines.append('  </url>')
    lines.append('</urlset>')
    return "\n".join(lines) + "\n"


def build_sitemap_index_xml(sitemap_entries):
    """Build a readable, indented sitemapindex XML string from (path, lastmod) tuples."""
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path, lastmod in sitemap_entries:
        lines.append('  <sitemap>')
        lines.append(f'    <loc>{SITE_URL}{path}</loc>')
        lines.append(f'    <lastmod>{lastmod}</lastmod>')
        lines.append('  </sitemap>')
    lines.append('</sitemapindex>')
    return "\n".join(lines) + "\n"


def update_sitemap(visible_categories, taxonomy, posts):
    today = datetime.now().strftime("%Y-%m-%d")
    sitemaps_dir = os.path.join(WORKSPACE_DIR, "sitemaps")
    os.makedirs(sitemaps_dir, exist_ok=True)

    # Remove legacy redundant root sitemaps if present
    for legacy_sm in ("sitemap-pages.xml", "sitemap-blog.xml"):
        legacy_path = os.path.join(WORKSPACE_DIR, legacy_sm)
        if os.path.exists(legacy_path):
            os.remove(legacy_path)

    lastmod_map = get_git_lastmod_map(WORKSPACE_DIR, today)
    discovered = discover_indexable_html_routes(WORKSPACE_DIR)
    all_backing_files = {}
    for bucket_map in discovered.values():
        all_backing_files.update(bucket_map)

    seen_paths = set()

    def dedupe_with_lastmod(entries):
        unique = []
        for path, freq, prio in entries:
            if path in seen_paths:
                continue
            seen_paths.add(path)
            lm = route_to_lastmod(path, all_backing_files.get(path), lastmod_map, today)
            unique.append((path, lm, freq, prio))
        return unique

    # -----------------------------------------------------------------------
    # 1. sitemaps/pages-1.xml — core landing & legal pages + any newly published root pages
    # -----------------------------------------------------------------------
    raw_page_urls = []
    for path, freq, prio in CORE_PAGE_DEFAULTS:
        if path in discovered["pages"]:
            raw_page_urls.append((path, freq, prio))
    for path in sorted(discovered["pages"]):
        if path not in {p for p, _, _ in raw_page_urls}:
            default_prio = "0.9" if path.startswith("/tools/") else "0.8"
            raw_page_urls.append((path, "monthly", default_prio))
    page_urls = dedupe_with_lastmod(raw_page_urls)

    # -----------------------------------------------------------------------
    # 2. sitemaps/guides-1.xml — standalone root-level guides & tools + newly published guides
    # -----------------------------------------------------------------------
    raw_guide_urls = []
    for path, freq, prio in GUIDE_PAGE_DEFAULTS:
        if path in discovered["guides"]:
            raw_guide_urls.append((path, freq, prio))
    for path in sorted(discovered["guides"]):
        if path not in {p for p, _, _ in raw_guide_urls}:
            raw_guide_urls.append((path, "monthly", "0.8"))
    guide_urls = dedupe_with_lastmod(raw_guide_urls)

    # -----------------------------------------------------------------------
    # 3. sitemaps/articles-1.xml — everything under /blog (hub, categories, subcategories,
    #    all blogs.json posts, legacy posts, and any newly published standalone /blog/* HTML)
    # -----------------------------------------------------------------------
    raw_article_urls = [("/blog", "weekly", "0.9")]

    for c in visible_categories:
        raw_article_urls.append((f"/blog/{c['slug']}", "weekly", "0.8"))
        for s in c.get("subcategories", []):
            sub_posts = [p for p in posts if p["category"] == c["slug"] and p.get("subcategory") == s["slug"]]
            if sub_posts:
                raw_article_urls.append((f"/blog/{c['slug']}/{s['slug']}", "weekly", "0.7"))

    for p in posts:
        raw_article_urls.append((get_post_url(p), "monthly", "0.8"))

    post_ids = {p["id"] for p in posts}
    for lp in LEGACY_BLOG_POST_SLUGS:
        lp_route = f"/blog/{lp}"
        if lp not in post_ids and lp_route in discovered["articles"]:
            raw_article_urls.append((lp_route, "monthly", "0.6"))

    # Auto-include any newly published standalone /blog/* HTML article not in blogs.json
    known_article_paths = {p for p, _, _ in raw_article_urls}
    for path in sorted(discovered["articles"]):
        if path not in known_article_paths:
            raw_article_urls.append((path, "monthly", "0.8"))

    article_urls = dedupe_with_lastmod(raw_article_urls)

    # -----------------------------------------------------------------------
    # Write sharded child sitemaps under sitemaps/ and clean up stale shards
    # -----------------------------------------------------------------------
    child_sitemap_entries = []
    written_filenames = set()

    def write_sharded(prefix, urls):
        if not urls:
            return
        total_shards = max(1, math.ceil(len(urls) / SITEMAP_MAX_URLS_PER_FILE))
        for idx in range(total_shards):
            chunk = urls[idx * SITEMAP_MAX_URLS_PER_FILE:(idx + 1) * SITEMAP_MAX_URLS_PER_FILE]
            fname = f"{prefix}-{idx + 1}.xml"
            fpath = os.path.join(sitemaps_dir, fname)
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(build_sitemap_xml(chunk))
            written_filenames.add(fname)
            shard_lastmod = max(entry[1] for entry in chunk)
            child_sitemap_entries.append((f"/sitemaps/{fname}", shard_lastmod))
            print(f"Written sitemaps/{fname} with {len(chunk)} URLs.")

    write_sharded("pages", page_urls)
    write_sharded("guides", guide_urls)
    write_sharded("articles", article_urls)

    for existing_file in os.listdir(sitemaps_dir):
        if existing_file.endswith(".xml") and existing_file not in written_filenames:
            os.remove(os.path.join(sitemaps_dir, existing_file))

    # -----------------------------------------------------------------------
    # sitemap.xml — sitemap index referencing non-overlapping child sitemaps
    # -----------------------------------------------------------------------
    index_xml = build_sitemap_index_xml(child_sitemap_entries)
    with open(os.path.join(WORKSPACE_DIR, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(index_xml)
    print(
        f"Written sitemap.xml (index) referencing {len(child_sitemap_entries)} sitemaps "
        f"({len(seen_paths)} unique URLs total)."
    )

    return {
        "pages": len(page_urls),
        "guides": len(guide_urls),
        "articles": len(article_urls),
        "total": len(seen_paths),
        "children": [p for p, _ in child_sitemap_entries],
    }

def main():
    sitemaps_only = "--sitemaps-only" in sys.argv[1:]
    if sitemaps_only:
        print("Starting MiGynae Sitemap Synchronization...")
    else:
        print("Starting MiGynae Blog Static Build...")
    tax_path = os.path.join(WORKSPACE_DIR, "blog_taxonomy.json")
    blogs_path = os.path.join(WORKSPACE_DIR, "blogs.json")
    guides_meta_path = os.path.join(WORKSPACE_DIR, "guides_metadata.json")

    taxonomy = load_json(tax_path)
    posts = load_json(blogs_path)

    # Validate & Collision Protection
    categories_by_slug, subcategory_slugs = validate_and_check_collisions(taxonomy, posts)

    # Determine visible vs empty categories
    visible_categories = []
    empty_categories = []

    for c in taxonomy["categories"]:
        c_slug = c["slug"]
        c_posts = [p for p in posts if p["category"] == c_slug]
        if len(c_posts) > 0 or c.get("showWhenEmpty", False):
            visible_categories.append(c)
        else:
            empty_categories.append(c)

    if sitemaps_only:
        sitemap_counts = update_sitemap(visible_categories, taxonomy, posts)
        print(
            f"Sitemaps synced: sitemap.xml (index) -> sitemaps/pages-1.xml ({sitemap_counts['pages']} URLs) "
            f"+ sitemaps/guides-1.xml ({sitemap_counts['guides']} URLs) "
            f"+ sitemaps/articles-1.xml ({sitemap_counts['articles']} URLs) "
            f"= {sitemap_counts['total']} unique URLs"
        )
        return

    # Load guide metadata (custom styles + schemas extracted from original HTMLs)
    if os.path.exists(guides_meta_path):
        guides_meta = load_json(guides_meta_path)
        print(f"Loaded guides_metadata.json with {len(guides_meta)} guide entries.")
    else:
        guides_meta = {}
        print("WARNING: guides_metadata.json not found — guide pages will render without custom styles.")

    print(f"Visible categories ({len(visible_categories)}): {[c['slug'] for c in visible_categories]}")
    print(f"Empty categories ({len(empty_categories)}): {[c['slug'] for c in empty_categories]}")

    # 1. Render Blog Index
    blog_index_html = render_blog_index(taxonomy, visible_categories, posts, current_page=1)
    # Write to blog.html and blog/index.html
    with open(os.path.join(WORKSPACE_DIR, "blog.html"), "w", encoding="utf-8") as f:
        f.write(blog_index_html)
    with open(os.path.join(WORKSPACE_DIR, "blog", "index.html"), "w", encoding="utf-8") as f:
        f.write(blog_index_html)
    print("Rendered Blog Index: blog.html & blog/index.html")

    # If >12 posts, render page 2
    if len(posts) > POSTS_PER_PAGE:
        blog_p2_html = render_blog_index(taxonomy, visible_categories, posts, current_page=2)
        write_dual_file(
            os.path.join(WORKSPACE_DIR, "blog", "page", "2.html"),
            os.path.join(WORKSPACE_DIR, "blog", "page", "2", "index.html"),
            blog_p2_html
        )
        print("Rendered Blog Index page 2.")

    # 2. Render Categories & Subcategories
    for c in taxonomy["categories"]:
        c_slug = c["slug"]
        # Render top-level category page
        cat_html = render_category_page(c, taxonomy, visible_categories, posts)
        write_dual_file(
            os.path.join(WORKSPACE_DIR, "blog", f"{c_slug}.html"),
            os.path.join(WORKSPACE_DIR, "blog", c_slug, "index.html"),
            cat_html
        )

        # Render sub-categories
        for sub in c.get("subcategories", []):
            s_slug = sub["slug"]
            sub_html = render_category_page(c, taxonomy, visible_categories, posts, subcategory_filter=sub)
            write_dual_file(
                os.path.join(WORKSPACE_DIR, "blog", c_slug, f"{s_slug}.html"),
                os.path.join(WORKSPACE_DIR, "blog", c_slug, s_slug, "index.html"),
                sub_html
            )

    print(f"Rendered {len(taxonomy['categories'])} category pages and all subcategory pages.")

    # 3. Render Post Pages (guides use render_guide_page, articles use render_post_page)
    sub_map = {}
    for c in taxonomy["categories"]:
        for s in c.get("subcategories", []):
            sub_map[(c["slug"], s["slug"])] = s

    import shutil
    guide_count = 0
    article_count = 0
    static_count = 0
    rendered_post_ids = set()
    for p in posts:
        cat = categories_by_slug[p["category"]]
        sub = sub_map.get((p["category"], p.get("subcategory")))
        rendered_post_ids.add(p["id"])

        if p.get("format") == "static-html":
            # Preserve bespoke static HTML body, only sync sitewide header/footer & dual copy
            rel_path = p["urlPath"].lstrip("/") if p.get("urlPath") else f"blog/{p['id']}"
            single_path = os.path.join(WORKSPACE_DIR, f"{rel_path}.html")
            index_path = os.path.join(WORKSPACE_DIR, rel_path, "index.html")
            update_legacy_post(single_path, taxonomy, visible_categories)
            if os.path.exists(single_path):
                os.makedirs(os.path.dirname(index_path), exist_ok=True)
                shutil.copyfile(single_path, index_path)
            static_count += 1
            continue

        if p.get("format") == "guide" and p["id"] in GUIDE_SLUGS:
            # Migrated guide — use custom renderer
            post_html = render_guide_page(p, cat, sub, taxonomy, visible_categories, posts, guides_meta)
            guide_count += 1
        else:
            # Regular article
            post_html = render_post_page(p, cat, sub, taxonomy, visible_categories, posts)
            article_count += 1

        # If post specifies a custom urlPath (e.g. under category slug):
        if p.get("urlPath"):
            rel_path = p["urlPath"].lstrip("/")
            write_dual_file(
                os.path.join(WORKSPACE_DIR, f"{rel_path}.html"),
                os.path.join(WORKSPACE_DIR, rel_path, "index.html"),
                post_html
            )
        else:
            # Root blog level: /blog/<id>
            write_dual_file(
                os.path.join(WORKSPACE_DIR, "blog", f"{p['id']}.html"),
                os.path.join(WORKSPACE_DIR, "blog", p["id"], "index.html"),
                post_html
            )

    print(f"Rendered {guide_count} guide pages, {article_count} article pages, and synced {static_count} standalone static pages ({guide_count + article_count + static_count} total).")

    # 4. Update any remaining standalone legacy blog post pages not yet in blogs.json
    legacy_files = [
        f"{slug}.html" for slug in LEGACY_BLOG_POST_SLUGS
        if slug not in rendered_post_ids
    ]
    for lf in legacy_files:
        lp_path = os.path.join(WORKSPACE_DIR, "blog", lf)
        update_legacy_post(lp_path, taxonomy, visible_categories)
    if legacy_files:
        print(f"Updated {len(legacy_files)} remaining legacy posts with new navigation.")

    # 5. Update Standalone Core Pages (Header & Footer)
    core_pages = [
        ("index.html", "home"),
        ("features.html", "features"),
        ("how-it-works.html", "how-it-works"),
        ("resources.html", "resources"),
        ("guides.html", "guides"),
        ("privacy-policy.html", ""),
        ("privacy-policy-hindi.html", ""),
        ("terms-of-service.html", ""),
        ("tools.html", "tools"),
    ]
    for filename, active_tab in core_pages:
        update_standalone_page_nav(os.path.join(WORKSPACE_DIR, filename), active_tab, taxonomy, visible_categories)
    import shutil
    if os.path.exists(os.path.join(WORKSPACE_DIR, "guides")):
        shutil.copyfile(os.path.join(WORKSPACE_DIR, "guides.html"), os.path.join(WORKSPACE_DIR, "guides", "index.html"))
    if os.path.exists(os.path.join(WORKSPACE_DIR, "privacy-policy-hindi")):
        shutil.copyfile(os.path.join(WORKSPACE_DIR, "privacy-policy-hindi.html"), os.path.join(WORKSPACE_DIR, "privacy-policy-hindi", "index.html"))
    # Mirror /tools hub to /tools/index.html
    if os.path.exists(os.path.join(WORKSPACE_DIR, "tools.html")):
        os.makedirs(os.path.join(WORKSPACE_DIR, "tools"), exist_ok=True)
        shutil.copyfile(os.path.join(WORKSPACE_DIR, "tools.html"), os.path.join(WORKSPACE_DIR, "tools", "index.html"))
    # Sync header/footer and mirror all /tools/<slug>.html pages to /tools/<slug>/index.html
    tools_dir = os.path.join(WORKSPACE_DIR, "tools")
    if os.path.isdir(tools_dir):
        for fname in sorted(os.listdir(tools_dir)):
            if not fname.endswith(".html") or fname == "index.html":
                continue
            tool_slug = fname[:-5]
            tool_src = os.path.join(tools_dir, fname)
            update_standalone_page_nav(tool_src, "tools", taxonomy, visible_categories)
            os.makedirs(os.path.join(tools_dir, tool_slug), exist_ok=True)
            shutil.copyfile(tool_src, os.path.join(tools_dir, tool_slug, "index.html"))
    print("Updated core landing pages and /tools/* pages with new header mega-menu and footer topics.")

    # 6. Generate Redirect Stubs from redirects.json BEFORE updating sitemaps (so redirected stubs are noindex)
    redirects_path = os.path.join(WORKSPACE_DIR, "redirects.json")
    if os.path.exists(redirects_path):
        redirects = load_json(redirects_path)
        stub_template = """<!DOCTYPE html>
<html lang="en">
<head>
    <!-- Microsoft Clarity -->
    <script type="text/javascript">
        (function(c,l,a,r,i,t,y){{
            c[a]=c[a]||function(){{(c[a].q=c[a].q||[]).push(arguments)}};
            t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;
            y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);
        }})(window, document, "clarity", "script", "zqjxe5hnwn");
    </script>
    <meta charset="UTF-8">
    <title>Redirecting...</title>
    <link rel="canonical" href="{new_url}">
    <meta http-equiv="refresh" content="0; url={new_path}">
    <meta name="robots" content="noindex">
    <script>
        (function() {{
            window.location.replace("{new_path}" + (window.location.search || "") + (window.location.hash || ""));
        }})();
    </script>
</head>
<body>
    <p>Redirecting to <a href="{new_path}">{new_path}</a>...</p>
</body>
</html>"""
        for old_path, new_path in redirects.items():
            rel_old = old_path.strip("/")
            if not rel_old:
                continue
            if rel_old.startswith("blog/"):
                slug = rel_old[5:].strip("/")
                path_single = os.path.join(WORKSPACE_DIR, "blog", f"{slug}.html")
                path_index = os.path.join(WORKSPACE_DIR, "blog", slug, "index.html")
            else:
                path_single = os.path.join(WORKSPACE_DIR, f"{rel_old}.html")
                path_index = os.path.join(WORKSPACE_DIR, rel_old, "index.html")
            stub_content = stub_template.format(new_url=f"{SITE_URL}{new_path}", new_path=new_path)
            write_dual_file(path_single, path_index, stub_content)
        print(f"Generated {len(redirects)} redirect stubs from redirects.json.")

    # 7. Update Sitemaps (sitemap.xml index -> sitemaps/pages-1.xml, guides-1.xml, articles-1.xml)
    sitemap_counts = update_sitemap(visible_categories, taxonomy, posts)

    # 8. Post-build Integrity Guard: prevent CSR Soft 404 or dual-route drift regressions
    for p in posts:
        rel_path = p["urlPath"].lstrip("/") if p.get("urlPath") else f"blog/{p['id']}"
        single_path = os.path.join(WORKSPACE_DIR, f"{rel_path}.html")
        index_path = os.path.join(WORKSPACE_DIR, rel_path, "index.html")
        if not (os.path.isfile(single_path) and os.path.isfile(index_path)):
            raise RuntimeError(f"BUILD INTEGRITY ERROR: Missing dual route for /{rel_path}")
        with open(single_path, "r", encoding="utf-8") as f1, open(index_path, "r", encoding="utf-8") as f2:
            c1, c2 = f1.read(), f2.read()
        if c1 != c2:
            raise RuntimeError(f"BUILD INTEGRITY ERROR: Dual-route mismatch between {single_path} and {index_path}")
        if "Blog post not found" in c1 or "Unable to load blog post" in c1 or "fetch('/blogs.json')" in c1:
            raise RuntimeError(f"BUILD INTEGRITY ERROR: Broken CSR Soft-404 template detected in {single_path}")

    print("\nMiGynae Blog Static Build Complete Successfully!")
    print(f"  Posts rendered: {len(posts)} ({guide_count} guides + {article_count} articles + {static_count} standalone static)")
    print(f"  Categories rendered: {len(taxonomy['categories'])} ({len(visible_categories)} visible, {len(empty_categories)} empty/hidden)")
    print(
        f"  Sitemaps: sitemap.xml (index) -> sitemaps/pages-1.xml ({sitemap_counts['pages']} URLs) "
        f"+ sitemaps/guides-1.xml ({sitemap_counts['guides']} URLs) "
        f"+ sitemaps/articles-1.xml ({sitemap_counts['articles']} URLs) "
        f"= {sitemap_counts['total']} unique URLs"
    )

if __name__ == "__main__":
    main()
