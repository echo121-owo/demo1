"""Run python3 TAMP/https.py to preview only the finished walking map."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import socket
import ssl
import subprocess

root = Path(__file__).resolve().parent
page = root.parent / 'Sub_Page/mail_send_tool/mail_send_tool_main.html'
private = root / '.local'
private.mkdir(mode=0o700, exist_ok=True)
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.connect(('192.0.2.1', 80))
    ip = s.getsockname()[0]
cert = private / f'{ip}.crt'
key = private / f'{ip}.key'
if not (cert.exists() and key.exists()) or subprocess.run(
        ['openssl', 'x509', '-in', cert, '-checkend', '86400', '-noout'],
        stdout=subprocess.DEVNULL).returncode:
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'ec',
                    '-pkeyopt', 'ec_paramgen_curve:P-256', '-nodes',
                    '-keyout', key, '-out', cert, '-days', '90',
                    '-subj', f'/CN={ip}', '-addext', 'basicConstraints=critical,CA:FALSE',
                    '-addext', 'extendedKeyUsage=serverAuth',
                    '-addext', f'subjectAltName=IP:{ip},IP:127.0.0.1,DNS:localhost'], check=True)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split('?')[0] not in ('/', '/'+page.name, '/Sub_Page/mail_send_tool/'+page.name):
            return self.send_error(404)
        data = page.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

server = ThreadingHTTPServer(('0.0.0.0', 8443), Handler)
tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
tls.load_cert_chain(cert, key)
server.socket = tls.wrap_socket(server.socket, server_side=True)
print(f'https://{ip}:8443/', flush=True)
server.serve_forever()
