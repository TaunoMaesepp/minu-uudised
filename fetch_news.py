import feedparser
import json
import os
import re
import time
import calendar
from datetime import datetime, timezone, timedelta
from google import genai

RSS_URLS = [
    "https://www.err.ee/rss",
    "https://sport.err.ee/rss",
    "https://kultuur.err.ee/rss",
    "https://novaator.err.ee/rss",
    "https://menu.err.ee/rss",
    "https://www.err.ee/rss/kategooria/valismaa",
    "https://www.err.ee/rss/kategooria/tartu",
    "https://www.postimees.ee/rss",
    "https://tartu.postimees.ee/rss",
    "https://tartu.ee/et/uudised/rss",
    "https://tartu.ee/rss",
    "https://feeds.feedburner.com/delfiuudised",
    "https://digi.geenius.ee/feed/",
    "https://arileht.delfi.ee/rss"
]

ESTONIA_CATEGORIES = [
    "Poliitika",
    "Majandus",
    "Teadus",
    "Kaitsetööstus",
    "Välismaailm",
    "Kultuur",
    "Sport",
    "Meelelahutus",
    "Varia"
]

TARTU_CATEGORIES = [
    "Poliitika",
    "Majandus",
    "Teadus",
    "Haridus",
    "Kultuur",
    "Sport",
    "Meelelahutus",
    "Varia",
    "Liiklus"
]

DAYS_LIMIT = 3

def is_within_days(dt, now, days=DAYS_LIMIT):
    return (now - dt) <= timedelta(days=days)

def parse_entry_date(entry, now):
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if parsed:
        ts = calendar.timegm(parsed)
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    return now

def extract_image(entry):
    if entry.get("media_content"):
        for m in entry["media_content"]:
            url = m.get("url", "")
            if url:
                return url
    if entry.get("media_thumbnail"):
        for m in entry["media_thumbnail"]:
            url = m.get("url", "")
            if url:
                return url
    if entry.get("enclosures"):
        for enc in entry["enclosures"]:
            if enc.get("type", "").startswith("image") and enc.get("href"):
                return enc["href"]
    for field in [entry.get("summary", ""), str(entry.get("content", ""))]:
        match = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', field)
        if match:
            return match.group(1)
    return ""

def load_existing_recent_articles(now):
    existing = []
    if not os.path.exists("news.json"):
        return existing
    try:
        with open("news.json", "r", encoding="utf-8") as f:
            data = json.load(f)
        regions = data.get("regions", {})
        for region_cats in regions.values():
            for items in region_cats.values():
                for item in items:
                    date_str = item.get("date", "")
                    if date_str:
                        try:
                            dt = datetime.strptime(date_str, "%d.%m.%Y %H:%M").replace(tzinfo=timezone.utc)
                            if is_within_days(dt, now):
                                existing.append(item)
                        except ValueError:
                            pass
    except Exception as e:
        print(f"Vana news.json lugemine ebaõnnestus: {e}")
    return existing

def get_raw_news(now):
    articles = []
    seen_links = set()

    for url in RSS_URLS:
        try:
            feed = feedparser.parse(url)
            source = feed.feed.get("title", url)
            if "tartu.ee" in url:
                source = "Tartu Linnavalitsus"
            for entry in feed.entries[:60]:
                link = entry.get("link", "").strip()
                if not link or link in seen_links:
                    continue
                pub_dt = parse_entry_date(entry, now)
                if not is_within_days(pub_dt, now):
                    continue
                seen_links.add(link)
                clean_summary = re.sub(r'<[^>]+>', '', entry.get("summary", ""))[:250].strip()
                articles.append({
                    "source": source,
                    "title": entry.get("title", ""),
                    "summary": clean_summary,
                    "link": link,
                    "date": pub_dt.strftime("%d.%m.%Y %H:%M"),
                    "image": extract_image(entry)
                })
        except Exception as e:
            print(f"Viga voo lugemisel {url}: {e}")

    for old_item in load_existing_recent_articles(now):
        link = old_item.get("link", "").strip()
        if link and link not in seen_links:
            seen_links.add(link)
            if "image" not in old_item:
                old_item["image"] = ""
            articles.append(old_item)

    return articles

def categorize_news(articles):
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    
    schema = {
        "Eesti uudised": {cat: [] for cat in ESTONIA_CATEGORIES},
        "Tartu uudised": {cat: [] for cat in TARTU_CATEGORIES}
    }
    schema["Eesti uudised"]["Poliitika"] = [{"title": "...", "summary": "...", "source": "...", "link": "...", "date": "04.12.2026 14:30", "image": "https://..."}]

    instructions = [
        f"Sorteeri allolevad viimase {DAYS_LIMIT} päeva uudised kahte rühma: 'Eesti uudised' ja 'Tartu uudised'.",
        f"Eesti uudised valdkonnad: {', '.join(ESTONIA_CATEGORIES)}.",
        f"Tartu uudised valdkonnad: {', '.join(TARTU_CATEGORIES)}.",
        "1. 'Eesti uudised' alla vali üleriigilised ja olulisemad päevauudised (kuni 25 uudist igasse valdkonda). 'Teadus' alla pane teadusuuringud, kosmos, tehnoloogia ja innovatsioon. 'Välismaailm' alla rahvusvahelised sündmused ja välispoliitika. 'Kultuur' alla teatri-, kirjandus-, kunsti-, muusika- ja filmivaldkonna sisulised uudised. 'Meelelahutus' alla seltskonna-, tele- ja elustiiliuudised (väldi labast klikimeediat).",
        "2. 'Tartu uudised' alla vali AINULT Tartu linna, Tartu maakonna (Elva, Kambja, Luunja, Nõo, Peipsiääre, Kastre vald) ja Tartuga otseselt seotud uudised, sh kõik olulised Tartu Linnavalitsuse teated (kuni 25 igasse valdkonda). 'Haridus' alla Tartu Ülikooli, Maaülikooli, koolide ja lasteaedade uudised. 'Liiklus' alla teetööd, ühistransport, liikluskorraldus ja liiklusõnnetused.",
        "3. Kui mõnes valdkonnas on vähem asjakohaseid uudiseid, pane ainult olemasolevad – ära lisa täitematerjali.",
        "4. Eemalda duplikaadid mõlema rühma sees, järjesta uudised uuemast vanemani ning säilita muutumatuna iga uudise algne 'date' ja 'image' väärtus. Kirjuta igale uudisele 1-2 lauseline selge kokkuvõte eesti keeles.",
        "5. Tagasta ainult puhas JSON-objekt (ilma markdowni märgenditeta) täpselt sellisel kujul: " + json.dumps(schema, ensure_ascii=False),
        "Uudised: " + json.dumps(articles, ensure_ascii=False)
    ]
    prompt = "\n".join(instructions)

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
            )
            text = response.text.strip()
            if text.startswith("```"):
                lines = text.splitlines()
                text = "\n".join(lines[1:-1]).strip()
            return json.loads(text)
        except Exception as e:
            if attempt < 2:
                print(f"Ajutine tõrge ({e}), proovin 10 sekundi pärast uuesti...")
                time.sleep(10)
            else:
                raise

if __name__ == "__main__":
    now_utc = datetime.now(timezone.utc)
    raw = get_raw_news(now_utc)
    categorized = categorize_news(raw)
    
    output = {
        "updated_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
        "regions": categorized
    }
    
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
