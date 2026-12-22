from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote
import json, re, secrets, webbrowser, threading
ROOT=Path(__file__).resolve().parent
DEST=Path.home()/'Desktop'/'Design'
TOKEN=secrets.token_urlsafe(32)
class Handler(BaseHTTPRequestHandler):
 def reply(self,code,data,kind='application/json'):
  if isinstance(data,dict): data=json.dumps(data).encode()
  self.send_response(code); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(data)
 def valid(self): return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
 def do_GET(self):
  if not self.valid(): return self.reply(403,{'error':'Invalid host'})
  if self.path=='/': return self.reply(200,(ROOT/'index.html').read_text().replace('__LOCAL_TOKEN__',TOKEN).encode(),'text/html; charset=utf-8')
  if self.path=='/api/settings': return self.reply(200,{'folder':str(DEST)})
  self.reply(404,{'error':'Not found'})
 def do_POST(self):
  if not self.valid() or self.headers.get('X-Workshop-Token')!=TOKEN or self.headers.get('Origin')!=f'http://127.0.0.1:{self.server.server_port}': return self.reply(403,{'error':'Unauthorized'})
  if self.path!='/api/save': return self.reply(404,{'error':'Not found'})
  try:
   n=int(self.headers.get('Content-Length','0')); name=self.headers.get('X-Filename','image.png'); name=unquote(name); name=re.sub(r'[^A-Za-z0-9._ -]','_',name).strip(' .')[:160]
   if not 0<n<=100*1024*1024: raise ValueError('Invalid file size')
   data=self.rfile.read(n); ext=Path(name).suffix.lower()
   if not ((ext=='.png' and data.startswith(b'\x89PNG\r\n\x1a\n')) or (ext in ('.jpg','.jpeg') and data.startswith(b'\xff\xd8'))): raise ValueError('Only PNG and JPEG images are supported')
   DEST.mkdir(parents=True,exist_ok=True)
   for i in range(10000):
    p=DEST/(name if i==0 else f'{Path(name).stem}-{i}{ext}')
    try:
     with p.open('xb') as f: f.write(data)
     break
    except FileExistsError: continue
   else: raise ValueError('Too many duplicate filenames')
   self.reply(200,{'path':str(p)})
  except (OSError,ValueError) as e: self.reply(400,{'error':str(e)})
if __name__=='__main__':
 server=ThreadingHTTPServer(('127.0.0.1',8765),Handler); url=f'http://127.0.0.1:{server.server_port}/'; print('Workshop:',url,'\nSaving to:',DEST,flush=True); threading.Timer(.5,lambda:webbrowser.open(url)).start(); server.serve_forever()
