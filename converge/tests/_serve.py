"""Shared helper: copy a source page with the CSP meta stripped (copy only), serve it on 127.0.0.1, yield a URL."""
import os, re, shutil, subprocess, sys, tempfile, time, socket, contextlib

sys.dont_write_bytecode = True  # importing the builder module must not leave builder/__pycache__ behind
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'builder'))
from vendor_inline import expand_source  # noqa: E402  the build's own vendor-marker expansion


def expanded_copy(src, name='page.html'):
    """Write the source page with its vendor markers expanded (real CSP kept, pins updated) to a new temp folder; return the file path."""
    d = tempfile.mkdtemp(prefix='ctest_')
    path = os.path.join(d, name)
    open(path, 'w', newline='', encoding='utf-8').write(expand_source(src))
    return path

@contextlib.contextmanager
def served(src, port=8838, name='page.html'):
    d = tempfile.mkdtemp(prefix='ctest_')
    raw = expand_source(src)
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
