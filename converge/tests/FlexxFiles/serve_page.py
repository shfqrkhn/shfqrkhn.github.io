"""Copy a page, strip the CSP meta in the copy only, serve it on a fixed port (127.0.0.1)."""
import os, re, sys, threading, functools, http.server, socketserver, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from _serve import expand_source  # noqa: E402

def prepare(src, port, name="page.html"):
    workdir = tempfile.mkdtemp(prefix="pg_")
    s = expand_source(src)
    s = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', '', s)
    open(os.path.join(workdir, name), 'w', newline='', encoding='utf-8').write(s)
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("127.0.0.1", port), functools.partial(Q, directory=workdir))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{port}/{name}"
