import json,sys,subprocess,os
def sh(u,out=None):
    r=subprocess.run(['curl','-sSL','-A','Mozilla/5.0',u],capture_output=True); return r.stdout
os.makedirs('../data/gb', exist_ok=True)
def get(iso,lvl):
    out=f'../data/gb/{iso}_{lvl}.geojson'
    if os.path.exists(out) and os.path.getsize(out)>1000: return
    meta=json.loads(sh(f'https://www.geoboundaries.org/api/current/gbOpen/{iso}/{lvl}/'))
    b=sh(meta['gjDownloadURL']); open(out,'wb').write(b)
    print(iso,lvl,meta['boundaryYear'],meta['admUnitCount'],len(b),meta['boundaryLicense'],'|',meta['boundarySource'])
for a in sys.argv[1:]:
    iso,lvl=a.split(':')
    try: get(iso,lvl)
    except Exception as e: print('FAIL',a,e)
