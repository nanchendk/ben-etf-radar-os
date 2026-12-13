"""Daily official quotes; keep prior observations on source errors."""
import json, urllib.request, pathlib, datetime, math
ROOT=pathlib.Path(__file__).parent
def fetch(url):
 req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'})
 with urllib.request.urlopen(req,timeout=45) as r:return json.loads(r.read())
def number(v):
 try:
  x=float(str(v).replace(',','').replace('%','').strip())
  return x if math.isfinite(x) else None
 except (ValueError,TypeError):return None
def date(v):
 s=str(v or '').replace('/','').replace('-','').strip()
 try:
  if len(s)==7:s=str(int(s[:3])+1911)+s[3:]
  return datetime.datetime.strptime(s,'%Y%m%d').date().isoformat() if len(s)==8 else None
 except ValueError:return None
def run():
 master=json.loads((ROOT/'etfs.json').read_text())
 path=ROOT/'daily.json'
 result=json.loads(path.read_text()) if path.exists() else {'quotes':{},'nav':{}}
 codes={e['code']:e['market'] for e in master['etfs']}
 status={}; successes=0
 feeds=[('上市','https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL','Code','ClosingPrice','TradeVolume','Date','Change'),('上櫃','https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes','SecuritiesCompanyCode','Close','TradingShares','Date','Change')]
 for market,url,code,close,vol,day,change in feeds:
  try:
   rows=fetch(url); updates={}
   for row in rows:
    c=str(row.get(code,'')).strip()
    if codes.get(c)!=market:continue
    p=number(row.get(close));d=date(row.get(day));v=number(row.get(vol))
    if p is None or p<=0 or not d:continue
    # No date is inferred from retrieval time.
    updates[c]={'price':p,'volume':v/1000 if v is not None else None,'quoteDate':d,'change':number(row.get(change))}
   if len(updates)<10:raise ValueError('Insufficient matched ETF quotes')
   for c,entry in updates.items():
    prev=result['quotes'].get(c,{})
    if not prev.get('quoteDate') or (entry['quoteDate'] and entry['quoteDate']>=prev['quoteDate']):result['quotes'][c]=entry
   status[market]={'count':len(updates),'ok':True};successes+=1
  except Exception as e:status[market]={'ok':False,'error':type(e).__name__};print(market,e)
 try:
  payload=fetch('https://mis.twse.com.tw/stock/data/all_etf.txt')
  rows=payload.get('msgArray',[])+[row for group in payload.get('a1',[]) for row in group.get('msgArray',[])]
  updates={}
  for row in rows:
   c=str(row.get('a','')).strip()
   if c not in codes:continue
   nav=number(row.get('h')); est=number(row.get('f'));d=date(row.get('i'))
   if not d or not any(x is not None and x>0 for x in (nav,est)):continue
   updates[c]={'priorNav':nav if nav and nav>0 else None,'estimatedNav':est if est and est>0 else None,'estimatedPremium':number(row.get('g')) if est and est>0 else None,'disclosureDate':d,'disclosureTime':str(row.get('j',''))}
  if len(updates)<10:raise ValueError('Insufficient matched NAV disclosures')
  for c,e in updates.items():
   if e['disclosureDate']>=result['nav'].get(c,{}).get('disclosureDate',''):result['nav'][c]=e
  status['NAV']={'ok':True,'count':len(updates)};successes+=1
 except Exception as e:status['NAV']={'ok':False,'error':type(e).__name__};print('NAV',e)
 if not successes:raise RuntimeError('No successful daily data source; previous data retained')
 # Store observations by actual source date, not the execution date.
 history=result.setdefault('history',{})
 for group,datekey in [('quotes','quoteDate'),('nav','disclosureDate')]:
  for c,entry in result[group].items():
   d=entry.get(datekey)
   if d:history.setdefault(c,{}).setdefault(d,{}).update({group:entry})
 result['status']=status;result['retrievedAt']=datetime.datetime.now(datetime.timezone.utc).isoformat()
 for group in ('quotes','nav'):
  result[group]={c:v for c,v in result[group].items() if c in codes}
 tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path)
 print(status)
if __name__=='__main__':run()
