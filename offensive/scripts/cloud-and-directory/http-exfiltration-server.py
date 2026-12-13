import http.server
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        l = int(self.headers.get('Content-Length',0))
        body = self.rfile.read(l).decode(errors='replace')
        line = 'PATH: ' + self.path + '\nBODY:\n' + body + '\n---\n'
        print(line)
        open('exfil.txt','a').write(line)
        self.send_response(200); self.end_headers()
    def do_GET(self):
        line = 'GET: ' + self.path + '\n---\n'
        print(line)
        open('exfil.txt','a').write(line)
        self.send_response(200); self.end_headers()
http.server.HTTPServer(('',80),H).serve_forever()
