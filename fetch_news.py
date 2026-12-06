import datetime
import html as html_lib
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

ESTONIA_TZ = ZoneInfo("Europe/Tallinn")
OUTPUT_FILE = "news.json"

RSS_FEEDS = [
    # Eesti uudised
    {"category": "Poliitika", "scope": "eesti", "source": "ERR", "url": "https://www.err.ee/rss"},
    {"category": "Majandus", "scope": "eesti", "source": "ERR Majandus", "url": "https://www.err.ee/rss"},
    {"category": "Teadus", "scope": "eesti", "source": "ERR Novaator", "url": "https://novaator.err.ee/rss"},
    {"category": "Kultuur", "scope": "eesti", "source": "ERR Kultuur", "url": "https://kultuur.err.ee/rss"},
    {"category": "Sport", "scope": "eesti", "source": "ERR Sport", "url": "https://sport.err.ee/rss"},
    {"category": "Välismaailm", "scope": "eesti", "source": "ERR Välismaa", "url": "https://www.err.ee/rss"},
    {"category": "Meelelahutus", "scope": "eesti", "source": "ERR Menu", "url": "https://menu.err.ee/rss"},
    {"category": "Varia", "scope": "eesti", "source": "ERR Elu", "url": "https://www.err.ee/rss"},

    # Tartu uudised
    {"category": "Poliitika", "scope": "tartu", "source": "Tartu Linnavalitsus", "url": "https://www.tartu.ee/et/uudised/rss.xml"},
    {"category": "Kultuur", "scope": "tartu", "source": "Tartu Kultuur", "url": "https://www.tartu.ee/et/uudised/rss.xml"},
    {"category": "Haridus", "scope": "tartu", "source": "Tartu Haridus", "url": "https://www.tartu.ee/et/uudised/rss.xml"},
    {"category": "Liiklus", "scope": "tartu", "source": "Tartu Liiklus", "url": "https://www.tartu.ee/et/uudised/rss.xml"},
]


def clean_text(raw):
    if not raw:
        return ""
    no_tags = re.sub(r"<[^>]+>", " ", raw)
    unescaped = html_lib.unescape(no_tags)
    return re.sub(r"\s+", " ", unescaped).strip()


def normalize_image_url(url, base_url=""):
    if not url:
        return ""
    candidate = html_lib.unescape(url).strip()
    if not candidate or candidate.startswith("data:"):
        return ""
    if candidate.startswith("//"):
        candidate = "https:" + candidate
    elif candidate.startswith("/") and base_url:
        base_match = re.match(r"^(https?://[^/]+)", base_url)
        if base_match:
            candidate = base_match.group(1) + candidate
    if candidate.startswith("http://") or candidate.startswith("https://"):
        return candidate
    return ""


def extract_image_from_rss_item(elem, raw_desc, feed_url):
    for enc in elem.findall(".//enclosure"):
        enc_type = (enc.attrib.get("type") or "").lower()
        enc_url = enc.attrib.get("url") or ""
        if enc_url and (enc_type.startswith("image/") or re.search(r"\.(jpe?g|png|webp|gif)(\?|$)", enc_url, re.I)):
            valid = normalize_image_url(enc_url, feed_url)
            if valid:
                return valid

    for child in elem.iter():
        local_tag = child.tag.split("}")[-1].lower() if "}" in child.tag else child.tag.lower()
        if local_tag in ("content", "thumbnail"):
            media_url = child.attrib.get("url") or child.text or ""
            valid = normalize_image_url(media_url, feed_url)
            if valid:
                return valid

    search_blobs = [raw_desc or ""]
    for child in elem.iter():
        local_tag = child.tag.split("}")[-1].lower() if "}" in child.tag else child.tag.lower()
        if local_tag == "encoded" and child.text:
            search_blobs.append(child.text)

    for blob in search_blobs:
        img_match = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', blob, flags=re.I)
        if img_match:
            valid = normalize_image_url(img_match.group(1), feed_url)
            if valid:
                return valid

    return ""


def fetch_url_text(url, timeout=12):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; TartuNewsAggregator/1.0; +https://github.com)",
            "Accept": "application/rss+xml, application/xml, text/xml, text/html, */*",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw_bytes = resp.read()
        encoding = resp.headers.get_content_charset() or "utf-8"
        return raw_bytes.decode(encoding, errors="replace")


def extract_article_og_image(article_url):
    if not article_url or not (article_url.startswith("http://") or article_url.startswith("https://")):
        return ""
    try:
        page_html = fetch_url_text(article_url, timeout=6)
        meta_matches = re.findall(
            r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]+content=["\']([^"\']+)["\']',
            page_html,
            flags=re.I,
        )
        if not meta_matches:
            meta_matches = re.findall(
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\']',
                page_html,
                flags=re.I,
            )
        for raw_url in meta_matches:
            valid = normalize_image_url(raw_url, article_url)
            if valid:
                return valid
    except Exception:
        return ""
    return ""


def parse_rss_items(xml_text, feed_cfg):
    items = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return items

    now_et = datetime.datetime.now(ESTONIA_TZ)
    iso_now = now_et.isoformat()

    for elem in root.findall(".//item"):
        title = clean_text(elem.findtext("title") or "")
        link = (elem.findtext("link") or "").strip()
        raw_desc = elem.findtext("description") or ""
        desc = clean_text(raw_desc)
        pub_date = clean_text(elem.findtext("pubDate") or "")
        image_url = extract_image_from_rss_item(elem, raw_desc, feed_cfg["url"])

        if not title or not link:
            continue

        items.append({
            "title": title,
            "link": link,
            "summary": desc[:260],
            "category": feed_cfg["category"],
            "scope": feed_cfg["scope"],
            "source": feed_cfg["source"],
            "published_raw": pub_date,
            "published_at": iso_now,
            "image": image_url,
        })

    return items


def fetch_tartu_events():
    events = []
    now_et = datetime.datetime.now(ESTONIA_TZ).isoformat()
    try:
        html_text = fetch_url_text("https://kultuuriaken.tartu.ee/et", timeout=10)
        seen_urls = set()
        for full_block, href, raw_title in re.findall(
            r'(<a[^>]+href="([^"]+/syndmus/[^"]+)"[^>]*>([\s\S]{0,600}?)</a>)',
            html_text,
            flags=re.I,
        ):
            full_url = href if href.startswith("http") else f"https://kultuuriaken.tartu.ee{href}"
            clean_title = clean_text(raw_title)
            if len(clean_title) < 4 or full_url in seen_urls:
                continue
            img_match = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', full_block, flags=re.I)
            img_url = (
                normalize_image_url(img_match.group(1), "https://kultuuriaken.tartu.ee")
                if img_match
                else ""
            )
            seen_urls.add(full_url)
            events.append({
                "title": clean_title,
                "link": full_url,
                "summary": "Syndmus Tartus - Kultuuriaken",
                "category": "Üritused",
                "scope": "tartu",
                "source": "Kultuuriaken",
                "published_raw": "",
                "published_at": now_et,
                "image": img_url,
            })
            if len(events) >= 12:
                break
    except Exception as exc:
        print(f"[warn] Tartu urituste lugemine ebaonnestus: {exc}")
    return events


def get_tartu_fuel_prices(existing_data):
    now_str = datetime.datetime.now(ESTONIA_TZ).strftime("%d.%m.%Y %H:%M")
    previous_fuel = existing_data.get("fuel_prices") if isinstance(existing_data, dict) else None

    try:
        page_html = fetch_url_text("https://www.kutusehinnad.ee/", timeout=10)
        tartu_match = re.search(r"Tartu[\s\S]{0,800}", page_html, flags=re.I)
        if tartu_match:
            block = clean_text(tartu_match.group(0))
            prices = re.findall(r"\b1\.\d{3}\b", block)
            if len(prices) >= 2:
                return {
                    "region": "Tartu",
                    "bensiin_95": prices[0],
                    "diisel": prices[1],
                    "unit": "EUR/l",
                    "source": "Kutusehinnad.ee",
                    "updated_at": now_str,
                }
    except Exception as exc:
        print(f"[warn] Tartu kutusehindade automaatne lugemine ebaonnestus: {exc}")

    if isinstance(previous_fuel, dict) and (previous_fuel.get("bensiin_95") or previous_fuel.get("diisel")):
        return {
            "region": "Tartu",
            "bensiin_95": previous_fuel.get("bensiin_95", "--"),
            "diisel": previous_fuel.get("diisel", "--"),
            "unit": previous_fuel.get("unit", "EUR/l"),
            "source": previous_fuel.get("source", "Ulevaade"),
            "updated_at": previous_fuel.get("updated_at", now_str),
        }

    return {
        "region": "Tartu",
        "bensiin_95": "--",
        "diisel": "--",
        "unit": "EUR/l",
        "source": "Tartu ulevaade",
        "updated_at": now_str,
    }


def enrich_with_gemini(articles):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    fallback_highlights = [item["title"] for item in articles[:5]]

    if not api_key or not articles:
        return {
            "highlights": fallback_highlights,
            "regional_overview": "Viimaste paevade olulisemad Eesti ja Tartu teemad uhes vaates.",
        }

    try:
        sample_titles = "\n".join(f"- [{a['scope'].upper()} / {a['category']}] {a['title']}" for a in articles[:25])
        prompt = (
            "Koosta eesti keeles luhike paeva luhikokkuvote (kuni 5 punkti) ja uks luhike piirkonna ulevaade "
            "jargmiste uudispealkirjade pohjal. Vasta ainult JSON-objektina votmetega "
            "\"highlights\" (massiiv stringidest) ja \"regional_overview\" (string).\n\n"
            f"{sample_titles}"
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }).encode("utf-8")

        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            text = body["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
            highlights = [str(x).strip() for x in parsed.get("highlights", []) if str(x).strip()][:5]
            overview = str(parsed.get("regional_overview", "")).strip()
            return {
                "highlights": highlights or fallback_highlights,
                "regional_overview": overview or "Viimaste paevade olulisemad Eesti ja Tartu teemad uhes vaates.",
            }
    except Exception as exc:
        print(f"[warn] Gemini kokkuvotte loomine ebaonnestus: {exc}")
        return {
            "highlights": fallback_highlights,
            "regional_overview": "Viimaste paevade olulisemad Eesti ja Tartu teemad uhes vaates.",
        }


def load_existing_json(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def main():
    existing = load_existing_json(OUTPUT_FILE)
    now_et = datetime.datetime.now(ESTONIA_TZ)

    all_items = []
    seen_links = set()

    for feed in RSS_FEEDS:
        try:
            xml_text = fetch_url_text(feed["url"])
            parsed_items = parse_rss_items(xml_text, feed)
            for item in parsed_items:
                if item["link"] not in seen_links:
                    seen_links.add(item["link"])
                    all_items.append(item)
        except Exception as exc:
            print(f"[warn] Voog ebaonnestus ({feed['source']}): {exc}")

    for ev in fetch_tartu_events():
        if ev["link"] not in seen_links:
            seen_links.add(ev["link"])
            all_items.append(ev)

    og_fetches = 0
    for item in all_items:
        if not item.get("image") and item.get("link") and og_fetches < 40:
            og_fetches += 1
            og_img = extract_article_og_image(item["link"])
            if og_img:
                item["image"] = og_img

    digest = enrich_with_gemini(all_items)
    fuel_prices = get_tartu_fuel_prices(existing)

    output_payload = {
        "updated_at": now_et.strftime("%d.%m.%Y %H:%M"),
        "updated_iso": now_et.isoformat(),
        "articles": all_items,
        "digest": digest,
        "fuel_prices": fuel_prices,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output_payload, f, ensure_ascii=False, indent=2)

    print(f"Salvestatud {len(all_items)} kirjet faili {OUTPUT_FILE} ({output_payload['updated_at']}).")


if __name__ == "__main__":
    main()
