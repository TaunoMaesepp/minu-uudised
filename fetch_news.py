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
    "https://www.err.ee/rss/kategooria/valismaa",
    "https://www.err.ee/rss/kategooria/tartu",
    "https://www.postimees.ee/rss",
    "https://tartu.postimees.ee/rss",
    "https://feeds.feedburner.com/delfiuudised",
    "https://digi.geenius.ee/feed/",
    "https://arileht.delfi.ee/rss"
]

ESTONIA_CATEGORIES = [
    "Poliitika",
    "Majandus",
    "Tehnoloogia",
    "Teadus & tehnika",
    "Kaitsetööstus",
    "Välispoliitika",
    "Kultuur",
    "Sport",
    "Varia"
]

TARTU_CATEGORIES = [
    "Poliitika",
    "Majandus",
    "Tehnoloogia",
    "Kaitsetööstus",
    "Haridus",
    "Kultuur",
    "Liiklus",
    "Sport",
    "Varia"
]

def get_raw_news():
    articles = []
    for url in RSS_URLS:
        try:
            feed = feedparser.parse(url)
            source = feed.feed.get("title", url)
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
    
    prompt = f"""
    Siin on nimekiri viimastest Eesti ja Tartu uudistest:
    {json.dumps(articles, ensure_ascii=False)}

    Sinu ülesanne on sorteerida uudised kahte suurde rühma: "Eesti uudised" ja "Tartu uudised", järgmistesse valdkondadesse:
    - "Eesti uudised" valdkonnad: {", ".join(ESTONIA_CATEGORIES)}
    - "Tartu uudised" valdkonnad: {", ".join(TARTU_CATEGORIES)}

    Reeglid:
    1. "Eesti uudised" alla vali üleriigilised ja olulisemad päevauudised (kuni 10 uudist igasse valdkonda).
       - "Välispoliitika" alla pane rahvusvahelised suhted, EL-i, NATO ja maailmapoliitika olulised uudised.
       - "Teadus & tehnika" alla pane teadusuuringud, kosmos, inseneeria, teaduspõhised avastused ja uued tehnoloogiad.
       - "Kultuur" alla pane teatri-, muusika-, kirjandus-, filmi- ja kunstiuudised.
    2. "Tartu uudised" alla vali AINULT Tartu linna, Tartu maakonna (Elva, Kambja, Luunja, Nõo, Peipsiääre, Kastre vald) ja Tartuga otseselt seotud uudised (kuni 10 uudist igasse valdkonda).
       - "Haridus" alla pane Tartu Ülikooli, Eesti Maaülikooli, Tartu koolide, lasteaedade ja hariduselu uudised.
       - "Kultuur" alla pane Vanemuise, Tartu muuseumide, kontsertide, festivalide ja kohaliku kultuurielu uudised.
       - "Liiklus" alla pane Tartu ja Tartumaa teetööd, ühistransport, liikluskorralduse muudatused, kergliiklusteed ja liiklusõnnetused.
    3. Kui mõnes valdkonnas (eriti Tartu uudiste all) on vähem asjakohaseid uudiseid, pane ainult need, mis tõesti olemas on – ära lisa täitematerjali.
    4. Eemalda duplikaadid mõlema rühma sees: kui mitu portaali kirjutab samast sündmusest, vali kõige sisukam versioon.
    5. Kirjuta igale uudisele 1-2 lauseline selge ja neutraalne kokkuvõte eesti keeles.
    6. Tagasta ainult puhas JSON-objekt (ilma markdowni ```json märgenditeta) täpselt sellisel kujul:
       {{
         "Eesti uudised": {{
           "Poliitika": [{{"title": "...", "summary": "...", "source": "...", "link": "..."}}],
           "Majandus": [],
           "Tehnoloogia": [],
           "Teadus & tehnika": [],
           "Kaitsetööstus": [],
           "Välispoliitika": [],
           "Kultuur": [],
           "Sport": [],
           "Varia": []
         }},
         "Tartu uudised": {{
           "Poliitika": [],
           "Majandus": [],
           "Tehnoloogia": [],
           "Kaitsetööstus": [],
           "Haridus": [],
           "Kultuur": [],
           "Liiklus": [],
           "Sport": [],
           "Varia": []
         }}
       }}
    """

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
            )
            text = response.text.strip()
            if text.startswith("```json"):
                text = text[7:-3].strip()
            elif text.startswith("```"):
                text = text[3:-3].strip()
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
