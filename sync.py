import json,re,datetime,urllib.request,pathlib
from html.parser import HTMLParser
ROOT=pathlib.Path(__file__).parent
class Rows(HTMLParser):
 def __init__(self): super().__init__();self.rows=[];self.row=None;self.cell=None
 def handle_starttag(self,t,a):
  if t=='tr':self.row=[]
  if t in ('td','th') and self.row is not None:self.cell=[]
 def handle_data(self,d):
  if self.cell is not None:self.cell.append(d)
 def handle_endtag(self,t):
  if t in ('td','th') and self.cell is not None:self.row.append(''.join(self.cell).strip());self.cell=None
  if t=='tr' and self.row is not None:self.rows.append(self.row);self.row=None
RULES={'AI':r'\bAI\b|人工智慧','半導體':r'半導體|晶片','科技':r'科技|半導體|NASDAQ|那斯達克','電力基建':r'電力|基建|基礎建設','金融':r'金融|銀行','高股息':r'高股息|高息|高配息','ESG':r'ESG|永續','電動車':r'電動車','醫療生技':r'醫療|生技','綠能':r'綠能|潔淨能源|再生能源','航太衛星':r'航太|衛星','REITs':r'REIT|不動產','黃金原物料':r'黃金|原油|原物料|白銀','台灣':r'台灣|臺灣|台股|台50','美國':r'美國|美股|美債|NASDAQ|S&P|標普','日本':r'日本|日經','中國':r'中國|陸股|滬深','印度':r'印度','歐洲':r'歐洲','全球':r'全球','新興市場':r'新興市場','公債':r'公債|美債|國債','公司債':r'公司債|企業債','投資級債':r'投資級','非投資級債':r'非投資級|高收益債','特別股':r'特別股','短天期債':r'短天期|短債','長天期債':r'長天期|長債|20年'}
def classify(code,name,market):
 t=[market];suffix=code[-1]
 if suffix=='B':t+=['債券型']
 elif suffix=='U':t+=['期貨型']
 elif suffix in 'LR':t+=['槓桿反向']
 elif '平衡' in name:t+=['平衡型']
 elif suffix!='A' or re.search('台股|股票|股息|科技',name):t+=['股票型']
 if suffix=='A' or '主動' in name:t+=['主動式']
 t += [k for k,v in RULES.items() if re.search(v,name,re.I) and not(k=='投資級債' and '非投資級' in name)]
 if any(x in t for x in ['美國','日本','中國','印度','歐洲','全球','新興市場']):t+=['海外成分']
 return list(dict.fromkeys(t))
def sync():
 all=[]
 for mode,market in [(2,'上市'),(4,'上櫃')]:
  url=f'https://isin.twse.com.tw/isin/C_public.jsp?strMode={mode}'
  req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
  with urllib.request.urlopen(req,timeout=35) as r: raw=r.read().decode('cp950',errors='replace')
  p=Rows();p.feed(raw);found=[];section=''
  for row in p.rows:
   if len(row)==1:section=row[0];continue
   if len(row)<5:continue
   m=re.match(r'^(00\d{2,4}[A-Z]?)\s+(.+)$',row[0])
   if not m or not ('ETF' in section.upper() or '指數股票型' in section or '主動式' in section):continue
   code,name=m.groups();date=row[2].replace('/','-')
   if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',date):date=None
   found.append(dict(code=code,name=name,market=market,listed=date,tags=classify(code,name,market),index='',classification='名稱及代號初步推定'))
  if len(found)<(50 if mode==2 else 20):raise RuntimeError(f'{market}清單異常：{len(found)} 檔；保留舊資料')
  all+=found
 if len({e['code'] for e in all})!=len(all):raise RuntimeError('代號重複')
 path=ROOT/'etfs.json';old=json.loads(path.read_text()) if path.exists() else {};removed=[e for e in old.get('etfs',[]) if e['code'] not in {x['code'] for x in all}]
 if old.get('etfs') and len(all)<len(old['etfs'])*.9:raise RuntimeError('清單跌幅異常，保留舊資料')
 archive={e['code']:e for e in old.get('removed',[])+removed}
 for e in all:archive.pop(e['code'],None)
 payload=dict(date=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),etfs=sorted(all,key=lambda e:e['code']),removed=list(archive.values()),source='TWSE ISIN 上市及上櫃清單')
 tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path);print(len(all),'ETFs')
if __name__=='__main__':sync()
