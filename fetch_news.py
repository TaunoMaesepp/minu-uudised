import feedparser
import json
import os
import re
import time
import calendar
import urllib.request
from difflib import SequenceMatcher
from html import unescape
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from google import genai

TALLINN_TZ = ZoneInfo("Europe/Tallinn")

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
    "Liiklus",
    "Üritused"
]

MODELS_TO_TRY = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite"
]

DAYS_LIMIT = 3
MAX_PER_CATEGORY = 25
MAX_OG_FETCHES = 25
og_fetch_count = 0


def is_within_days(dt, now, days=DAYS_LIMIT):
    return (now - dt) <= timedelta(days=days)


def parse_date_str(date_str):
    try:
        return datetime.strptime(date_str, "%d.%m.%Y %H:%M").replace(tzinfo=TALLINN_TZ)
    except Exception:
        return datetime.min.replace(tzinfo=TALLINN_TZ)


def parse_entry_date(entry, now):
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if parsed:
        ts = calendar.timegm(parsed)
        return datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(TALLINN_TZ)
    return now


def normalize_title(title):
    t = unescape(title or "").lower()
    t = re.sub(r'^[^⟩]+⟩\s*', '', t)
    t = re.sub(r'^sõja\s+\d+\.\s+päev:\s*', '', t)
    t = re.sub(r'[^\w\sõäöüšž]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()


def is_similar_title(title_a, title_b, threshold=0.78):
    na = normalize_title(title_a)
    nb = normalize_title(title_b)
    if not na or not nb:
        return False
    if na == nb or na in nb or nb in na:
        return True
    return SequenceMatcher(None, na, nb).ratio() >= threshold


def clean_html_text(raw_text, max_len=240):
    text = re.sub(r'<[^>]+>', ' ', raw_text or "")
    text = re.sub(r'\s+', ' ', unescape(text)).strip()
    return text[:max_len].strip()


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
    global og_fetch_count
    if og_fetch_count >= MAX_OG_FETCHES or not url:
        return ""
    og_fetch_count += 1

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


def fetch_tartu_events(now):
    """Kogub Tartu Kultuuriakna sündmused Tartu linna avalehelt (tartu.ee)."""
    events = []
    seen_links = set()
    today_str = now.strftime("%d.%m.%Y %H:%M")

    try:
        req = urllib.request.Request(
            "https://tartu.ee/",
            headers={"User-Agent": "Mozilla/5.0 (compatible; NewsAggregator/1.0)"}
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="ignore")

        pattern = re.compile(
            r'<a[^>]+href=["\'](https?://kultuuriaken\.tartu\.ee/[^"\']+)["\'][^>]*>(.*?)</a>(.*?)(?=<a[^>]+href=["\']https?://kultuuriaken\.tartu\.ee/|</section>|</div>\s*</div>\s*</div>)',
            re.IGNORECASE | re.DOTALL
        )

        for match in pattern.finditer(html):
            link = unescape(match.group(1)).strip()
            raw_title = re.sub(r'<[^>]+>', ' ', match.group(2))
            title = re.sub(r'\s+', ' ', unescape(raw_title)).replace("Link avaneb uuel vahelehel", "").strip()
            tail_html = match.group(3)

            if not title or len(title) < 3 or link in seen_links:
                continue
            seen_links.add(link)

            tail_text = clean_html_text(tail_html, max_len=220)
            tail_text = tail_text.replace("asukoht ", "Asukoht: ").replace("kuupäev ja kellaaeg ", " · Aeg: ")
            summary = tail_text[:200].strip() if tail_text else "Tartu Kultuuriakna sündmus."

            img = fetch_og_image(link)
            events.append({
                "title": title,
                "summary": summary,
                "source": "Tartu Kultuuriaken",
                "link": link,
                "date": today_str,
                "image": img
            })
            if len(events) >= 15:
                break
    except Exception as e:
        print(f"Tartu.ee Kultuuriakna sündmuste lugemine ebaõnnestus: {e}")

    return events


def load_existing_structure(now):
    regions = {
        "Eesti uudised": {cat: [] for cat in ESTONIA_CATEGORIES},
        "Tartu uudised": {cat: [] for cat in TARTU_CATEGORIES}
    }
    seen_links = set()

    if not os.path.exists("news.json"):
        return regions, seen_links

    try:
        with open("news.json", "r", encoding="utf-8") as f:
            data = json.load(f)
        old_regions = data.get("regions", {})
        for region_name, cats in regions.items():
            src_region = old_regions.get(region_name, {})
            for cat_name in cats:
                if cat_name == "Üritused":
                    continue
                for item in src_region.get(cat_name, []):
                    link = item.get("link", "").strip()
                    date_str = item.get("date", "")
                    if not link or link in seen_links:
                        continue
                    if date_str:
                        dt = parse_date_str(date_str)
                        if not is_within_days(dt, now):
                            continue
                    if any(is_similar_title(item.get("title", ""), x.get("title", "")) for x in regions[region_name][cat_name]):
                        continue
                    if not item.get("image"):
                        item["image"] = fetch_og_image(link)
                    regions[region_name][cat_name].append(item)
                    seen_links.add(link)
    except Exception as e:
        print(f"Vana news.json lugemine ebaõnnestus: {e}")

    return regions, seen_links


def get_new_raw_news(now, existing_links):
    articles = []
    seen_links = set(existing_links)

    for url in RSS_URLS:
        try:
            feed = feedparser.parse(url)
            source = unescape(feed.feed.get("title", url))
            if "tartu.ee" in url:
                source = "Tartu Linnavalitsus"
            for entry in feed.entries[:60]:
                link = entry.get("link", "").strip()
                if not link or link in seen_links:
                    continue
                pub_dt = parse_entry_date(entry, now)
                if not is_within_days(pub_dt, now):
                    continue
                title = clean_html_text(entry.get("title", ""), max_len=260)
                if not title:
                    continue
                if any(is_similar_title(title, a["title"]) for a in articles):
                    seen_links.add(link)
                    continue

                seen_links.add(link)
                clean_summary = clean_html_text(entry.get("summary", ""), max_len=240)
                articles.append({
                    "id": len(articles),
                    "source": source,
                    "title": title,
                    "summary": clean_summary,
                    "link": link,
                    "date": pub_dt.strftime("%d.%m.%Y %H:%M"),
                    "image": extract_image(entry)
                })
        except Exception as e:
            print(f"Viga voo lugemisel {url}: {e}")

    return articles


def categorize_and_merge(new_articles, existing_regions):
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    lookup = {item["id"]: item for item in new_articles}

    compact_articles = [
        {
            "id": item["id"],
            "source": item["source"],
            "title": item["title"],
            "summary": item["summary"]
        }
        for item in new_articles[:300]
    ]

    est_cats_no_events = [c for c in ESTONIA_CATEGORIES]
    tartu_cats_no_events = [c for c in TARTU_CATEGORIES if c != "Üritused"]

    schema = {
        "Eesti uudised": {cat: [] for cat in est_cats_no_events},
        "Tartu uudised": {cat: [] for cat in tartu_cats_no_events}
    }
    schema["Eesti uudised"]["Poliitika"] = [{"id": 0, "summary": "1-2 lauseline kokkuvõte"}]

    instructions = [
        f"Sorteeri allolevad uued viimase {DAYS_LIMIT} päeva uudised kahte rühma: 'Eesti uudised' ja 'Tartu uudised'.",
        f"Eesti uudised valdkonnad: {', '.join(est_cats_no_events)}.",
        f"Tartu uudised valdkonnad: {', '.join(tartu_cats_no_events)}.",
        "1. 'Eesti uudised' alla vali üleriigilised ja olulisemad päevauudised (kuni 20 uudist igasse valdkonda):",
        "   - 'Poliitika': EESTI sisepoliitika, Riigikogu, valitsus, erakonnad ja Eesti õigusloome (välisriikide sisepoliitika pane 'Välismaailm' alla).",
        "   - 'Kaitsetööstus': kaitsetööstus, relvahanked, kaitse-eelarve, Eesti kaitsevõime ja sõjatehnoloogia (üldised rindeteated ja välisriikide uudised pane 'Välismaailm' alla).",
        "   - 'Teadus': teadusuuringud, kosmos, tehnoloogia ja innovatsioon.",
        "   - 'Välismaailm': rahvusvahelised sündmused, välispoliitika ja teiste riikide uudised.",
        "   - 'Kultuur': teatri-, kirjandus-, kunsti-, muusika- ja filmivaldkonna sisulised uudised.",
        "   - 'Meelelahutus': seltskonna-, tele- ja elustiiliuudised (väldi labast klikimeediat).",
        "2. 'Tartu uudised' alla vali AINULT Tartu linna, Tartu maakonna (Elva, Kambja, Luunja, Nõo, Peipsiääre, Kastre vald) ja Tartuga otseselt seotud uudised, sh kõik olulised Tartu Linnavalitsuse teated (kuni 20 igasse valdkonda). 'Haridus' alla Tartu Ülikooli, Maaülikooli, koolide ja lasteaedade uudised. 'Liiklus' alla teetööd, ühistransport, liikluskorraldus ja liiklusõnnetused.",
        "3. Kui mõnes valdkonnas on vähem asjakohaseid uudiseid, pane ainult olemasolevad – ära lisa täitematerjali.",
        "4. Eemalda sisulised duplikaadid mõlema rühma sees (kui mitu allikat kirjutavad samast sündmusest, vali üks parim) ja kirjuta igale valitud uudisele 1-2 lauseline selge kokkuvõte eesti keeles.",
        "5. Tagasta ainult puhas JSON-objekt (ilma markdowni märgenditeta) täpselt sellisel kujul: " + json.dumps(schema, ensure_ascii=False),
        "Uudised: " + json.dumps(compact_articles, ensure_ascii=False)
    ]
    prompt = "\n".join(instructions)

    if new_articles:
        last_error = None
        for model_name in MODELS_TO_TRY:
            success = False
            for attempt in range(2):
                try:
                    print(f"Sorteerin uudiseid mudeliga: {model_name} (katse {attempt + 1})")
                    response = client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config={"response_mime_type": "application/json"}
                    )
                    raw_result = json.loads(response.text.strip())

                    for region_name, cats in existing_regions.items():
                        src_region = raw_result.get(region_name, {})
                        for cat_name in cats:
                            if cat_name == "Üritused":
                                continue
                            existing_items = existing_regions[region_name][cat_name]
                            existing_links_in_cat = {x["link"] for x in existing_items}
                            for entry in src_region.get(cat_name, []):
                                orig = lookup.get(entry.get("id"))
                                if not orig or orig["link"] in existing_links_in_cat:
                                    continue
                                if any(is_similar_title(orig["title"], x["title"]) for x in existing_items):
                                    continue

                                img = orig.get("image", "")
                                if not img:
                                    img = fetch_og_image(orig["link"])
                                existing_items.append({
                                    "title": orig["title"],
                                    "summary": clean_html_text(entry.get("summary") or orig["summary"], max_len=350),
                                    "source": orig["source"],
                                    "link": orig["link"],
                                    "date": orig["date"],
                                    "image": img
                                })
                                existing_links_in_cat.add(orig["link"])

                            existing_items.sort(
                                key=lambda x: parse_date_str(x.get("date", "")),
                                reverse=True
                            )
                            existing_regions[region_name][cat_name] = existing_items[:MAX_PER_CATEGORY]
                    success = True
                    break
                except Exception as e:
                    last_error = e
                    print(f"Mudel {model_name} andis tõrke ({e}), ootan 8 sekundit...")
                    time.sleep(8)
            if success:
                break
        else:
            raise last_error

    return existing_regions


def generate_ai_digests(regions):
    """Koostab 3-4 punktilise päeva lühikokkuvõtte Eesti, Tartu ja iga teemaploki kohta."""
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    digest_input = {}
    for region_name, cats in regions.items():
        digest_input[region_name] = {}
        for cat_name, items in cats.items():
            digest_input[region_name][cat_name] = [
                f"{it['title']} ({it['source']}, {it.get('date', '')})"
                for it in items[:8]
            ]

    schema = {
        "Eesti uudised": {
            "overview": ["Punkt 1", "Punkt 2", "Punkt 3"],
            "categories": {cat: ["Punkt 1", "Punkt 2", "Punkt 3"] for cat in ESTONIA_CATEGORIES}
        },
        "Tartu uudised": {
            "overview": ["Punkt 1", "Punkt 2", "Punkt 3"],
            "categories": {cat: ["Punkt 1", "Punkt 2", "Punkt 3"] for cat in TARTU_CATEGORIES}
        }
    }

    prompt = "\n".join([
        "Koosta allolevate pealkirjade põhjal selge ja sisukas eesti keeles päeva lühikokkuvõte (3-4 lühikest, konkreetset punkti):",
        "1. 'overview' alla pane vastava piirkonna (kogu Eesti või kogu Tartu) kõige olulisemad 3-4 sündmust.",
        "2. 'categories' all pane iga valdkonna kohta 3-4 punktiline ülevaade selle valdkonna tähtsamatest uudistest (kui valdkonnas on alla 3 uudise, tee nii mitu punkti kui on sisu).",
        "3. Väldi kantseliiti ja tühje sissejuhatusi – iga punkt olgu üks konkreetne fakt või sündmus.",
        "Tagasta ainult puhas JSON-objekt täpselt sellisel kujul: " + json.dumps(schema, ensure_ascii=False),
        "Andmed: " + json.dumps(digest_input, ensure_ascii=False)
    ])

    for model_name in MODELS_TO_TRY:
        try:
            print(f"Koostan AI päevaülevaateid mudeliga: {model_name}")
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config={"response_mime_type": "application/json"}
            )
            return json.loads(response.text.strip())
        except Exception as e:
            print(f"Ülevaate viga mudeliga {model_name}: {e}")
            time.sleep(5)

    return {}


if __name__ == "__main__":
    now_tallinn = datetime.now(TALLINN_TZ)
    existing_regions, existing_links = load_existing_structure(now_tallinn)
    new_raw = get_new_raw_news(now_tallinn, existing_links)
    merged = categorize_and_merge(new_raw, existing_regions)
    merged["Tartu uudised"]["Üritused"] = fetch_tartu_events(now_tallinn)
    digests = generate_ai_digests(merged)

    output = {
        "updated_at": datetime.now(TALLINN_TZ).strftime("%d.%m.%Y %H:%M"),
        "regions": merged,
        "digests": digests
    }

    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
