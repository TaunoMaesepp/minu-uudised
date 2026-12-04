import feedparser
import json
import os
import time
from datetime import datetime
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

def get_raw_news():
    articles = []
    for url in RSS_URLS:
        try:
            feed = feedparser.parse(url)
            source = feed.feed.get("title", url)
            if "tartu.ee" in url:
                source = "Tartu Linnavalitsus"
            for entry in feed.entries[:30]:
                articles.append({
                    "source": source,
                    "title": entry.get("title", ""),
                    "summary": entry.get("summary", "")[:250],
                    "link": entry.get("link", "")
                })
        except Exception as e:
            print(f"Viga voo lugemisel {url}: {e}")
    return articles

def categorize_news(articles):
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    
    schema = {
        "Eesti uudised": {cat: [] for cat in ESTONIA_CATEGORIES},
        "Tartu uudised": {cat: [] for cat in TARTU_CATEGORIES}
    }
    schema["Eesti uudised"]["Poliitika"] = [{"title": "...", "summary": "...", "source": "...", "link": "..."}]

    instructions = [
        "Sorteeri allolevad uudised kahte rühma: 'Eesti uudised' ja 'Tartu uudised'.",
        f"Eesti uudised valdkonnad: {', '.join(ESTONIA_CATEGORIES)}.",
        f"Tartu uudised valdkonnad: {', '.join(TARTU_CATEGORIES)}.",
        "1. 'Eesti uudised' alla vali üleriigilised ja olulisemad päevauudised (kuni 10 uudist igasse valdkonda). 'Teadus' alla pane teadusuuringud, kosmos, tehnoloogia ja innovatsioon. 'Välismaailm' alla rahvusvahelised sündmused ja välispoliitika. 'Kultuur' alla teatri-, kirjandus-, kunsti-, muusika- ja filmivaldkonna sisulised uudised. 'Meelelahutus' alla seltskonna-, tele- ja elustiiliuudised (väldi labast klikimeediat).",
        "2. 'Tartu uudised' alla vali AINULT Tartu linna, Tartu maakonna (Elva, Kambja, Luunja, Nõo, Peipsiääre, Kastre vald) ja Tartuga otseselt seotud uudised, sh kõik olulised Tartu Linnavalitsuse teated (kuni 10 igasse valdkonda). 'Haridus' alla Tartu Ülikooli, Maaülikooli, koolide ja lasteaedade uudised. 'Liiklus' alla teetööd, ühistransport, liikluskorraldus ja liiklusõnnetused.",
        "3. Kui mõnes valdkonnas on vähem asjakohaseid uudiseid, pane ainult olemasolevad – ära lisa täitematerjali.",
        "4. Eemalda duplikaadid mõlema rühma sees ja kirjuta igale uudisele 1-2 lauseline selge kokkuvõte eesti keeles.",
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
    raw = get_raw_news()
    categorized = categorize_news(raw)
    
    output = {
        "updated_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
        "regions": categorized
    }
    
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
