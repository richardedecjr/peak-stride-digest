#!/usr/bin/env python3
"""
Peak Stride Advisors — Daily Intelligence Digest
Run this script daily to receive a curated briefing by email.
"""

import os
import requests
import feedparser
from datetime import datetime, timedelta
import anthropic

# ============================================================
# CONFIGURATION — fill in your keys and credentials below
# ============================================================

NEWSAPI_KEY        = os.environ["NEWSAPI_KEY"]
ANTHROPIC_API_KEY  = os.environ["ANTHROPIC_API_KEY"]
SERPAPI_KEY        = os.environ["SERPAPI_KEY"]
SENDGRID_API_KEY   = os.environ["SENDGRID_API_KEY"]
EMAIL_FROM         = "richdec@peakstrideadvisors.com"
EMAIL_TO           = "richdec@peakstrideadvisors.com"

# Your universe of companies and keywords
CLIENTS    = ["ezCater", "Frontrunner Bus Group", "Gusto", "Affinity Solutions"]
PROSPECTS  = ["Anthropic", "Okta", "Cencora", "Impel", "Rippling", "Convera", "Sonos"]
COMPETITORS = ["McKinsey", "McCrystal Group", "TheExCo Group", "Trium Group",
               "Vega Factor", "Korn Ferry"]
INDUSTRY_KEYWORDS = [
    "leadership coaching",
    "organizational culture",
    "high performing teams",
    "executive development",
    "C-suite leadership",
]

# Optional: paste your Google Alerts RSS URLs here after setting them up.
# Go to google.com/alerts → search for a company → click the RSS icon → copy the URL.
# Great for Glassdoor: search "ezCater site:glassdoor.com" and create an alert.
GOOGLE_ALERTS_RSS = {
    "ezCater Glassdoor":           "https://www.google.com/alerts/feeds/07153503718449271828/16803753425441869025",
    "Gusto Glassdoor":             "https://www.google.com/alerts/feeds/07153503718449271828/4470114650217409998",
    "Okta Glassdoor":              "https://www.google.com/alerts/feeds/07153503718449271828/7794851105529226718",
    "Affinity Solutions Glassdoor":"https://www.google.com/alerts/feeds/07153503718449271828/9761360966897025950",
    "Frontrunner Bus Group Glassdoor":"https://www.google.com/alerts/feeds/07153503718449271828/9525247996840330552",
    "Sonos Glassdoor":             "https://www.google.com/alerts/feeds/07153503718449271828/12786693297768095757",
}

# ============================================================
# FETCH: NewsAPI
# ============================================================

def fetch_news(query, days_back=1, page_size=5):
    from_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")
    try:
        r = requests.get(
            "https://newsapi.org/v2/everything",
            params={
                "q": query,
                "from": from_date,
                "sortBy": "relevancy",
                "pageSize": page_size,
                "language": "en",
                "apiKey": NEWSAPI_KEY,
            },
            timeout=10,
        )
        return r.json().get("articles", [])
    except Exception as e:
        print(f"  NewsAPI error ({query}): {e}")
        return []

# ============================================================
# FETCH: Google Alerts RSS
# ============================================================

def fetch_rss(label, url):
    try:
        feed = feedparser.parse(url)
        articles = []
        for entry in feed.entries[:5]:
            articles.append({
                "title": entry.get("title", ""),
                "description": entry.get("summary", ""),
                "url": entry.get("link", ""),
                "publishedAt": entry.get("published", ""),
                "source": {"name": feed.feed.get("title", label)},
                "_label": label,
            })
        return articles
    except Exception as e:
        print(f"  RSS error ({label}): {e}")
        return []

# ============================================================
# FETCH: Indeed RSS job postings
# ============================================================

INDEED_JOB_SEARCHES = [
    ("CHRO / Chief People Officer",      "CHRO+OR+%22Chief+People+Officer%22+OR+%22Chief+Human+Resources+Officer%22"),
    ("VP of People",                     "%22VP+of+People%22+OR+%22VP+People%22"),
    ("Head of L&D / OD",                 "%22Head+of+Learning%22+OR+%22Learning+and+Development+Director%22+OR+%22Organizational+Development%22"),
    ("Director of Culture",              "%22Head+of+Culture%22+OR+%22Director+of+Culture%22+OR+%22Culture+Manager%22"),
    ("Leadership / Executive Dev",       "%22Leadership+Development%22+OR+%22Executive+Development%22+OR+%22Executive+Coach%22"),
    ("Performance / Org Effectiveness",  "%22Performance+Coaching%22+OR+%22Organizational+Effectiveness%22+OR+%22Organizational+Excellence%22"),
]

def fetch_indeed_jobs():
    jobs = []
    for label, query in INDEED_JOB_SEARCHES:
        url = f"https://www.indeed.com/rss?q={query}&sort=date&fromage=3"
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:5]:
                title = entry.get("title", "")
                company = ""
                # Indeed titles are usually "Job Title - Company Name - Location"
                parts = title.split(" - ")
                if len(parts) >= 2:
                    company = parts[1].strip()
                jobs.append({
                    "title": title,
                    "description": entry.get("summary", "")[:300],
                    "url": entry.get("link", ""),
                    "publishedAt": entry.get("published", ""),
                    "source": {"name": "Indeed"},
                    "_label": label,
                    "_company": company,
                })
        except Exception as e:
            print(f"  Indeed RSS error ({label}): {e}")
    return jobs

# ============================================================
# FETCH: SerpAPI Google Jobs (LinkedIn, Indeed, Glassdoor, etc.)
# ============================================================

SERPAPI_JOB_SEARCHES = [
    "CHRO OR Chief People Officer OR Chief Human Resources Officer",
    "VP of People OR VP People",
    "Head of Learning and Development OR Director of Organizational Development",
    "Head of Culture OR Director of Culture",
    "Leadership Development Director OR Executive Development",
    "Performance Coaching OR Organizational Effectiveness",
]

def fetch_serpapi_jobs():
    jobs = []
    for query in SERPAPI_JOB_SEARCHES:
        try:
            r = requests.get(
                "https://serpapi.com/search",
                params={
                    "engine": "google_jobs",
                    "q": query,
                    "chips": "date_posted:today",
                    "api_key": SERPAPI_KEY,
                },
                timeout=15,
            )
            results = r.json().get("jobs_results", [])
            for job in results[:5]:
                jobs.append({
                    "title": f"{job.get('title', '')} - {job.get('company_name', '')} - {job.get('location', '')}",
                    "description": job.get("description", "")[:300],
                    "url": job.get("share_link", ""),
                    "publishedAt": "",
                    "source": {"name": "Google Jobs (LinkedIn/Indeed/Glassdoor)"},
                    "_label": query,
                    "_company": job.get("company_name", ""),
                })
        except Exception as e:
            print(f"  SerpAPI error ({query}): {e}")
    return jobs

# ============================================================
# COLLECT ALL DATA
# ============================================================

def collect():
    data = {
        "client_news":      [],
        "prospect_news":    [],
        "executive_moves":  [],
        "glassdoor":        [],
        "buying_signals":   [],
        "job_postings":     [],
        "competitor_news":  [],
        "industry_content": [],
    }

    print("→ Client news")
    for co in CLIENTS:
        arts = fetch_news(f'"{co}"')
        for a in arts:
            a["_company"] = co
        data["client_news"] += arts

    print("→ Prospect news")
    for co in PROSPECTS:
        arts = fetch_news(f'"{co}"')
        for a in arts:
            a["_company"] = co
        data["prospect_news"] += arts

    print("→ Executive moves")
    all_companies = CLIENTS + PROSPECTS
    for co in all_companies:
        arts = fetch_news(
            f'"{co}" (CEO OR CHRO OR "Chief People Officer" OR "VP People") '
            f'(appointed OR hired OR named OR joins)',
            days_back=3,
        )
        for a in arts:
            a["_company"] = co
        data["executive_moves"] += arts

    print("→ Competitor activity")
    for co in COMPETITORS:
        arts = fetch_news(f'"{co}" (leadership OR consulting OR advisory OR culture)', days_back=3)
        for a in arts:
            a["_company"] = co
        data["competitor_news"] += arts

    print("→ Industry content")
    for kw in INDUSTRY_KEYWORDS:
        arts = fetch_news(kw, days_back=3, page_size=3)
        data["industry_content"] += arts

    print("→ Buying signals")
    buying_queries = [
        # People actively seeking services
        '"looking for" ("leadership coach" OR "executive coach" OR "culture consultant")',
        '"need help with" ("organizational culture" OR "team performance" OR "leadership development")',
        '"hiring" ("leadership development" OR "executive coaching") (consultant OR advisor)',
        # Job postings: L&D / OD / Culture roles
        'job posting ("Head of Learning" OR "Learning and Development Manager" OR "Organizational Development")',
        'hiring ("culture manager" OR "Head of Culture" OR "Director of Culture")',
        # Job postings: CHRO / CPO roles
        'hiring (CHRO OR "Chief People Officer" OR "Chief Human Resources Officer")',
        '"VP of People" OR "VP People" job OR hiring OR opening',
        # Job postings: executive/leadership development
        'hiring ("executive development" OR "leadership development" OR "performance coaching")',
        'job ("executive coach" OR "leadership coach" OR "organizational effectiveness")',
    ]
    for q in buying_queries:
        data["buying_signals"] += fetch_news(q, days_back=3, page_size=3)

    print("→ Job postings (Indeed RSS)")
    data["job_postings"] = fetch_indeed_jobs()

    print("→ Job postings (SerpAPI — LinkedIn/Indeed/Glassdoor)")
    data["job_postings"] += fetch_serpapi_jobs()

    print("→ Google Alerts / Glassdoor RSS")
    for label, url in GOOGLE_ALERTS_RSS.items():
        data["glassdoor"] += fetch_rss(label, url)

    return data

# ============================================================
# SUMMARIZE WITH CLAUDE
# ============================================================

def articles_to_text(articles, section_label, max_items=10):
    if not articles:
        return f"[No {section_label} found today]\n"
    lines = [f"=== {section_label} ==="]
    seen = set()
    count = 0
    for a in articles:
        if count >= max_items:
            break
        url = a.get("url", "")
        if url in seen:
            continue
        seen.add(url)
        company = a.get("_company") or a.get("_label", "")
        title = a.get("title", "")
        source = a.get("source", {}).get("name", "")
        desc = (a.get("description") or "")[:250]
        lines.append(f"• [{company}] {title} ({source})")
        if desc:
            lines.append(f"  {desc}")
        lines.append(f"  {url}")
        count += 1
    return "\n".join(lines) + "\n\n"

def summarize(data):
    raw = "".join([
        articles_to_text(data["client_news"],      "CLIENT NEWS"),
        articles_to_text(data["prospect_news"],    "PROSPECT NEWS"),
        articles_to_text(data["executive_moves"],  "EXECUTIVE MOVES"),
        articles_to_text(data["glassdoor"],        "GLASSDOOR / CULTURE SIGNALS"),
        articles_to_text(data["buying_signals"],   "BUYING SIGNALS"),
        articles_to_text(data["job_postings"],     "JOB POSTINGS (BUYING SIGNALS)", max_items=15),
        articles_to_text(data["competitor_news"],  "COMPETITOR ACTIVITY"),
        articles_to_text(data["industry_content"], "INDUSTRY CONTENT"),
    ])

    prompt = f"""You are a strategic intelligence analyst for Peak Stride Advisors, a leadership and organizational culture consulting firm.

The owner is Rich Dec. His focus: C-suite clients, companies under 5,000 employees, industry-agnostic.
Services: leadership coaching, executive development, organizational culture, high-performing teams.

Clients: {', '.join(CLIENTS)}
Prospects: {', '.join(PROSPECTS)}
Competitors: {', '.join(COMPETITORS)}

Below is today's raw intelligence sweep. Produce a daily digest email with these sections:

1. **Client News** — summarize meaningful updates; flag anything that's a risk or relationship opportunity
2. **Prospect News** — highlight anything that signals readiness, pain, or an opening for Rich
3. **Executive Moves** — flag any new leader appointments at clients or prospects (these are prime outreach moments)
4. **Glassdoor / Culture Signals** — note any culture red flags at client or prospect companies
5. **Buying Signals** — identify the most promising leads from people/orgs actively seeking services
6. **Job Postings to Act On** — review the job postings section. For each posting, name the company, the role they're hiring for, and why it's an outreach opportunity for Rich. A company hiring a CHRO, Head of L&D, Director of Culture, or leadership development role is actively investing in this space — Rich should reach out. Flag the top 3-5 most actionable postings with a suggested outreach angle.
7. **Competitor Activity** — note any interesting moves, new offerings, or positioning from competitors
8. **Industry Content** — pick the 2-3 most valuable articles Rich should read today, with a one-line reason why
9. **Pipeline Ideas** — 3-5 specific, actionable recommendations for Rich today. Be concrete: name the company, the person (if known), and the reason to reach out now.

Skip noise. Rich is a busy executive — be direct, specific, and scannable.

---
{raw}
---

Format as clean HTML for email. Use <h2> for section headers, <ul><li> for bullets, <strong> for company/person names, <a href="..."> for article links. Avoid fluff. Start directly with the first section."""

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text

# ============================================================
# SEND EMAIL VIA SENDGRID
# ============================================================

def send_email(html_body):
    today = datetime.now().strftime("%B %d, %Y")
    subject = f"Peak Stride Daily Digest — {today}"

    response = requests.post(
        "https://api.sendgrid.com/v3/mail/send",
        headers={
            "Authorization": f"Bearer {SENDGRID_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "personalizations": [{"to": [{"email": EMAIL_TO}]}],
            "from": {"email": EMAIL_FROM},
            "subject": subject,
            "content": [{"type": "text/html", "value": html_body}],
        },
        timeout=30,
    )

    if response.status_code == 202:
        print(f"✓ Email sent to {EMAIL_TO}")
    else:
        print(f"✗ SendGrid error {response.status_code}: {response.text}")

# ============================================================
# MAIN
# ============================================================

def main():
    print(f"\nPeak Stride Digest — {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
    data = collect()
    print("\n→ Summarizing with Claude...")
    html = summarize(data)
    print("→ Sending email...")
    send_email(html)
    print("\nDone.\n")

if __name__ == "__main__":
    main()
