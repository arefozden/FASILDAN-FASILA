from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import os
root=Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
 def translate_path(self,path):
  if path.startswith('/FASILDAN-FASILA/'):
   path=path[len('/FASILDAN-FASILA'):]
  return super().translate_path(path)
os.chdir(root/'dist');print('http://127.0.0.1:4321/FASILDAN-FASILA/');ThreadingHTTPServer(('127.0.0.1',4321),Handler).serve_forever()
