"""World Brief configuration: countries, aliases, queries, publisher feeds."""
CORE = [
 # key, name, flag, aliases (must appear in title/summary for relevance), gnews query term
 ("us","United States","🇺🇸",["U.S.","US ","United States","America","Trump","Washington","White House","Congress","Senate","Pentagon","Fed "],'("United States" OR U.S. OR Trump OR Congress)'),
 ("cn","China","🇨🇳",["China","Chinese","Beijing","Xi ","Xi Jinping","Taiwan","Hong Kong","yuan"],'(China OR Beijing OR "Xi Jinping")'),
 ("ru","Russia","🇷🇺",["Russia","Russian","Moscow","Kremlin","Putin","ruble","rouble"],'(Russia OR Kremlin OR Putin)'),
 ("in","India","🇮🇳",["India","Indian","Delhi","Modi","rupee","Mumbai","RBI"],'(India OR Modi OR "New Delhi")'),
 ("jp","Japan","🇯🇵",["Japan","Japanese","Tokyo","yen","BOJ","Bank of Japan","Takaichi"],'(Japan OR Tokyo)'),
 ("de","Germany","🇩🇪",["Germany","German","Berlin","Merz","Wadephul","Bundestag","Bundesbank","AfD"],'(Germany OR Berlin OR Merz)'),
 ("fr","France","🇫🇷",["France","French","Paris","Macron","Le Pen","Lecornu","Élysée"],'(France OR Paris OR Macron)'),
 ("gb","United Kingdom","🇬🇧",["UK","U.K.","Britain","British","London","Starmer","England","Scotland","Wales","Bank of England","Reform UK","sterling","Burnham","Badenoch","Farage","Downing Street","No 10","Westminster","Labour","Tories"],'(UK OR Britain OR Starmer)'),
 ("br","Brazil","🇧🇷",["Brazil","Brazilian","Lula","Bolsonaro","Brasília","Brasilia","Sao Paulo","São Paulo","Rio de Janeiro"],'(Brazil OR Lula OR Bolsonaro)'),
 ("sa","Saudi Arabia","🇸🇦",["Saudi","Riyadh","Jeddah","Dammam","Aramco","MBS","bin Salman"],'("Saudi Arabia" OR Saudi OR Riyadh)'),
 ("il","Israel","🇮🇱",["Israel","Israeli","Netanyahu","Gaza","West Bank","IDF","Jerusalem","Tel Aviv","Knesset"],'(Israel OR Netanyahu OR Gaza)'),
 ("ua","Ukraine","🇺🇦",["Ukraine","Ukrainian","Kyiv","Zelensky","Zelenskyy","hryvnia","Kharkiv","Odesa"],'(Ukraine OR Kyiv OR Zelensky)'),
]
HOTSPOTS = [
 ("ir","Iran","🇮🇷",["Iran","Iranian","Tehran","IRGC","Revolutionary Guard","Hormuz","Khamenei","Pezeshkian"],'(Iran OR Tehran OR "Revolutionary Guard" OR Hormuz)',
  "Iranian attacks on oil tankers in and beyond the Strait of Hormuz escalated, with Tehran saying it had begun to break the U.S. naval blockade, while Qatar continued mediation between Washington and Tehran."),
 ("ph","Philippines","🇵🇭",["Philippines","Philippine","Filipino","Duterte","Manila","Marcos"],'(Philippines OR Duterte OR Manila)',
  "The Philippine Senate convicted Vice President Sara Duterte in her impeachment trial, removing her from office and barring her from public office."),
 ("co","Colombia","🇨🇴",["Colombia","Colombian","Bogotá","Bogota","de la Espriella","FARC","Cauca"],'(Colombia OR Colombian OR "de la Espriella")',
  "A wave of violence hit Colombia, including a gunmen attack that killed at least 14 in the southwest and deadly drone attacks on soldiers, while President de la Espriella severed ties with Cuba and Nicaragua."),
 ("cu","Cuba","🇨🇺",["Cuba","Cuban","Havana","Díaz-Canel","Diaz-Canel"],'(Cuba OR Cuban OR Havana)',
  "The U.S. escalated pressure on Cuba's leadership amid reports of military planning for a potential operation, while Havana pardoned more than 700 prisoners and Colombia cut diplomatic ties."),
]

# Story caps: each core country gets ITEMS_CORE; all of that week's hot spots share ITEMS_HOTSPOTS_TOTAL (split evenly, strongest first).
ITEMS_CORE = 20
ITEMS_HOTSPOTS_TOTAL = 20

def story_quota(n):
    """Scale the 7/6/7 Politics / Economy / Security split to n items."""
    if n <= 0:
        return {"pol": 0, "eco": 0, "sec": 0}
    weights = [("pol", 7), ("eco", 6), ("sec", 7)]
    raw = {k: (w * n) / 20 for k, w in weights}
    base = {k: int(raw[k]) for k, _ in weights}
    rem = n - sum(base.values())
    order = sorted(weights, key=lambda kw: raw[kw[0]] - base[kw[0]], reverse=True)
    for k, _ in order[:rem]:
        base[k] += 1
    return base

TOPICS = {
 "pol": '(government OR election OR president OR "prime minister" OR minister OR parliament OR court OR protest OR diplomacy)',
 "eco": '(economy OR economic OR inflation OR "central bank" OR currency OR GDP OR markets OR stocks OR trade OR tariffs OR oil OR budget OR rates)',
 "sec": '(military OR attack OR war OR security OR missile OR drone OR police OR killed OR troops OR defence OR defense)',
 "top": '',
}
# Window: set WB_END (YYYY-MM-DD, default today in Central time) and WB_DAYS (default 7, the weekly routine).
import os as _os
from datetime import date as _date, timedelta as _td, datetime as _dt
from zoneinfo import ZoneInfo as _Z
_end = _date.fromisoformat(_os.environ['WB_END']) if _os.environ.get('WB_END') else _dt.now(_Z('America/Chicago')).date()
DAYS = int(_os.environ.get('WB_DAYS', '7'))
_start = _end - _td(days=DAYS)
WINDOW = (_start.isoformat(), _end.isoformat())   # inclusive Central-time dates
GN_DATE = f" after:{(_start - _td(days=1)).isoformat()} before:{(_end + _td(days=1)).isoformat()}"

# Publisher RSS feeds (these carry their own summaries). country key -> list, '*' = scan for any country.
FEEDS = {
 "*": [
  ("BBC News","https://feeds.bbci.co.uk/news/world/rss.xml"),
  ("BBC News","https://feeds.bbci.co.uk/news/business/rss.xml"),
  ("BBC News","https://feeds.bbci.co.uk/news/world/asia/rss.xml"),
  ("BBC News","https://feeds.bbci.co.uk/news/world/europe/rss.xml"),
  ("BBC News","https://feeds.bbci.co.uk/news/world/middle_east/rss.xml"),
  ("BBC News","https://feeds.bbci.co.uk/news/world/africa/rss.xml"),
  ("BBC News","https://feeds.bbci.co.uk/news/world/latin_america/rss.xml"),
  ("BBC News","https://feeds.bbci.co.uk/news/world/us_and_canada/rss.xml"),
  ("Al Jazeera","https://www.aljazeera.com/xml/rss/all.xml"),
  ("DW","https://rss.dw.com/rdf/rss-en-world"),
  ("DW","https://rss.dw.com/rdf/rss-en-bus"),
  ("DW","https://rss.dw.com/rdf/rss-en-eu"),
  ("France 24","https://www.france24.com/en/rss"),
  ("NPR","https://feeds.npr.org/1004/rss.xml"),
 ],
 "us": [("NPR","https://feeds.npr.org/1001/rss.xml"),("The Guardian","https://www.theguardian.com/us-news/rss"),("BBC News","https://feeds.bbci.co.uk/news/world/us_and_canada/rss.xml")],
 "cn": [("The Guardian","https://www.theguardian.com/world/china/rss"),("SCMP","https://www.scmp.com/rss/4/feed"),("SCMP","https://www.scmp.com/rss/91/feed")],
 "ru": [("The Guardian","https://www.theguardian.com/world/russia/rss"),("The Moscow Times","https://www.themoscowtimes.com/rss/news"),("Meduza","https://meduza.io/rss/en/all")],
 "in": [("The Guardian","https://www.theguardian.com/world/india/rss"),("The Hindu","https://www.thehindu.com/news/national/feeder/default.rss"),("The Hindu","https://www.thehindu.com/business/Economy/feeder/default.rss")],
 "jp": [("The Guardian","https://www.theguardian.com/world/japan/rss"),("The Japan Times","https://www.japantimes.co.jp/feed/"),("NHK World","https://www3.nhk.or.jp/rss/news/cat0.xml")],
 "de": [("The Guardian","https://www.theguardian.com/world/germany/rss"),("DW","https://rss.dw.com/rdf/rss-en-ger")],
 "fr": [("The Guardian","https://www.theguardian.com/world/france/rss"),("France 24","https://www.france24.com/en/france/rss")],
 "gb": [("The Guardian","https://www.theguardian.com/uk-news/rss"),("The Guardian","https://www.theguardian.com/politics/rss"),("BBC News","https://feeds.bbci.co.uk/news/uk/rss.xml"),("BBC News","https://feeds.bbci.co.uk/news/politics/rss.xml")],
 "br": [("The Guardian","https://www.theguardian.com/world/brazil/rss"),("Agência Brasil","https://agenciabrasil.ebc.com.br/en/rss/ultimasnoticias/feed.xml")],
 "sa": [("The Guardian","https://www.theguardian.com/world/saudiarabia/rss"),("Arab News","https://www.arabnews.com/cat/1/rss.xml"),("Arab News","https://www.arabnews.com/cat/3/rss.xml")],
 "il": [("The Guardian","https://www.theguardian.com/world/israel/rss"),("The Times of Israel","https://www.timesofisrael.com/feed/")],
 "ua": [("The Guardian","https://www.theguardian.com/world/ukraine/rss"),("The Kyiv Independent","https://kyivindependent.com/news-archive/rss/")],
 "ir": [("The Guardian","https://www.theguardian.com/world/iran/rss"),("Iran International","https://www.iranintl.com/en/feed")],
 "ye": [("The Guardian","https://www.theguardian.com/world/yemen/rss")],
 "sd": [("The Guardian","https://www.theguardian.com/world/sudan/rss"),("Radio Dabanga","https://www.dabangasudan.org/en/feed"),("Sudan Tribune","https://sudantribune.com/feed/")],
 "rs": [("The Guardian","https://www.theguardian.com/world/serbia/rss"),("Balkan Insight","https://balkaninsight.com/feed/")],
 "es": [("The Guardian","https://www.theguardian.com/world/spain/rss"),("El País","https://feeds.elpais.com/mrss-s/pages/ep/site/english.elpais.com/portada")],
 "id": [("The Guardian","https://www.theguardian.com/world/indonesia/rss")],
 "ht": [("The Guardian","https://www.theguardian.com/world/haiti/rss")],
 "bd": [("The Guardian","https://www.theguardian.com/world/bangladesh/rss")],
 "py": [("The Guardian","https://www.theguardian.com/world/paraguay/rss")],
 "pl": [("The Guardian","https://www.theguardian.com/world/poland/rss"),("DW","https://rss.dw.com/rdf/rss-en-eu")],
 "co": [("The Guardian","https://www.theguardian.com/world/colombia/rss")],
 "ng": [("The Guardian","https://www.theguardian.com/world/nigeria/rss")],
}
# Domains that block automated reads or are hard-paywalled: kept out of candidates.
BLOCKED = ["reuters.com","wsj.com","ft.com","bloomberg.com","nytimes.com","economist.com","washingtonpost.com","barrons.com","thetimes.co.uk","telegraph.co.uk","nikkei.com","haaretz.com","msn.com","yahoo.com","marketwatch.com","businessinsider.com","newsweek.com","foxnews.com","dailymail.co.uk","the-sun.com","thesun.co.uk","express.co.uk","mirror.co.uk"]
BLOCKED_SRC = ["Reuters","The Wall Street Journal","Financial Times","Bloomberg","Bloomberg.com","The New York Times","The Economist","The Washington Post","Barron's","The Times","The Telegraph","Nikkei Asia","Haaretz","MSN","Yahoo","Yahoo Finance","MarketWatch","Business Insider","Newsweek","Fox News","Daily Mail","The Sun","Express","Mirror","Investing.com","Seeking Alpha","Benzinga","GuruFocus","TradingView","Simply Wall St","AInvest","Moomoo","Yahoo News","Yahoo News UK","Fox Business","MSNBC News"]
SPORTS = ["football","soccer","cricket","rugby","tennis","nba","nfl","mlb","world series","formula 1","f1 ","grand prix","olympic","fifa","premier league","match","goal","striker","coach","tournament","golf","boxing","ufc","medal","squad","t20","odi","test series","wicket","championship","league","semifinal","quarterfinal","playoff","marathon","celebrity","movie","film","album","box office","recipe","horoscope"]
