import feedparser
import json
import os
import re
import time
import calendar
import urllib.request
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

MODELS_TO_TRY = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite"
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

def fetch_og_image(url):
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; NewsAggregator/1.0)"}
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            html = resp.read(35000).decode("utf-8", errors="ignore")
        match = re.search(
            r'<meta[^>]+(?:property|name)=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
            html,
            re.IGNORECASE
        )
        if not match:
            match = re.search(
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']og:image["\']',
                html,
                re.IGNORECASE
            )
        if match:
            img_url = match.group(1).strip()
            if img_url.startswith("//"):
                img_url = "https:" + img_url
            return img_url
    except Exception:
        pass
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
            for entry in feed.entries[:50]:
                link = entry.get("link", "").strip()
                if not link or link in seen_links:
                    continue
                pub_dt = parse_entry_date(entry, now)
                if not is_within_days(pub_dt, now):
                    continue
                seen_links.add(link)
                clean_summary = re.sub(r'<[^>]+>', '', entry.get("summary", ""))[:220].strip()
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

    for idx, item in enumerate(articles):
        item["id"] = idx

    return articles

def categorize_news(articles):
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    lookup = {item["id"]: item for item in articles}

    compact_articles = [
        {
            "id": item["id"],
            "source": item["source"],
            "title": item["title"],
            "summary": item["summary"]
        }
        for item in articles[:250]
    ]

    schema = {
        "Eesti uudised": {cat: [] for cat in ESTONIA_CATEGORIES},
        "Tartu uudised": {cat: [] for cat in TARTU_CATEGORIES}
    }
    schema["Eesti uudised"]["Poliitika"] = [{"id": 0, "summary": "1-2 lauseline kokkuvõte"}]

    instructions = [
        f"Sorteeri allolevad viimase {DAYS_LIMIT} päeva uudised kahte rühma: 'Eesti uudised' ja 'Tartu uudised'.",
        f"Eesti uudised valdkonnad: {', '.join(ESTONIA_CATEGORIES)}.",
        f"Tartu uudised valdkonnad: {', '.join(TARTU_CATEGORIES)}.",
        "1. 'Eesti uudised' alla vali üleriigilised ja olulisemad päevauudised (kuni 15 uudist igasse valdkonda). 'Teadus' alla pane teadusuuringud, kosmos, tehnoloogia ja innovatsioon. 'Välismaailm' alla rahvusvahelised sündmused ja välispoliitika. 'Kultuur' alla teatri-, kirjandus-, kunsti-, muusika- ja filmivaldkonna sisulised uudised. 'Meelelahutus' alla seltskonna-, tele- ja elustiiliuudised (väldi labast klikimeediat).",
        "2. 'Tartu uudised' alla vali AINULT Tartu linna, Tartu maakonna (Elva, Kambja, Luunja, Nõo, Peipsiääre, Kastre vald) ja Tartuga otseselt seotud uudised, sh kõik olulised Tartu Linnavalitsuse teated (kuni 15 igasse valdkonda). 'Haridus' alla Tartu Ülikooli, Maaülikooli, koolide ja lasteaedade uudised. 'Liiklus' alla teetööd, ühistransport, liikluskorraldus ja liiklusõnnetused.",
        "3. Kui mõnes valdkonnas on vähem asjakohaseid uudiseid, pane ainult olemasolevad – ära lisa täitematerjali.",
        "4. Eemalda duplikaadid mõlema rühma sees ja kirjuta igale valitud uudisele 1-2 lauseline selge kokkuvõte eesti keeles.",
        "5. Tagasta ainult puhas JSON-objekt (ilma markdowni märgenditeta) täpselt sellisel kujul: " + json.dumps(schema, ensure_ascii=False),
        "Uudised: " + json.dumps(compact_articles, ensure_ascii=False)
    ]
    prompt = "\n".join(instructions)

    last_error = None
    for model_name in MODELS_TO_TRY:
        for attempt in range(2):
            try:
                print(f"Kasutan mudelit: {model_name} (katse {attempt + 1})")
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config={"response_mime_type": "application/json"}
                )
                raw_result = json.loads(response.text.strip())
                
                final_regions = {
                    "Eesti uudised": {cat: [] for cat in ESTONIA_CATEGORIES},
                    "Tartu uudised": {cat: [] for cat in TARTU_CATEGORIES}
                }
                for region_name, cats in final_regions.items():
                    src_region = raw_result.get(region_name, {})
                    for cat_name in cats:
                        for entry in src_region.get(cat_name, []):
                            orig = lookup.get(entry.get("id"))
                            if orig:
                                img = orig.get("image", "")
                                if not img:
                                    img = fetch_og_image(orig["link"])
                                    orig["image"] = img
                                final_regions[region_name][cat_name].append({
                                    "title": orig["title"],
                                    "summary": entry.get("summary") or orig["summary"],
                                    "source": orig["source"],
                                    "link": orig["link"],
                                    "date": orig["date"],
                                    "image": img
                                })
                return final_regions
            except Exception as e:
                last_error = e
                print(f"Mudel {model_name} andis tõrke ({e}), ootan 8 sekundit...")
                time.sleep(8)

    raise last_error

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
