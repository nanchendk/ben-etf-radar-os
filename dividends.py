"""Official ETF distributions, with explicit source coverage."""
import json, datetime, pathlib, urllib.parse, math
from daily import fetch, date, number
ROOT=pathlib.Path(__file__).parent
def run():
 today=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).date()
 master=json.loads((ROOT/'etfs.json').read_text())
 codes={e['code']:e for e in master['etfs']}
 path=ROOT/'dividends.json'
 old=json.loads(path.read_text()) if path.exists() else {}
 saved={(r['code'],r['exDate']):r for r in old.get('records',[])}
 params=urllib.parse.urlencode(dict(stkNo='',startDate=f'{today.year-1}0101',endDate=f'{today.year+1}0331',response='json'))
 payload=fetch('https://www.twse.com.tw/rwd/zh/ETF/etfDiv?'+params)
 fields=payload.get('fields',[])
 def col(prefix):
  return next(i for i,f in enumerate(fields) if str(f).strip().startswith(prefix))
 ci,ei,pi,ai=[col(x) for x in ['證券代號','除息交易日','收益分配發放日','收益分配金額']]
 found={}
 for row in payload.get('data',[]):
  c=str(row[ci]).strip()
  if c not in codes:continue
  ex=date(row[ei]);pay=date(row[pi]);amount=number(row[ai])
  if not ex:continue
  found[(c,ex)]=dict(code=c,name=codes[c]['name'],market=codes[c]['market'],exDate=ex,payDate=pay,amount=amount,source='TWSE ETF etfDiv')
 if not found:raise RuntimeError('No valid ETF distribution records; previous data retained')
 saved.update(found)
 counts={m:sum(r['market']==m for r in found.values()) for m in ['上市','上櫃']}
 result=dict(retrievedAt=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='證交所來源；上櫃完整性未驗證',coverage=counts,records=sorted(saved.values(),key=lambda r:(r['exDate'],r['code']),reverse=True))
 tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path)
 print('Distribution records',len(found),counts)
if __name__=='__main__':run()
