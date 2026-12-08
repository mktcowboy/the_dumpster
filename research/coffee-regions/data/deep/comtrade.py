import json,time,subprocess,os
m=json.load(open('m49.json')); out={}
if os.path.exists('comtrade.json'): out=json.load(open('comtrade.json'))
for k,code in m.items():
    if k in out and out[k].get('rows'): continue
    got=None
    for yr in (2024,2023,2022):
        u=f"https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode={code}&period={yr}&cmdCode=0901&flowCode=X&includeDesc=true"
        for t in range(3):
            r=subprocess.run(['curl','-s','-A','Mozilla/5.0',u],capture_output=True,text=True)
            try: d=json.loads(r.stdout); break
            except Exception: time.sleep(3); d=None
        time.sleep(1.2)
        if not d or not d.get('data'): continue
        rows=[x for x in d['data'] if x.get('motCode')==0 and x.get('customsCode')=='C00' and x.get('partner2Code')==0]
        if rows: got={'year':yr,'rows':[{'p':x['partnerDesc'],'pc':x['partnerCode'],'kg':x.get('netWgt'),'usd':x.get('primaryValue')} for x in rows]}; break
    out[k]=got or {'rows':[]}
    print(k, got and got['year'], got and len(got['rows']))
    json.dump(out,open('comtrade.json','w'))
