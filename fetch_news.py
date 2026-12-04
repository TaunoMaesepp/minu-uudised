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
       - "Teadus" alla pane teadusuuringud, teaduspõhised avastused, kosmos, tehnoloogia ja innovatsioon.
       - "Välismaailm" alla pane rahvusvahelised sündmused, välispoliitika, EL-i, NATO ja maailma olulised uudised.
       - "Kultuur" alla pane teatri-, kirjandus-, kunsti-, muusika- ja filmivaldkonna sisulised uudised.
       - "Meelelahutus" alla pane seltskonna-, tele-, meelelahutus- ja elustiiliuudised (väldi labast klikimeediat).
       - "Varia" alla pane olulised ühiskonna-, sisejulgeoleku-, keskkonna- ja elulised uudised, mis ei sobi teistesse kategooriatesse.
    2. "Tartu uudised" alla vali AINULT Tartu linna, Tartu maakonna (Elva, Kambja, Luunja, Nõo, Peipsiääre, Kastre vald) ja Tartuga otseselt seotud uudised (kuni 10 uudist igasse valdkonda).
       - "Teadus" alla pane Tartu teadlaste avastused, teadusprojektid ja teadusasutuste uudised.
       - "Haridus" alla pane Tartu Ülikooli, Eesti Maaülikooli, Tartu koolide, lasteaedade
