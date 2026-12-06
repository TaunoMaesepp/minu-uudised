import datetime
import json
import os
import re
import html as html_lib
from zoneinfo import ZoneInfo
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET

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

    # Tartu uudised
    {"category": "Poliitika", "scope": "tartu", "source": "Tartu Linnavalitsus", "url": "https://www.tartu.ee/et/uudised/rss.xml"},
    {"category": "Kultuur", "scope": "tartu", "source": "Tartu Kultuur", "url": "https://www.tartu.ee/et/uudised/rss.xml"},
    {"category": "Haridus", "scope": "tartu", "source": "Tartu Haridus", "url": "https://www.tartu.ee/et/uudised/rss.xml"},
    {"category": "Liiklus", "scope": "tartu", "source": "Tartu Liiklus", "url": "https://www.tartu.ee/et/uudised/rss.xml"},
]


def clean_text(raw: str) -> str:
    if not raw:
        return ""
    no_tags = re.sub(r"<[^>]+>", " ", raw)
    unescaped = html_lib.unescape(no_tags)
    return re.sub(r"\s+", " ", unescaped).strip()


def fetch_url_text(url: str, timeout: int = 12) -> str:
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


def parse_rss_items(xml_text: str, feed_cfg: dict) -> list[dict]:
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
        desc = clean_text(elem.findtext("description") or "")
        pub_date = clean_text(elem.findtext("pubDate") or "")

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
            "image": "",
        })

    return items


def fetch_tartu_events() -> list[dict]:
    """Kohandatud Tartu sündmuste kogumine (turvalise varuga)."""
    events = []
    now_et = datetime.datetime.now(ESTONIA_TZ).isoformat()
    try:
        html_text = fetch_url_text("https://kultuuriaken.tartu.ee/et", timeout=10)
        matches = re.findall(r'<a[^>]+href="([^"]+/syndmus/[^"]+)"[^>]*>(.*?)</a>', html_text, flags=re.I | re.S)
        seen_urls = set()
        for href, raw_title in matches:
            full_url = href if href.startswith("http") else f"https://kultuuriaken.tartu.ee{href}"
            clean_title = clean_text(raw_title)
            if len(clean_title) < 4 or full_url in seen_urls:
                continue
            seen_urls.add(full_url)
            events.append({
                "title": clean_title,
                "link": full_url,
                "summary": "Sündmus Tartus — Kultuuriaken",
                "category": "Üritused",
                "scope": "tartu",
                "source": "Kultuuriaken",
                "published_raw": "",
                "published_at": now_et,
                "image": "",
            })
            if len(events) >= 12:
                break
    except Exception as exc:
        print(f"[warn] Tartu ürituste lugemine ebaõnnestus: {exc}")
    return events


def get_tartu_fuel_prices(existing_data: dict) -> dict:
    """Tagastab Tartu kütusehindade ploki (95 ja diisel) veakindlalt."""
    now_str = datetime.datetime.now(ESTONIA_TZ).strftime("%d.%m.%Y %H:%M")
    previous_fuel = existing_data.get("fuel_prices") if isinstance(existing_data, dict) else None

    try:
        # Katseta avaliku kütusehindade lehe sirvimist (nt kutusehinnad.ee / sarnane ülevaade)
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
                    "unit": "€/l",
                    "source": "Kütusehinnad.ee",
                    "updated_at": now_str,
                }
    except Exception as exc:
        print(f"[warn] Tartu kütusehindade automaatne lugemine ebaõnnestus: {exc}")

    # Kui varasem kehtiv kütuseplokk on olemas, hoia see alles
    if isinstance(previous_fuel, dict) and (previous_fuel.get("bensiin_95") or previous_fuel.get("diisel")):
        return {
            "region": "Tartu",
            "bensiin_95": previous_fuel.get("bensiin_95", "--"),
            "diisel": previous_fuel.get("diisel", "--"),
            "unit": previous_fuel.get("unit", "€/l"),
            "source": previous_fuel.get("source", "Ülevaade"),
            "updated_at": previous_fuel.get("updated_at", now_str),
        }

    # Vaikimisi varuplokk, et kaardil oleks struktureeritud info
    return {
        "region": "Tartu",
        "bensiin_95": "--",
        "diisel": "--",
        "unit": "€/l",
        "source": "Tartu ülevaade",
        "updated_at": now_str,
    }


def enrich_with_gemini(articles: list[dict]) -> dict:
    """Valikuline Gemini kokkuvõte, kui GEMINI_API_KEY on määratud."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    fallback_highlights = [item["title"] for item in articles[:5]]

    if not api_key or not articles:
        return {
            "highlights": fallback_highlights,
            "regional_overview": "Viimaste päevade olulisemad Eesti ja Tartu teemad ühes vaates.",
        }

    try:
        sample_titles = "\n".join(f"- [{a['scope'].upper()} / {a['category']}] {a['title']}" for a in articles[:25])
        prompt = (
            "Koosta eesti keeles lühike päeva lühikokkuvõte (kuni 5 punkti) ja üks lühike piirkonna ülevaade "
            "järgmiste uudispealkirjade põhjal. Vasta ainult JSON-objektina võtmetega "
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
                "regional_overview": overview or "Viimaste päevade olulisemad Eesti ja Tartu teemad ühes vaates.",
            }
    except Exception as exc:
        print(f"[warn] Gemini kokkuvõtte loomine ebaõnnestus: {exc}")
        return {
            "highlights": fallback_highlights,
            "regional_overview": "Viimaste päevade olulisemad Eesti ja Tartu teemad ühes vaates.",
        }


def load_existing_json(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def main() -> None:
    existing = load_existing_json(OUTPUT_FILE)
    now_et = datetime.datetime.now(ESTONIA_TZ)

    all_items: list[dict] = []
    seen_links: set[str] = set()

    for feed in RSS_FEEDS:
        try:
            xml_text = fetch_url_text(feed["url"])
            parsed_items = parse_rss_items(xml_text, feed)
            for item in parsed_items:
                if item["link"] not in seen_links:
                    seen_links.add(item["link"])
                    all_items.append(item)
        except Exception as exc:
            print(f"[warn] Voog ebaõnnestus ({feed['source']}): {exc}")

    for ev in fetch_tartu_events():
        if ev["link"] not in seen_links:
            seen_links.add(ev["link"])
            all_items.append(ev)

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
