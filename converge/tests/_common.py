"""Shared helpers for the storage harnesses. Run a test file directly: python test_<app>.py [--url URL]"""
import sys, argparse, json
from playwright.sync_api import sync_playwright

NO_STORAGE_EVENT = "(function(){var o=EventTarget.prototype.addEventListener;EventTarget.prototype.addEventListener=function(t,f,c){if(t==='storage')return;return o.call(this,t,f,c);};})();"
QUOTA = "()=>{Storage.prototype.setItem=function(){throw new DOMException('full','QuotaExceededError');};}"


class Rep:
    def __init__(s):
        s.rows = []

    def check(s, name, cond, info=''):
        s.rows.append((name, bool(cond), info))
        print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(info) if (info and not cond) else ''))

    def done(s):
        bad = [r for r in s.rows if not r[1]]
        print('%d/%d passed' % (len(s.rows) - len(bad), len(s.rows)))
        return 1 if bad else 0


def args(default):
    a = argparse.ArgumentParser()
    a.add_argument('--url', default=default)
    return a.parse_args()


def stale_page(ctx, url):
    """A tab that never hears storage events (simulates a stale tab)."""
    pg = ctx.new_page()
    pg.add_init_script(NO_STORAGE_EVENT)
    pg.goto(url)
    return pg


def ls(pg, k):
    return pg.evaluate("k=>localStorage.getItem(k)", k)


def keys(pg):
    return pg.evaluate("Object.keys(localStorage)")
