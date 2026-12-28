import os
import json
import time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from rag import Index, answer, infer

DEMO = {
    '01 · Settlement.md': 'Gateway timeout policy P02. When a payment times out, check the provider settlement status before a retry. If the result remains uncertain, escalate to operations. Never submit another capture while settlement is unknown.',
    '02 · Access control.md': 'Access policy A07. Temporary admin access expires after 30 minutes. Each request requires approval by two different reviewers and an incident reference.',
    '03 · Event replay.md': 'Replay policy K11. Duplicate Kafka events with the same event ID and payload are ignored. A conflicting payload is quarantined for manual review. Retain the original record.',
}
PORT = int(os.getenv('PORT','8767'))


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send(self,data,code=200):
        html = isinstance(data,bytes)
        content = data if html else json.dumps(data).encode()
        self.send_response(code)
        self.send_header('Content-Type',('text/html' if html else 'application/json')+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(content)))
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(content)

    def state(self):
        return dict(docs=index.docs(),storage='PostgreSQL · pgvector' if index.pg else 'SQLite',
                    model='MLX' if os.getenv('MLX_MODEL') else 'Evidence only')

    def allowed(self):
        return self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'

    def do_GET(self):
        if not self.allowed():return self.send({},403)
        if self.path=='/':return self.send(Path(__file__).with_name('index.html').read_bytes())
        if self.path=='/state':return self.send(self.state())
        self.send({},404)

    def do_POST(self):
        if not self.allowed() or self.headers.get('X-Lab')!='1':
            return self.send({},403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<=n<=2000000:return self.send(dict(error='Maximum upload is 2 MB.'),413)
            data=self.rfile.read(n)
            if self.path=='/upload':
                from urllib.parse import unquote
                name=unquote(self.headers['X-Name'])
                added=index.add(name,data)
                return self.send(dict(**self.state(),duplicate=not added))
            if self.path=='/demo':
                for name,text in DEMO.items():index.add(name,text.encode())
            elif self.path=='/remove':
                index.delete(json.loads(data)['id'])
            elif self.path=='/ask':
                q=json.loads(data)['q']
                if not isinstance(q,str) or not 1<=len(q.strip())<=500:raise ValueError()
                start=time.monotonic()
                result=answer(index,q,infer if os.getenv('MLX_MODEL') else None)
                return self.send(dict(**result,ms=round(1000*(time.monotonic()-start))))
            else:return self.send({},404)
            self.send(self.state())
        except Exception:
            self.send(dict(error='Check the request. Use a readable PDF, UTF-8 TXT or MD file under 2 MB.'),400)


if __name__=='__main__':
    os.umask(0o077)
    index=Index(dsn=os.getenv('RAG_DSN'))
    print(f'http://127.0.0.1:{PORT}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()
