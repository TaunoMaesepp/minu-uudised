import datetime
import html as html_lib
import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

ESTONIA_TZ = ZoneInfo("Europe/Tallinn")
OUTPUT_FILE = "news.json"

RSS_FEEDS = [
    {"default_category": "Poliitika", "default_scope": "eesti", "source": "ERR", "url": "https://www.err.ee/rss"},
    {"default_category": "Teadus", "default_scope": "eesti", "source": "ERR Novaator", "url": "https://novaator.err.ee/rss"},
    {"default_category": "Kultuur", "default_scope": "eesti", "source": "ERR Kultuur", "url": "https://kultuur.err.ee/rss"},
    {"default_category": "Sport", "default_scope": "eesti", "source": "ERR Sport", "url": "https://sport.err.ee/rss"},
    {"default_category": "Meelelahutus", "default_scope": "eesti", "source": "ERR Menu", "url": "https://menu.err.ee/rss"},
    {"default_category": "Poliitika", "default_scope": "tartu", "source": "Tartu", "url": "https://www.tartu.ee/et/uudised/rss.xml"},
]

SOURCE_FIXED_CATEGORIES = {
    "err novaator": "Teadus",
    "err kultuur": "Kultuur",
    "err sport": "Sport",
    "err menu": "Meelelahutus",
}

URL_CATEGORY_HINTS = [
    (r"/(majandus|rahandus|ari|ettevotlus|bors|kinnisvara)(/|$|-)", "Majandus"),
    (r"/(sport|jalgpall|korvpall|ralli|suusatamine|tennis|kergejoustik)(/|$|-)", "Sport"),
    (r"/(kultuur|teater|muusika|kunst|kirjandus|film|muuseum|naitus)(/|$|-)", "Kultuur"),
    (r"/(teadus|novaator|loodus|kosmos|meditsiin|tehnoloogia)(/|$|-)", "Teadus"),
    (r"/(valismaa|maailm|ukraina|euroopa|usa|venemaa)(/|$|-)", "Välismaailm"),
    (r"/(menu|meelelahutus|elu|saated|seriaalid)(/|$|-)", "Meelelahutus"),
    (r"/(haridus|kool|ulikool|opetaja|tudeng)(/|$|-)", "Haridus"),
    (r"/(liiklus|transport|tee|buss|rong|tanav)(/|$|-)", "Liiklus"),
    (r"/(uritused|uritus|festival|kontsert|syndmus)(/|$|-)", "Üritused"),
    (r"/(poliitika|riigikogu|valitsus|erakonnad|valimised)(/|$|-)", "Poliitika"),
]

CATEGORY_KEYWORDS = {
    "Poliitika": [
        "valitsus", "riigikogu", "minister", "peaminister", "president", "erakond",
        "erakonna", "seadus", "eelnou", "eelnõu", "koalitsioon", "oppositsioon",
        "valimised", "valimiste", "volikogu", "linnavalitsus", "riigieelarve",
        "kaitsepolitsei", "prokuratuur", "poliitika", "poliitiline", "riigikaitse",
        "kaitsevagi", "kaitsevägi", "nato", "ministeerium", "ministeeriumi",
        "saadik", "ametnik", "kohtuotsus", "riigikohus"
    ],
    "Majandus": [
        "majandus", "majanduse", "majanduskasv", "ettevote", "ettevõte",
        "ettevotte", "ettevõtte", "ettevotted", "ettevõtted", "pank", "panga",
        "pangandus", "tooturg", "tööturg", "tootus", "töötus", "palk", "palgad",
        "inflatsioon", "euribor", "aktsia", "bors", "kinnisvara", "kaubandus",
        "laen", "laenu", "kaibemaks", "käibemaks", "aktsiis", "elektrihind",
        "kutusehind", "kütusehind", "kasum", "kahjum", "eksport", "import", "turg"
    ],
    "Teadus": [
        "teadus", "teaduse", "teadlased", "teadlane", "teadlaste", "uurimus",
        "teadusuuring", "kliima", "kliimamuutus", "kosmos", "meditsiin",
        "meditsiiniline", "geen", "geenid", "bioloogia", "fuusika", "füüsika",
        "tehnoloogia", "tehisintellekt", "arheoloogia", "avastus", "labor",
        "eksperiment", "teadusajakiri", "loodusteadus"
    ],
    "Kultuur": [
        "kultuur", "kultuuri", "teater", "teatri", "muuseum", "muuseumi",
        "naitus", "näitus", "naituse", "näituse", "kirjandus", "raamat",
        "raamatu", "kunst", "kunsti", "kunstnik", "kino", "film", "filmi",
        "helilooja", "orkester", "ooper", "arhitektuur", "laulupidu",
        "tantsupidu", "kultuuripreemia", "romaan", "luule", "lavastus"
    ],
    "Sport": [
        "sport", "spordi", "sportlane", "sportlased", "jalgpall", "jalgpalli",
        "korvpall", "korvpalli", "suusatamine", "laskesuusatamine",
        "kergejoustik", "kergejõustik", "tennis", "ralli", "olumpia",
        "olümpia", "olumpial", "olümpial", "koondis", "koondise", "turniir",
        "meistrivoistlused", "meistrivõistlused", "treener", "mats", "matš",
        "voistlus", "võistlus", "voistlused", "võistlused", "medal", "staadion", "liiga"
    ],
    "Välismaailm": [
        "ukraina", "venemaa", "moskva", "kiiev", "usa",
        "ameerika uhendriigid", "ameerika ühendriigid", "valge maja", "hiina",
        "peking", "rootsi", "soome", "lati", "läti", "leedu", "poola",
        "saksamaa", "prantsusmaa", "suurbritannia", "lahis-ida", "lähis-ida",
        "valismaa", "välismaa", "valispoliitika", "välispoliitika", "relvarahu",
        "sanktsioonid", "kreml", "euroopa parlament"
    ],
    "Meelelahutus": [
        "meelelahutus", "telesaade", "telesaate", "saade", "saate", "telekanal",
        "eurovisioon", "huumor", "seltskond", "podcast", "reality", "staar",
        "staari", "muusikavideo", "skandaal"
    ],
    "Haridus": [
        "haridus", "hariduse", "koolimaja", "opetaja", "õpetaja", "opetajad",
        "õpetajad", "opilane", "õpilane", "opilased", "õpilased", "lasteaed",
        "lasteaia", "gymnaasium", "gümnaasium", "kutsekool", "tudeng",
        "tudengid", "uliopilane", "üliõpilane", "riigieksam", "vastuvott",
        "vastuvõtt", "oppekava", "õppekava", "korgkool", "kõrgkool", "kooli"
    ],
    "Liiklus": [
        "liiklus", "liikluse", "liikluskorraldus", "maantee", "tee-ehitus",
        "teetood", "teetööd", "bussiliin", "bussiliinid", "uhistransport",
        "ühistransport", "rongiliiklus", "jalgrattatee", "kergliiklustee",
        "liiklusonnetus", "liiklusõnnetus", "umberkorraldus", "ümberkorraldus",
        "parkimine", "ummik", "kiiruspiirang", "teeloiud", "teeolud"
    ],
    "Üritused": [
        "uritus", "üritus", "uritused", "üritused", "festival", "festivali",
        "kontsert", "kontserdi", "rahvapidu", "laat", "laada", "etendus",
        "etenduse", "konverents", "seminar", "rahvajooks", "avatud uste", "programm"
    ],
}

TARTU_STRONG_KEYWORDS = [
    "tartu linn", "tartu linnavalitsus", "tartu linnavalitsuse",
    "tartu volikogu", "tartu linnavolikogu", "tartumaa", "tartumaal",
    "emajogi", "emajõgi", "emajoe", "emajõe", "raekoja plats",
    "toomemagi", "toomemägi", "karlova", "supilinn", "annelinn",
    "ihaste", "veeriku", "tammelinn", "tartu ulikool", "tartu ülikool",
    "tartu ulikooli", "tartu ülikooli", "maaulikool", "maaülikool",
    "vanemuine", "vanemuise", "ahhaa", "kultuuriaken"
]

TARTU_AREA_MARKERS = [
    "tartu", "tartumaa", "lääneringtee", "ringtee", "kalda tee",
    "aardla", "anne", "turu", "raadi", "võru tn", "riia tn", "narva mnt",
    "tähe", "kärevere", "ülejõe", "karlova", "ihaste", "veeriku", "tammelinn"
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


def count_keyword_hits(text_lower, keywords):
    hits = 0
    for kw in keywords:
        kw_l = kw.lower()
        if " " in kw_l or "-" in kw_l:
            if kw_l in text_lower:
                hits += 1
        else:
            if re.search(r"(?<![a-zäöüõšž])" + re.escape(kw_l) + r"(?![a-zäöüõšž])", text_lower):
                hits += 1
    return hits


def hint_category_from_link(link):
    link_l = (link or "").lower()
    for pattern, cat in URL_CATEGORY_HINTS:
        if re.search(pattern, link_l):
            return cat
    return ""


def classify_item(title, summary, link, source, default_scope, default_category):
    title_l = (title or "").lower()
    summary_l = (summary or "").lower()
    full_l = f"{title_l} {summary_l}"
    src_lower = (source or "").strip().lower()

    scope = default_scope
    if (
        src_lower.startswith("tartu")
        or "kultuuriaken" in src_lower
        or count_keyword_hits(full_l, TARTU_STRONG_KEYWORDS) > 0
        or re.search(r"(?<![a-zäöüõšž])tartus?(?![a-zäöüõšž])", title_l)
    ):
        scope = "tartu"

    allowed_cats = (
        ["Poliitika", "Kultuur", "Haridus", "Liiklus", "Üritused"]
        if scope == "tartu"
        else ["Poliitika", "Majandus", "Teadus", "Kultuur", "Sport", "Välismaailm", "Meelelahutus", "Varia"]
    )

    fixed_cat = SOURCE_FIXED_CATEGORIES.get(src_lower)
    link_hint = hint_category_from_link(link)

    scores = {}
    for cat in allowed_cats:
        kws = CATEGORY_KEYWORDS.get(cat, [])
        title_hits = count_keyword_hits(title_l, kws)
        summary_hits = count_keyword_hits(summary_l, kws)
        total_score = title_hits * 5 + summary_hits
        if link_hint == cat:
            total_score += 4
        if total_score > 0:
            scores[cat] = total_score

    if fixed_cat in allowed_cats:
        top_score = scores.get(fixed_cat, 0)
        other_best = max([v for k, v in scores.items() if k != fixed_cat], default=0)
        if other_best < top_score + 6:
            return scope, fixed_cat

    if scores:
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        best_cat, best_score = ranked[0]
        second_score = ranked[1][1] if len(ranked) > 1 else 0
        if best_score >= 5 and (best_score - second_score) >= 2:
            return scope, best_cat

    if link_hint in allowed_cats:
        return scope, link_hint

    if default_category in allowed_cats and src_lower != "err":
        return scope, default_category

    if scores:
        best_cat, best_score = max(scores.items(), key=lambda x: x[1])
        if best_score >= 4:
            return scope, best_cat

    return scope, ("Üritused" if scope == "tartu" else "Varia")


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

        scope, category = classify_item(
            title,
            desc,
            link,
            feed_cfg["source"],
            feed_cfg.get("default_scope", "eesti"),
            feed_cfg.get("default_category", "Varia"),
        )

        items.append({
            "title": title,
            "link": link,
            "summary": desc[:260],
            "category": category,
            "scope": scope,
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
            scope, category = classify_item(
                clean_title, "Syndmus Tartus", full_url, "Kultuuriaken", "tartu", "Üritused"
            )
            events.append({
                "title": clean_title,
                "link": full_url,
                "summary": "Syndmus Tartus - Kultuuriaken",
                "category": category,
                "scope": scope,
                "source": "Kultuuriaken",
                "published_raw": "",
                "published_at": now_et,
                "image": img_url,
            })
            if len(events) >= 15:
                break
    except Exception as exc:
        print(f"[warn] Tartu urituste lugemine ebaonnestus: {exc}")
    return events


def deduplicate_shared_images(items):
    counts = {}
    for item in items:
        img = (item.get("image") or "").strip()
        if img:
            counts[img] = counts.get(img, 0) + 1

    for item in items:
        img = (item.get("image") or "").strip()
        if img and counts.get(img, 0) > 1:
            item["image"] = ""


def get_estonia_electricity_price(existing_data):
    now_et = datetime.datetime.now(ESTONIA_TZ)
    now_str = now_et.strftime("%d.%m.%Y %H:%M")
    previous_elec = existing_data.get("electricity_price") if isinstance(existing_data, dict) else None

    try:
        start_utc = (now_et - datetime.timedelta(hours=2)).astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        end_utc = (now_et + datetime.timedelta(hours=2)).astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        query = urllib.parse.urlencode({"start": start_utc, "end": end_utc})
        api_url = f"https://dashboard.elering.ee/api/nps/price?{query}"

        raw_json = fetch_url_text(api_url, timeout=10)
        parsed = json.loads(raw_json)
        ee_list = parsed.get("data", {}).get("ee", []) if isinstance(parsed, dict) else []

        now_ts = int(now_et.timestamp())
        chosen = None
        best_diff = None

        for row in ee_list:
            if not isinstance(row, dict) or row.get("price") is None:
                continue
            ts = row.get("timestamp")
            if isinstance(ts, (int, float)):
                diff = abs(int(ts) - now_ts)
                if best_diff is None or diff < best_diff:
                    best_diff = diff
                    chosen = row

        if chosen is None and ee_list:
            chosen = ee_list[-1]

        if chosen and chosen.get("price") is not None:
            mwh_price = float(chosen["price"])
            kwh_price = mwh_price / 1000.0
            cents_per_kwh = mwh_price / 10.0
            return {
                "region": "Eesti (NP)",
                "price_mwh": round(mwh_price, 2),
                "price_kwh": round(kwh_price, 4),
                "price_senti_kwh": round(cents_per_kwh, 2),
                "unit": "EUR/MWh",
                "source": "Elering / Nord Pool",
                "updated_at": now_str,
            }
    except Exception as exc:
        print(f"[warn] Elektrihinna automaatne lugemine ebaonnestus: {exc}")

    if isinstance(previous_elec, dict) and previous_elec.get("price_mwh") is not None:
        return {
            "region": previous_elec.get("region", "Eesti (NP)"),
            "price_mwh": previous_elec.get("price_mwh", "--"),
            "price_kwh": previous_elec.get("price_kwh", "--"),
            "price_senti_kwh": previous_elec.get("price_senti_kwh", "--"),
            "unit": previous_elec.get("unit", "EUR/MWh"),
            "source": previous_elec.get("source", "Elering / Nord Pool"),
            "updated_at": previous_elec.get("updated_at", now_str),
        }

    return {
        "region": "Eesti (NP)",
        "price_mwh": "--",
        "price_kwh": "--",
        "price_senti_kwh": "--",
        "unit": "EUR/MWh",
        "source": "Elering / Nord Pool",
        "updated_at": now_str,
    }


def _extract_prices_for_fuel(text, fuel_labels):
    found = []
    for label in fuel_labels:
        patterns = [
            rf"(?<![a-zA-Z0-9]){re.escape(label)}(?![a-zA-Z0-9])[^\d]{{0,45}}(\d+[.,]\d{{2,3}})\s*(?:€|eur)\s*/\s*l",
            rf"(?<![a-zA-Z0-9]){re.escape(label)}(?![a-zA-Z0-9])[^\d]{{0,25}}(\d+[.,]\d{{2,3}})",
        ]
        for pattern in patterns:
            for match in re.finditer(pattern, text, flags=re.I):
                val_str = match.group(1).replace(",", ".")
                try:
                    num = float(val_str)
                    if 0.80 <= num <= 4.00:
                        found.append(round(num, 3))
                except ValueError:
                    continue
    return found


def _format_fuel_value(val):
    if val is None:
        return "--"
    s = f"{val:.3f}".rstrip("0").rstrip(".")
    if "." in s and len(s.split(".")[1]) == 1:
        s += "0"
    return s


def _collect_circle_k_tartu_candidates(raw_html, today_str, today_iso):
    chunks = re.split(r"</(?:tr|li|article|section|div)>", raw_html, flags=re.I)
    matched_texts = []
    for chunk in chunks:
        plain = clean_text(chunk)
        low = plain.lower()
        if "circle k" not in low:
            continue
        if not any(marker in low for marker in TARTU_AREA_MARKERS):
            continue
        has_any_date = bool(re.search(r"\b\d{2}\.\d{2}\.\d{4}\b|\b\d{4}-\d{2}-\d{2}\b", plain))
        if has_any_date and (today_str not in plain and today_iso not in plain):
            continue
        matched_texts.append(plain)
    return matched_texts


def get_tartu_fuel_prices(existing_data):
    now_et = datetime.datetime.now(ESTONIA_TZ)
    now_str = now_et.strftime("%d.%m.%Y %H:%M")
    today_str = now_et.strftime("%d.%m.%Y")
    today_iso = now_et.strftime("%Y-%m-%d")
    previous_fuel = existing_data.get("fuel_prices") if isinstance(existing_data, dict) else None

    sources = [
        ("https://autoportaal.ee/et/kutusehinnad/tartu", "Circle K · Tartu"),
        ("https://tanklad.ee/tanklad/tartu", "Circle K · Tartu"),
        ("https://tanklad.ee/", "Circle K · Tartu"),
    ]

    for url, source_name in sources:
        try:
            raw_html = fetch_url_text(url, timeout=12)
            circle_k_chunks = _collect_circle_k_tartu_candidates(raw_html, today_str, today_iso)
            if not circle_k_chunks:
                continue

            p95_vals = []
            p98_vals = []
            pdiesel_vals = []

            for block_text in circle_k_chunks:
                p95_vals.extend(_extract_prices_for_fuel(block_text, ["Bensiin 95", "95"]))
                p98_vals.extend(_extract_prices_for_fuel(block_text, ["Bensiin 98", "98"]))
                pdiesel_vals.extend(_extract_prices_for_fuel(block_text, ["Diisel", "D"]))

            if p95_vals or p98_vals or pdiesel_vals:
                return {
                    "region": "Tartu",
                    "bensiin_95": _format_fuel_value(min(p95_vals)) if p95_vals else "--",
                    "bensiin_98": _format_fuel_value(min(p98_vals)) if p98_vals else "--",
                    "diisel": _format_fuel_value(min(pdiesel_vals)) if pdiesel_vals else "--",
                    "unit": "€/l",
                    "source": source_name,
                    "updated_at": now_str,
                }
        except Exception as exc:
            print(f"[warn] Kutusehindade lugemine ebaonnestus ({url}): {exc}")

    if isinstance(previous_fuel, dict) and any(
        previous_fuel.get(k) and previous_fuel.get(k) != "--"
        for k in ("bensiin_95", "bensiin_98", "diisel")
    ):
        return {
            "region": "Tartu",
            "bensiin_95": previous_fuel.get("bensiin_95", "--"),
            "bensiin_98": previous_fuel.get("bensiin_98", "--"),
            "diisel": previous_fuel.get("diisel", "--"),
            "unit": previous_fuel.get("unit", "€/l"),
            "source": previous_fuel.get("source", "Circle K · Tartu"),
            "updated_at": previous_fuel.get("updated_at", now_str),
        }

    return {
        "region": "Tartu",
        "bensiin_95": "--",
        "bensiin_98": "--",
        "diisel": "--",
        "unit": "€/l",
        "source": "Circle K · Tartu",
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
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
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
        if not item.get("image") and item.get("link") and og_fetches < 45:
            og_fetches += 1
            og_img = extract_article_og_image(item["link"])
            if og_img:
                item["image"] = og_img

    deduplicate_shared_images(all_items)

    digest = enrich_with_gemini(all_items)
    fuel_prices = get_tartu_fuel_prices(existing)
    electricity_price = get_estonia_electricity_price(existing)

    output_payload = {
        "updated_at": now_et.strftime("%d.%m.%Y %H:%M"),
        "updated_iso": now_et.isoformat(),
        "articles": all_items,
        "digest": digest,
        "fuel_prices": fuel_prices,
        "electricity_price": electricity_price,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output_payload, f, ensure_ascii=False, indent=2)

    print(f"Salvestatud {len(all_items)} kirjet faili {OUTPUT_FILE} ({output_payload['updated_at']}).")


if __name__ == "__main__":
    main()
