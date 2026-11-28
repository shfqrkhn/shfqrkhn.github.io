"""Shared helper: copy a source page with the CSP meta stripped (copy only), serve it on 127.0.0.1, yield a URL."""
import os, re, shutil, subprocess, sys, tempfile, time, socket, contextlib

@contextlib.contextmanager
def served(src, port=8838, name='page.html'):
    d = tempfile.mkdtemp(prefix='ctest_')
    raw = open(src, newline='', encoding='utf-8').read()
    raw = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>', '', raw)
    open(os.path.join(d, name), 'w', newline='', encoding='utf-8').write(raw)
    p = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=d,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        with contextlib.suppress(OSError):
            socket.create_connection(('127.0.0.1', port), 0.2).close(); break
        time.sleep(0.1)
    try:
        yield 'http://127.0.0.1:%d/%s' % (port, name)
    finally:
        p.terminate(); p.wait(); shutil.rmtree(d, ignore_errors=True)

class R:
    def __init__(s): s.f = 0; s.n = 0
    def ok(s, cond, msg, extra=''):
        s.n += 1
        if not cond: s.f += 1
        print(('PASS ' if cond else 'FAIL ') + msg + ((' | ' + str(extra)) if extra and not cond else ''))
    def done(s):
        print('%d checks, %d failed' % (s.n, s.f)); sys.exit(1 if s.f else 0)
