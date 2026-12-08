#!/usr/bin/env python3
"""SSGMS table server.  The DM runs this on the laptop; everybody at the table opens the
address it prints (phones too, same Wi-Fi).  It serves the SSGMS tools from this folder and
keeps the table's shared files in .\\table\\ (one small JSON file per writer).

    python ssgms_table.py            (port 8777)
    python ssgms_table.py 8080

GET  /                   the Start hub
GET  /table/             {"name": modified-time-ms, ...}
GET  /table/<name>       that file
PUT  /table/<name>       save it
Everything under /table/ needs the table code the server prints (header X-Table-Code).
The DM's files (table, party, tonight, night) can be written only with the DM code.
Eight wrong codes from one device and that device waits five minutes.
Nothing leaves the house: there is no internet in this.  Python 3.8+, no installs."""
import json, os, re, sys, socket, random, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
ROOT = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(ROOT, 'table')
NAME = re.compile(r'^[a-z0-9][a-z0-9_-]{0,47}$')
PAGE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,80}\.html$')   # the tools, and nothing else (no .txt, no colon, no folders)
DEVICES = {'con', 'prn', 'aux', 'nul'} | {'com%d' % i for i in range(10)} | {'lpt%d' % i for i in range(10)}   # Windows device names
DM_FILES = {'table', 'party', 'tonight', 'night'}   # only the DM's code may write these
MAX = 1024 * 1024
MAX_FILES = 64            # a table needs about a dozen
TRIES, LOCK = 8, 300      # wrong codes from one address, then seconds it must wait
BAD = {}                  # address -> [count, locked-until, last wrong try]
CODE = os.environ.get('SSGMS_TABLE_CODE') or '%04d' % random.randint(0, 9999)
DM_CODE = os.environ.get('SSGMS_DM_CODE') or '%06d' % random.randint(0, 999999)

class H(BaseHTTPRequestHandler):
    server_version = 'SSGMSTable/0.4'
    timeout = 15              # a silent connection is dropped (NetRunner 5.3)
    def log_message(self, f, *a):
        if getattr(self, 'command', '') == 'PUT': sys.stderr.write('%s  %s\n' % (time.strftime('%H:%M:%S'), f % a))
    def send(self, code, body=b'', ctype='application/json'):
        if isinstance(body, str): body = body.encode('utf-8')
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store'); self.end_headers()
        if self.command != 'HEAD':
            try: self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): pass   # they left; nothing to say
    def code_ok(self, dm=False):
        ip = self.client_address[0]; now = time.time(); b = BAD.get(ip, [0, 0, 0])
        if b[1] > now:
            self.send(429, '{"error":"too many wrong codes; wait five minutes"}'); return False
        if b[0] and now - b[2] > LOCK: b = [0, 0, 0]          # old wrong tries are forgotten by time only
        given = self.headers.get('X-Table-Code', '')
        if given == DM_CODE:
            BAD.pop(ip, None); return True                    # only the DM code wipes the count (NetRunner 12)
        if given == CODE:
            if not dm: return True                            # a seated player: count neither raised nor wiped
            self.send(403, '{"error":"dm code needed"}'); return False
        b[0] += 1; b[2] = now
        if b[0] >= TRIES:
            b = [0, now + LOCK, now]; sys.stderr.write('%s  %s locked out for %d s (wrong code)\n' % (time.strftime('%H:%M:%S'), ip, LOCK))
        BAD[ip] = b
        self.send(403, '{"error":"wrong table code"}'); return False
    def table_name(self, path):
        n = path[len('/table/'):]
        if n.endswith('.json'): n = n[:-5]
        return n if NAME.match(n) and n not in DEVICES else None
    def do_GET(self):
        path = self.path.split('?')[0].split('#')[0]
        if path == '/table' or path.startswith('/table/'):
            if not self.code_ok(): return
        if path == '/table' or path == '/table/':
            out = {}
            for f in os.listdir(TABLE):
                if f.endswith('.json') and NAME.match(f[:-5]): out[f[:-5]] = int(os.path.getmtime(os.path.join(TABLE, f)) * 1000)
            return self.send(200, json.dumps(out))
        if path.startswith('/table/'):
            n = self.table_name(path)
            p = n and os.path.join(TABLE, n + '.json')
            if not p or not os.path.isfile(p): return self.send(404, '{"error":"no such table file"}')
            with open(p, 'rb') as f: return self.send(200, f.read())
        if path == '/': path = '/SSGMS_Start.html'
        rel = path.lstrip('/')
        p = os.path.join(ROOT, rel)
        if not PAGE.match(rel) or rel.split('.')[0].lower() in DEVICES or os.path.dirname(os.path.abspath(p)) != ROOT or not os.path.isfile(p):
            return self.send(404, 'Not here.', 'text/plain')
        with open(p, 'rb') as f: return self.send(200, f.read(), 'text/html; charset=utf-8')
    do_HEAD = do_GET
    def do_PUT(self):
        path = self.path.split('?')[0]
        n = self.table_name(path) if path.startswith('/table/') else None
        if not n: return self.send(400, '{"error":"bad name"}')
        if not self.code_ok(dm=n in DM_FILES): return
        try: size = int(self.headers.get('Content-Length', '0'))
        except ValueError: size = -1
        if size < 2 or size > MAX: return self.send(413, '{"error":"too big or empty"}')
        body = self.rfile.read(size)
        try: json.loads(body.decode('utf-8'))
        except Exception: return self.send(400, '{"error":"not JSON"}')
        if not os.path.isfile(os.path.join(TABLE, n + '.json')) and len([f for f in os.listdir(TABLE) if f.endswith('.json')]) >= MAX_FILES:
            return self.send(507, '{"error":"the table is full"}')
        tmp = os.path.join(TABLE, '.' + n + '.tmp')
        with open(tmp, 'wb') as f: f.write(body)
        os.replace(tmp, os.path.join(TABLE, n + '.json'))
        self.send(200, '{"ok":true}')

def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1)); return s.getsockname()[0]
    except Exception: return '127.0.0.1'
    finally: s.close()

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8777
    os.makedirs(TABLE, exist_ok=True)
    srv = ThreadingHTTPServer(('0.0.0.0', port), H)
    srv.daemon_threads = True
    _he = srv.handle_error
    srv.handle_error = lambda req, addr: None if isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, TimeoutError, socket.timeout)) else _he(req, addr)
    print('\n  SSGMS table is open.\n')
    print('  Everyone at the table opens:   http://%s:%d/SSGMS_Table.html' % (lan_ip(), port))
    print('  On this computer:              http://localhost:%d/SSGMS_Table.html' % port)
    print('  Table code (say it aloud):     %s' % CODE)
    print('  DM code (keep it to yourself): %s\n' % DM_CODE)
    print('  Close this window to close the table.  Files are kept in %s\n' % TABLE)
    try: srv.serve_forever()
    except KeyboardInterrupt: print('\n  Table closed.')
