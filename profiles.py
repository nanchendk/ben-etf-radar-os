"""Official TWSE fund profiles (monthly open data)."""
import json,pathlib,datetime
from daily import fetch,date
from sync import classify
ROOT=pathlib.Path(__file__).parent
URL='https://openapi.twse.com.tw/v1/opendata/t187ap47_L'
def run():
 master=json.loads((ROOT/'etfs.json').read_text())
 codes={e['code']:e for e in master['etfs']}
 rows=fetch(URL)
 path=ROOT/'profiles.json'
 old=json.loads(path.read_text()) if path.exists() else {}
 profiles=old.get('profiles',{})
 updates={}
 for row in rows:
  c=str(row.get('基金代號','')).strip()
  if c not in codes:continue
  def val(k):
   v=str(row.get(k) or '').strip()
   return v if v not in ('','-','--','無','不適用') else None
  index=val('標的指數/追蹤指數名稱')
  typ=val('基金類型')
  tags=classify(c,codes[c]['name']+' '+(index or '')+' '+(typ or ''),codes[c]['market'])
  if val('是否包含國外成分股')=='是':tags=list(dict.fromkeys(tags+['海外成分']))
  if val('是否包含國外成分股')=='否':tags=[t for t in tags if t!='海外成分']
  updates[c]={k:v for k,v in dict(index=index,fundType=typ,manager=val('基金經理人'),inception=date(val('成立日期')),benchmark=val('績效指標中文名稱'),profileDate=date(val('出表日期')),fullName=val('基金中文名稱'),profileTags=tags,profileSource=URL).items() if v is not None}
 if len(updates)<50:raise RuntimeError('Insufficient fund profiles; preserve prior snapshot')
 profiles.update(updates)
 result=dict(retrievedAt=datetime.datetime.now(datetime.timezone.utc).isoformat(),count=len(updates),profiles=profiles,source=URL)
 tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path)
 print('Fund profiles:',len(updates))
if __name__=='__main__':run()
