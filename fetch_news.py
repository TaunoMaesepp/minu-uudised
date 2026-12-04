import feedparser
import json
import os
from datetime import datetime
from google import genai

RSS_URLS = [
    "https://www.err.ee/rss",
    "https://sport.err.ee/rss",
    "https://www.postimees.ee/rss",
    "https://feeds.feedburner.com/delfiuudised",
    "https://digi.geenius.ee/feed/",
    "https://arileht.delfi.ee/rss"
]

CATEGORIES = [
    "Poliitika",
    "Majandus",
    "Tehnoloogia",
    "Kaitsetööstus",
    "Sport",
    "Varia"
]

def get_raw_news():
    articles = []
    for url in RSS_URLS:
        try:
            feed = feedparser.parse(url)
            source = feed.feed.get("title", url)
            for entry in feed.entries[:25]:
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
    Siin on nimekiri viimastest Eesti uudistest:
    {json.dumps(articles, ensure_ascii=False)}

    Sinu ülesanne on sorteerida ja valida välja olulisemad Eesti päevauudised järgmistesse valdkondadesse:
    {", ".join(CATEGORIES)}

    Reeglid:
    1. Vali igasse valdkonda KUNI 10 kõige olulisemat päevauudist (kui mõnes valdkonnas on vähem olulisi uudiseid, pane ainult asjakohased, ära lisa täitematerjali).
    2. "Kaitsetööstus" alla pane uudised, mis puudutavad Eesti ja liitlaste kaitsetööstust, relvahankeid, kaitsetehnoloogiat ja julgeolekuinvesteeringuid.
    3. "Varia" alla pane olulised ühiskonna-, kultuuri-, teadus- ja elulised uudised, mis ei sobi teistesse kategooriatesse (välista kollane meedia, horoskoobid ja klikimagnetid).
    4. Eemalda duplikaadid: kui mitu portaali kirjutab samast sündmusest, vali kõige sisukam versioon.
    5. Kirjuta igale uudisele 1-2 lauseline selge ja neutraalne kokkuvõte eesti keeles.
    6. Tagasta ainult puhas JSON-objekt (ilma markdowni ```json märgenditeta), kus võtmeteks on täpselt need 6 valdkonna nime ja väärtuseks massiiv uudistest:
       {{
         "Poliitika": [
           {{"title": "...", "summary": "...", "source": "...", "link": "..."}}
         ],
         ...
       }}
    """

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

if __name__ == "__main__":
    raw = get_raw_news()
    categorized = categorize_news(raw)
    
    output = {
        "updated_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
        "categories": categorized
    }
    
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
