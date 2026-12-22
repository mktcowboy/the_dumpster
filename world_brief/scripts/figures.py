"""FX key figures (USD rate at window start vs latest) from official/free feeds:
ECB reference rates via Frankfurter, Bank of Russia (CBR) daily XML, National Bank of Ukraine JSON. Output run/figures.json"""
import json, os, sys, re, requests
sys.path.insert(0, os.path.dirname(__file__)); from config import WINDOW
from datetime import date
FRANKFURTER_PAGE = 'https://frankfurter.dev/providers/ecb/'
RUN = os.path.join(os.path.dirname(__file__), '..', 'run')
a, b = WINDOW; out = {}
CUR = {'cn': ('CNY', 'yuan'), 'in': ('INR', 'rupees'), 'jp': ('JPY', 'yen'), 'de': ('EUR', 'euros'), 'fr': ('EUR', 'euros'), 'gb': ('GBP', 'pounds'), 'br': ('BRL', 'reais'), 'il': ('ILS', 'shekels')}
try:
    url = f'https://api.frankfurter.dev/v1/{a}..{b}?base=USD&symbols=' + ','.join(sorted({c for c, _ in CUR.values()}))
    j = requests.get(url, timeout=30).json(); ds = sorted(j['rates'])
    for k, (c, nm) in CUR.items():
        v0, v1 = j['rates'][ds[0]][c], j['rates'][ds[-1]][c]
        out[k] = dict(text=f'$1 = {v1:,.4g} {nm} ({c}) on {ds[-1]}, vs {v0:,.4g} on {ds[0]} ({(v1/v0-1)*100:+.1f}%; a rise means a weaker {c})',
                      source='ECB reference rates via Frankfurter', url=FRANKFURTER_PAGE)
    eur0, eur1 = j['rates'][ds[0]]['EUR'], j['rates'][ds[-1]]['EUR']
    out['us'] = dict(text=f'Dollar vs euro: €1 = ${1/eur1:.4f} on {ds[-1]}, vs ${1/eur0:.4f} on {ds[0]} ({(eur0/eur1-1)*100:+.1f}% for the euro)', source='ECB reference rates via Frankfurter', url=FRANKFURTER_PAGE)
except Exception as e: print('frankfurter', e)
def cbr(d):
    r = requests.get(f'https://www.cbr.ru/scripts/XML_daily.asp?date_req={d.strftime("%d/%m/%Y")}', timeout=30)
    t = r.content.decode('cp1251'); dt = re.search(r'Date="([^"]+)"', t).group(1)
    v = float(re.search(r'<CharCode>USD</CharCode>.*?<Value>([\d,]+)</Value>', t, re.S).group(1).replace(',', '.')); return dt, v
try:
    (d0, v0), (d1, v1) = cbr(date.fromisoformat(a)), cbr(date.fromisoformat(b))
    out['ru'] = dict(text=f'Bank of Russia official rate: $1 = {v1:.2f} rubles ({d1}), vs {v0:.2f} ({d0}), {(v1/v0-1)*100:+.1f}%', source='Bank of Russia', url='https://www.cbr.ru/eng/currency_base/daily/')
except Exception as e: print('cbr', e)
def nbu(d):
    j = requests.get(f'https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?valcode=USD&date={d.replace("-", "")}&json', timeout=30).json()[0]; return j['exchangedate'], j['rate']
try:
    (d0, v0), (d1, v1) = nbu(a), nbu(b)
    out['ua'] = dict(text=f'National Bank of Ukraine official rate: $1 = {v1:.2f} hryvnias ({d1}), vs {v0:.2f} ({d0}), {(v1/v0-1)*100:+.1f}%', source='National Bank of Ukraine', url='https://bank.gov.ua/en/markets/exchangerates')
except Exception as e: print('nbu', e)
json.dump(out, open(f'{RUN}/figures.json', 'w'), indent=1, ensure_ascii=False)
for k, v in out.items(): print(k, v['text'])
