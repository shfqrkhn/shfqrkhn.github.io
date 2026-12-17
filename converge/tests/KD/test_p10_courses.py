"""Phase 10 KD course content: opens each changed built course, drives the new activity once, 390px overflow check.

Run after build.py:  python converge/tests/KD/test_p10_courses.py [folder of built pages]
Needs Playwright Chromium. Synthetic data only. Exit code is nonzero on any failure.
Also covers the pin/compare regression on RatioRodeo and AmpAuditor (no content change in those two).
"""
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
SLUG = {
    'TrialTrek': 'trialtrek-accounting-reader', 'DebtDial': 'debtdial-capital', 'OutlierOutpost': 'outlieroutpost-data-reader',
    'ScrupleScale': 'scruple-scale-ethics-guide', 'PacketPicnic': 'packetpicnic-information-systems',
    'BargainBout': 'bargainbout-negotiation-guide', 'InfluenceInn': 'influenceinn-leadership-reader',
    'PivotPassport': 'pivotpassport-strategy-reader', 'SpecSpinner': 'specspinner-requirements-guide',
    'MendMentor': 'mendmentor-equipment-decisions', 'RatioRodeo': 'ratiorodeo-accounting-calculators',
    'AmpAuditor': 'ampauditor-energy-audit',
}
RESULTS = []
ERRORS = []


def check(name, cond):
    RESULTS.append(bool(cond))
    print(('PASS ' if cond else 'FAIL ') + name)


def page_url(course):
    if len(sys.argv) == 2:
        return (Path(sys.argv[1]).resolve() / (course + '.html')).as_uri()
    return (ROOT / 'site' / 'courses' / SLUG[course] / 'index.html').as_uri()


def go(page, course, route):
    page.goto(page_url(course) + '#' + route)
    page.wait_for_function("r => location.hash === '#' + r && !!document.querySelector('main h1')", arg=route)
    page.wait_for_timeout(80)


def num(text):
    m = re.search(r'-?\d+(?:\.\d+)?', (text or '').replace(',', ''))
    return float(m.group(0)) if m else None


def result(page, label):
    return num(page.locator('dt', has_text=re.compile('^' + re.escape(label) + '$')).locator('xpath=following-sibling::dd[1]').first.inner_text())


def setv(page, label, v):
    page.get_by_label(label, exact=True).fill('%g' % v)
    page.wait_for_timeout(40)


def fits(page, tag):
    check(tag + ': no horizontal overflow', page.evaluate('document.documentElement.scrollWidth <= innerWidth'))


def skip_guess(page):
    b = page.get_by_role('button', name='Skip the guess')
    if b.count():
        b.first.click()


def sim_case(page, course, aid, steps, expect, checks_ok=True):
    """steps: list of (input label, value); expect: list of (output label, value, tolerance)."""
    go(page, course, 'a-' + aid)
    tag = course + ' ' + aid
    body = page.inner_text('body')
    check(tag + ': activity shown', 'could not be shown' not in body and page.get_by_role('heading', level=1).count() > 0)
    m = re.search(r'(\d+) of (\d+) match', body)
    check(tag + ': built-in checks all match', bool(m) and m.group(1) == m.group(2))
    skip_guess(page)
    for lab, v in steps:
        setv(page, lab, v)
    for lab, v, tol in expect:
        got = result(page, lab)
        check('%s: %s = %s (got %s)' % (tag, lab, v, got), got is not None and abs(got - v) <= tol)
    fits(page, tag)


def pin_case(page, course, aid, other=None):
    go(page, course, 'a-' + aid)
    tag = course + ' ' + aid
    skip_guess(page)
    rng = page.locator('input[type=range]').first
    lo, hi, cur = (float(rng.get_attribute(k) or 0) for k in ('min', 'max', 'value'))
    rng.evaluate("e => e.focus()")
    page.get_by_role('button', name='Pin this run').click()
    check(tag + ': pin shows a table', page.locator('div.comparison table').count() == 1)
    rng.fill('%g' % (hi if cur != hi else lo))
    page.wait_for_timeout(60)
    heads = page.locator('div.comparison th').all_inner_texts()
    check(tag + ': Measure/Pinned/Current columns', heads == ['Measure', 'Pinned', 'Current'])
    cells = page.locator('div.comparison td').all_inner_texts()
    rows = [cells[i:i + 3] for i in range(0, len(cells), 3)]
    check(tag + ': pinned and current differ after a change', any(r[1] != r[2] for r in rows))
    page.get_by_role('button', name='Remove pin').click()
    check(tag + ': pin removed', page.locator('div.comparison table').count() == 0)
    page.get_by_role('button', name='Pin this run').click()
    if other:
        go(page, course, 'a-' + other)
        check(tag + ': pin not carried into ' + other, page.locator('div.comparison table').count() == 0)
        go(page, course, 'a-' + aid)
        check(tag + ': pin gone after leaving the activity', page.locator('div.comparison table').count() == 0)
    fits(page, tag)


def plan_case(page, course, aid, fields, button='Save my plan'):
    go(page, course, 'a-' + aid)
    tag = course + ' ' + aid
    check(tag + ': activity shown', 'could not be shown' not in page.inner_text('body'))
    for f in fields:
        page.locator('#pl-' + f).fill('Synthetic note for ' + f)
    page.get_by_role('button', name=button).click()
    for name in ('Download my plan', 'Print my plan', 'Clear my plan'):
        check(tag + ': has ' + name, page.get_by_role('button', name=name).count() == 1)
    page.reload()
    page.wait_for_selector('#pl-' + fields[0])
    check(tag + ': plan kept after reload', page.locator('#pl-' + fields[0]).input_value() == 'Synthetic note for ' + fields[0])
    fits(page, tag)


def grid_case(page, course, aid, first_why_fragment):
    """Place every item into its correct bucket by reading the activity's own data from the page-independent spec below."""
    go(page, course, 'a-' + aid)
    tag = course + ' ' + aid
    check(tag + ': activity shown', 'could not be shown' not in page.inner_text('body'))
    spec = GRIDS[(course, aid)]
    check(tag + ': answers hidden before Check', first_why_fragment not in page.inner_text('body'))
    for item, bucket in spec:
        page.get_by_role('button', name=item, exact=True).first.click()
        page.get_by_role('button', name='Put here in ' + bucket, exact=True).click()
    page.get_by_role('button', name='Check', exact=True).first.click()
    page.wait_for_timeout(100)
    check(tag + ': reasons shown after Check', first_why_fragment in page.inner_text('body'))
    fits(page, tag)


GRIDS = {
    ('PacketPicnic', 'impact'): [
        ('A pilot booking app that tests a new service nobody relies on yet', 'Turnaround: low dependence, high impact'),
        ('The live booking platform that both runs the business and wins customers', 'Strategic: high dependence, high impact'),
        ('A tool that archives old meeting notes', 'Support: low dependence, low impact'),
        ('The payroll and ledger system that must run every day', 'Factory: high dependence, low impact')],
    ('PivotPassport', 'strategy'): [
        ('A budget airline selling the cheapest seat on every route', 'Cost leadership: industry-wide, lower cost'),
        ('A luxury brand sold worldwide for its image', 'Differentiation: industry-wide, unique value'),
        ('A low-cost clinic that serves only one rural region', 'Focused cost leadership: narrow segment, lower cost'),
        ('A boutique that fits custom bikes for tall riders', 'Focused differentiation: narrow segment, unique value')],
    ('PivotPassport', 'wedges'): [
        ('Loyal customers pay a premium and scale keeps unit cost low', 'High buyer value, low supplier cost'),
        ('Superior service earns a premium, but staff costs are high', 'High buyer value, high supplier cost'),
        ('A plain product that a lean process makes very cheaply', 'Low buyer value, low supplier cost'),
        ('A product with no loyal buyers made in a small, inefficient plant', 'Low buyer value, high supplier cost')],
    ('SpecSpinner', 'clarity-check'): [
        ('The system must respond fast', 'Vague'),
        ('The service must restore from backup within 4 hours', 'Measurable')],
}


def run(page):
    # TrialTrek: one cent apart is not balanced
    sim_case(page, 'TrialTrek', 'entry', [], [('Debits minus credits', 1, 0.01), ('Balanced? (1 = yes, 0 = no)', 0, 0.01)])
    sim_case(page, 'TrialTrek', 'entry', [('Credit: Sales revenue', 10)], [('Debits minus credits', 0, 0.01), ('Balanced? (1 = yes, 0 = no)', 1, 0.01)])
    # DebtDial: four rates at once, plus pin and compare
    sim_case(page, 'DebtDial', 'sim-rate-set', [], [('Payment at the lowest rate', 100, 0.01), ('Payment at 2 points higher', 101.1, 0.1)])
    sim_case(page, 'DebtDial', 'sim-rate-set', [('Lowest annual rate', 6)], [('Payment at the lowest rate', 103.28, 0.01)])
    pin_case(page, 'DebtDial', 'sim-rate-set')
    # OutlierOutpost: fence at 12.5
    sim_case(page, 'OutlierOutpost', 'box-plot', [('Largest value in the sample', 12)], [('Upper fence', 12.5, 0.05), ('Largest value flagged? (1 = yes)', 0, 0.01)])
    sim_case(page, 'OutlierOutpost', 'box-plot', [('Largest value in the sample', 13)], [('Largest value flagged? (1 = yes)', 1, 0.01)])
    # ScrupleScale: two plans
    plan_case(page, 'ScrupleScale', 'star', ['situation', 'task', 'action', 'result'])
    plan_case(page, 'ScrupleScale', 'resume', ['action', 'result'])
    # PacketPicnic
    sim_case(page, 'PacketPicnic', 'allocate', [], [('Charge to team A', 33.33, 0.005), ('Cents left over', 1, 0.01)])
    sim_case(page, 'PacketPicnic', 'services', [], [('Both needed (in a chain)', 81, 0.001), ('Either one is enough (side by side)', 99, 0.001)])
    grid_case(page, 'PacketPicnic', 'impact', 'Little depends on it today')
    # BargainBout: both limits accepted, just outside rejected
    sim_case(page, 'BargainBout', 'offer', [('Offer on the table', 100)], [('Offer works for both? (1 = yes)', 1, 0.01)])
    sim_case(page, 'BargainBout', 'offer', [('Offer on the table', 101)], [('Offer works for both? (1 = yes)', 0, 0.01)])
    # InfluenceInn
    plan_case(page, 'InfluenceInn', 'perception-check', ['observation', 'explanation', 'check'])
    # PivotPassport, SpecSpinner
    grid_case(page, 'PivotPassport', 'strategy', 'Wide scope, with lower cost as the basis.')
    grid_case(page, 'PivotPassport', 'wedges', 'Value is high but so is cost.')
    grid_case(page, 'SpecSpinner', 'clarity-check', 'Fast has no number')
    # MendMentor
    sim_case(page, 'MendMentor', 'uptime', [], [('Availability', 99, 0.01), ('Hours down in a year at this rate', 87.6, 0.1)])
    sim_case(page, 'MendMentor', 'spares', [], [('Availability without a spare', 91.24, 0.01), ('Availability with a spare', 99.21, 0.01)])
    sim_case(page, 'MendMentor', 'lens-weights', [], [('Score of option A (low cost)', 3, 0.01), ('Score of option B (with a spare)', 3.75, 0.01), ('Higher score (1 = A, 2 = B, 0 = tie)', 2, 0.01)])
    # RatioRodeo and AmpAuditor: compare is the shared pin/compare, covered only by regression
    pin_case(page, 'RatioRodeo', 'sim-cvp', other='sim-variances')
    pin_case(page, 'AmpAuditor', 'simple-payback')


def main():
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in ((390, 844), (1280, 800)):
            print('--- viewport %dx%d, offline' % (w, h))
            ctx = b.new_context(viewport={'width': w, 'height': h}, accept_downloads=True)
            ctx.set_offline(True)
            page = ctx.new_page()
            page.on('pageerror', lambda e: ERRORS.append(str(e)))
            try:
                run(page)
            except Exception as e:  # a missing control is a failure, not a crash
                check('run at %dx%d completed (%s)' % (w, h, str(e).splitlines()[0][:160]), False)
            ctx.close()
        b.close()
    check('no page errors', not ERRORS)
    ok = sum(RESULTS)
    print('%d/%d PASS' % (ok, len(RESULTS)))
    sys.exit(0 if ok == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
