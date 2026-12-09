import json, os, re, hashlib, smtplib, urllib.request
from html.parser import HTMLParser
from datetime import datetime, timezone
from pathlib import Path
from email.message import EmailMessage
class Extract(HTMLParser):
 def __init__(self): super().__init__(); self.parts=[]; self.skip=0
 def handle_starttag(self,t,a):
  if t in ('script','style'): self.skip+=1
 def handle_endtag(self,t):
  if t in ('script','style'): self.skip=max(0,self.skip-1)
 def handle_data(self,d):
  if not self.skip and d.strip(): self.parts.append(' '.join(d.split()))
p=Path('data.json'); data=json.loads(p.read_text()); changes=[]
for u in data['sources']:
 try:
  req=urllib.request.Request(u['url'],headers={'User-Agent':'TaiwanMastersWatch/1.0 admissions research'})
  with urllib.request.urlopen(req,timeout=20) as r: raw=r.read(3000000).decode(r.headers.get_content_charset() or 'utf-8',errors='replace')
  parser=Extract();parser.feed(raw)
  matches=[x[:500] for x in parser.parts if re.search(r'2027|admission|application|招生|申請|碩士',x,re.I)][:100]
  digest=hashlib.sha256('\n'.join(matches).encode()).hexdigest(); changed=bool(u.get('hash') and u['hash']!=digest)
  u.update(hash=digest,matches=matches,state='changed' if changed else 'scanned');u.pop('error',None)
  if changed: changes.append(u['name']+' '+u['url'])
 except Exception as e: u.update(state='error',error=str(e))
data['checked']=datetime.now(timezone.utc).isoformat();p.write_text(json.dumps(data,ensure_ascii=False,indent=2));Path('data.js').write_text('window.DATA='+json.dumps(data,ensure_ascii=False)+';')
if changes and os.getenv('SMTP_HOST') and os.getenv('ALERT_TO'):
 m=EmailMessage();m['Subject']='Taiwan admissions source changes — review required';m['From']=os.environ['SMTP_USER'];m['To']=os.environ['ALERT_TO'];m.set_content('\n'.join(changes)+'\nChanges are not confirmed application openings.');
 with smtplib.SMTP_SSL(os.environ['SMTP_HOST'],465,timeout=30) as s: s.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD']);s.send_message(m)
