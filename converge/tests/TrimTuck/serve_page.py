"""Copy a page, serve it on a fixed port (127.0.0.1). strip=True (default) removes the CSP meta in the copy only; strip=False keeps the page exactly as built."""
import os, re, threading, functools, http.server, socketserver, tempfile

def prepare(src, port, name="page.html", strip=True):
    workdir = tempfile.mkdtemp(prefix="pg_")
    s = open(src, newline='', encoding='utf-8').read()
    if strip:
        s = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', '', s)
    open(os.path.join(workdir, name), 'w', newline='', encoding='utf-8').write(s)
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("127.0.0.1", port), functools.partial(Q, directory=workdir))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{port}/{name}"
