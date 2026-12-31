"""WCAG 2.2 AA checks on the running app in a real browser: axe, the keyboard, small windows and the user's display settings."""
import logging
import queue
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from strings import PART_NAMES, TEXTS
from tests.browser import ROOT, Browser, _wait_for, find_browser

log = logging.getLogger(__name__)
STEPS = ("photo", "details", "answer", "choice")
LANGS = ("en", "ml")
MALAYALAM = "മലയാളം"
NARROW = {"320 px": (320, 800), "200% zoom": (683, 450)}  # 200% zoom of 1366 by 900
DESKTOP = (1366, 900)
TAB_LIMIT = 150  # more Tab presses than any step has stops
LEAST_CONTRAST = 4.5
# Apps with their browsers that measure side by side while the keyboard tests use their own. Each has its own server: one server
# shared by several browsers answers late, and a late answer looks like a page that has finished.
WORKERS = 4
main = pool = None
jobs = {}  # name of a measurement -> its Future
spare = queue.SimpleQueue()  # the workers' browsers, each None until first needed
started = []  # every browser, to be closed
starting = threading.Lock()

# What a field, button or link is called, for finding it by keyboard.
FOCUSED = """const e = document.activeElement;
    return (e.getAttribute('aria-label') || (e.closest('label') || e).innerText || '').trim()"""
HEADINGS = """return [...document.querySelectorAll('h1, h2, h3, h4, h5, h6')].filter(h => h.checkVisibility())
    .map(h => Number(h.tagName[1]))"""
# Visible text reaching outside the window, and any sideways scroll. Visually hidden text (clipped, or wholly off the left) is meant to be out of sight.
OVERFLOW = """const out = [], wide = document.documentElement.clientWidth;
    for (const box of [document.documentElement, document.querySelector('[data-testid=stMain]')])
        if (box.scrollWidth > box.clientWidth + 1) out.push(`sideways scroll: ${box.scrollWidth} px in ${box.clientWidth} px`);
    const hidden = e => { for (; e && e !== document.body; e = e.parentElement) { const s = getComputedStyle(e);
        if (s.clipPath !== 'none' || s.clip !== 'auto' || (s.overflow === 'hidden' && e.getBoundingClientRect().width <= 1)) return true; }
        return false; };
    const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let node; (node = walk.nextNode());) {
        const e = node.parentElement, range = document.createRange(); range.selectNodeContents(node);
        if (!node.textContent.trim() || !e.checkVisibility({visibilityProperty: true, opacityProperty: true}) || hidden(e)) continue;
        if ([...range.getClientRects()].some(r => r.width > 1 && r.right > 0 && (r.left < -1 || r.right > wide + 1)))
            out.push(`sticks out: ${e.tagName.toLowerCase()}.${e.className} "${node.textContent.trim().slice(0, 40)}"`);
    }
    return out"""
# For the focused element: a name, and whether it (or the box drawn around it) has an outline.
OUTLINE = """const e = document.activeElement;
    if (!e || e === document.body) return null;
    if (e.dataset.seen) return 'round';
    e.dataset.seen = 1;
    const near = [e, e.nextElementSibling]; for (let p = e.parentElement, i = 0; p && i < 4; p = p.parentElement, i++) near.push(p);
    const seen = near.some(n => { if (!n) return false; const s = getComputedStyle(n);
        return s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2 && !/, 0\\)$/.test(s.outlineColor); });
    return [`${e.tagName.toLowerCase()} "${(e.getAttribute('aria-label') || e.innerText || e.name || '').trim().slice(0, 40)}"`, seen]"""
CONTROLS = "button, a[href], summary, input:not([type=file], [type=hidden]), select, textarea"
# Buttons, links and fields that the Tab presses never reached. A radio group is one stop, so radios are left out.
UNREACHED = f"""return [...document.querySelectorAll('{CONTROLS}')]
    .filter(e => e.checkVisibility({{visibilityProperty: true}}) && !e.disabled && e.type !== 'radio' && !e.dataset.seen)
    .map(e => e.outerHTML.slice(0, 120))"""
# The lowest contrast of the text in one control, with the colours painted on a canvas from the page's root down.
CONTRAST = """const canvas = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
    const paint = colour => { canvas.fillStyle = colour; canvas.fillRect(0, 0, 1, 1); };
    const luminance = () => [...canvas.getImageData(0, 0, 1, 1).data].slice(0, 3)
        .map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)
        .reduce((sum, v, i) => sum + v * [.2126, .7152, .0722][i], 0);
    const texts = control.matches('input, textarea, select') ? [control] : [control, ...control.querySelectorAll('*')]
        .filter(e => e.checkVisibility() && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
    return Math.min(21, ...texts.map(e => {
        const layers = []; for (let p = e; p; p = p.parentElement) layers.unshift(getComputedStyle(p).backgroundColor);
        paint('white'); layers.forEach(paint);
        const under = luminance(); paint(getComputedStyle(e).color);
        const over = luminance();
        return (Math.max(under, over) + .05) / (Math.min(under, over) + .05);
    }))"""
MOVING = """const seconds = list => Math.max(...list.split(',').map(parseFloat));
    return [...document.querySelectorAll('*')].flatMap(e => ['', '::before', '::after'].map(part => {
        const s = getComputedStyle(e, part || null);
        const long = (s.animationName !== 'none' && seconds(s.animationDuration) > .01) || seconds(s.transitionDuration) > .01;
        return long && `${e.tagName.toLowerCase()}.${e.getAttribute('class')}${part} ${s.animationName} ${s.transitionDuration}`;
    }).filter(Boolean))"""


TEXTURED = """return [...document.querySelectorAll('*')].filter(e => getComputedStyle(e).backgroundImage.includes('static/'))
    .map(e => `${e.tagName.toLowerCase()}.${e.getAttribute('class')}`)"""
# What Community Cloud's page does: the app in a frame that fills it, and a history entry for each query string the app sends.
HOST = """addEventListener('message', event => {
        if (event.data.type === 'SET_QUERY_PARAM') history.pushState({}, '', '/' + event.data.queryParams); });
    const frame = document.createElement('iframe');
    frame.src = '/';
    frame.style.cssText = 'border: 0; width: 100vw; height: 100vh';
    document.body.style.margin = 0;
    document.body.replaceChildren(frame);"""
# Polls until the step in %s is both shown and in the address, then waits for anything that would move it on again.
FRAMED = """const app = () => document.querySelector('iframe').contentDocument;
    const sleep = ms => new Promise(done => setTimeout(done, ms));
    const now = () => [app().querySelector('#cc-page')?.dataset.step, new URLSearchParams(location.search).get('step') || 'photo'];
    const there = () => now().every(step => step === '%s') && app().querySelector('[data-testid=stApp]').dataset.testScriptState === 'notRunning';
    for (let i = 0; i < 100 && !there(); i++) await sleep(100);
    await sleep(1000);
    return [...now(), history.length];"""


def word(key, lang="en"):
    return TEXTS[key][LANGS.index(lang)]


def new_browser():
    browser = Browser()
    with starting:
        started.append(browser)
    browser.size(*DESKTOP)
    return browser


def run(job, *args):
    """Runs a measurement on an app and browser of its own."""
    browser = spare.get()
    try:
        browser = browser or new_browser()
        return job(browser, *args)
    finally:
        spare.put(browser)


def setUpModule():
    global main, pool
    if not find_browser():
        raise unittest.SkipTest("No Edge or Chrome found. Set CLAIMCHECK_BROWSER to its path.")
    unittest.addModuleCleanup(close_all)  # runs even when starting fails half way
    main = new_browser()
    pool = ThreadPoolExecutor(WORKERS)
    for _ in range(WORKERS):
        spare.put(None)
    jobs["display"] = pool.submit(run, check_display)
    for lang in LANGS:
        jobs["steps", lang] = pool.submit(run, measure_steps, lang)
        for state in STATES:
            jobs[state.__name__, lang] = pool.submit(run, measure_state, state, lang)
    for step in STEPS:
        jobs["controls", step] = pool.submit(run, check_controls, step)


def close_all():
    if pool:
        pool.shutdown(cancel_futures=True)
    for browser in started:
        try:
            browser.close()
        except Exception:  # one that will not close must not leave the others running
            log.exception("A browser did not close")
    started.clear()


def open_step(browser, step, lang="en"):
    """A new visit with the first sample car, on this step. The language is not in the address, so Malayalam is chosen by hand."""
    if lang == "en":
        browser.go(f"step={step}")
        return
    browser.go()
    browser.click(MALAYALAM, until=marker("lang", lang))
    if step != "photo":
        go_to(browser, step, lang)


def marker(name, value):
    """True once the run whose marker says this is on the page. A busy app can leave a click looking finished before it has started."""
    return f"document.querySelector('#cc-page')?.dataset.{name} === '{value}'"


def go_to(browser, step, lang="en"):
    browser.click(word(f"step_{step}", lang), until=marker("step", step))


def walk(browser, lang="en"):
    """Yields each step's name with that step on screen, in one visit."""
    open_step(browser, "photo", lang)
    for step in STEPS:
        if step != "photo":
            go_to(browser, step, lang)
        yield step


def upload(browser, kind, name, content):
    """Uploads a file with this content to the uploader that takes this kind."""
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder, name)
        file.write_bytes(content)
        browser.upload(f"input[type=file][accept*={kind}]", file)


def upload_bill(browser, lines):
    upload(browser, "csv", "bill.csv", f"part,material,part_cost,labour,paint\n{lines}".encode())


# Each state below is one more thing to check. It returns words that show the state was really reached.
def empty_bill(browser, lang):
    open_step(browser, "photo", lang)
    browser.click(word("case_own", lang))
    go_to(browser, "details", lang)
    return word("add_line", lang)


def bill_errors(browser, lang):
    open_step(browser, "details", lang)
    browser.fill("[class*=st-key-part_cost_] input", "abc")
    browser.click(word("show_answer", lang))
    return word("errors_head", lang)


def no_prices(browser, lang):
    open_step(browser, "details", lang)
    upload_bill(browser, "Bumper,plastic,,,\n")
    browser.wait_until("document.querySelectorAll('[class*=st-key-line_]').length === 1")
    go_to(browser, "answer", lang)
    return word("no_prices", lang)


def no_premium(browser, lang):
    open_step(browser, "details", lang)
    browser.fill(".st-key-premium input", "0")
    go_to(browser, "choice", lang)
    return word("no_premium_sub", lang)


def policy_read(browser, lang):
    open_step(browser, "details", lang)
    upload(browser, "pdf", "policy.pdf", (ROOT / "samples" / "sample_policy.pdf").read_bytes())
    return word("policy_read", lang)


def rejected_upload(browser, lang):
    open_step(browser, "details", lang)
    upload(browser, "csv", "wrong.csv", b"name,price\nBumper,100\n")
    return word("err_csv_columns", lang).split("{")[0]


STATES = (empty_bill, bill_errors, no_prices, no_premium, policy_read, rejected_upload)


def measure(browser):
    """Everything about the state on screen that one visit can tell, with every closed section opened."""
    browser.open_all()
    found = {"axe": browser.axe(), "headings": browser.js(HEADINGS), "text": browser.js("return document.body.textContent"),
             "title": browser.js("return document.title"), "lang": browser.js("return document.documentElement.lang")}
    for name, size in NARROW.items():
        browser.size(*size)
        found[name] = browser.js(OVERFLOW)
    browser.size(*DESKTOP)
    return found


def measure_steps(browser, lang):
    return {step: measure(browser) for step in walk(browser, lang)}


def measure_state(browser, state, lang):
    browser.wait_for(state(browser, lang))
    return measure(browser)


def check_display(browser):
    """(step -> (what still moves with reduced motion, what is still textured in forced colours), how the chosen case and another look)."""
    found = {}
    for step in walk(browser):
        browser.media(prefers_reduced_motion="reduce")
        moving = browser.js(MOVING)
        browser.media(forced_colors="active")
        found[step] = moving, browser.js(TEXTURED)
        browser.media()
    open_step(browser, "photo")
    browser.media(forced_colors="active")
    looks = browser.js(f"""return ['{word("case_front")}', '{word("case_scrape")}'].map(label => {{
        const b = [...document.querySelectorAll('button')].find(b => b.innerText.trim() === label), s = getComputedStyle(b);
        return [s.backgroundColor, s.color, s.borderColor, s.borderWidth, getComputedStyle(b, '::before').content].join(); }})""")
    browser.media()
    return found, looks


def states():
    """(state or step, language, measurements) of everything measured."""
    for lang in LANGS:
        for step, found in jobs["steps", lang].result().items():
            yield step, lang, found
        for state in STATES:
            yield state.__name__, lang, jobs[state.__name__, lang].result()


class Pages(unittest.TestCase):
    def test_axe_finds_nothing(self):
        for state, lang, found in states():
            with self.subTest(state=state, lang=lang):
                wrong = [v["text"] for v in found["axe"]["violations"]]
                wrong += [v["text"] for v in found["axe"]["incomplete"] if v["rule"] == "color-contrast"]
                self.assertFalse(wrong, f"\n{len(wrong)} problems\n" + "\n".join(wrong[:12]))

    def test_closed_sections_are_opened_for_the_checks(self):
        for lang in LANGS:
            with self.subTest(lang=lang):
                self.assertIn(word("paint_share", lang), jobs["steps", lang].result()["details"]["text"])

    def test_one_h1_headings_in_order_and_the_page_names_itself(self):
        for lang in LANGS:
            for step, found in jobs["steps", lang].result().items():
                with self.subTest(step=step, lang=lang):
                    levels = found["headings"]
                    self.assertEqual(levels.count(1), 1, levels)
                    self.assertTrue(all(b <= a + 1 for a, b in zip([0, *levels], levels)), f"a level is skipped: {levels}")
                    self.assertEqual(found["title"], f"{word(f'step_{step}', lang)} – ClaimCheck")
                    self.assertEqual(found["lang"], lang)

    def test_nothing_sticks_out_of_a_narrow_window(self):
        for state, lang, found in states():
            for size in NARROW:
                with self.subTest(state=state, lang=lang, size=size):
                    self.assertEqual(found[size], [])


class Keyboard(unittest.TestCase):
    def tab_to(self, label):
        for _ in range(TAB_LIMIT):
            main.press("Tab")
            if main.js(FOCUSED) == label:
                return
        self.fail(f"Tab never reaches {label!r}")

    def activate(self, label, key="Enter"):
        self.tab_to(label)
        main.press(key)
        main.settle()

    def on_step(self, step):
        main.wait_until(marker("step", step))
        self.assertEqual(main.js("return new URLSearchParams(location.search).get('step') || 'photo'"), step)
        focus = main.js("return [document.activeElement.tagName, document.activeElement.innerText.slice(0, 60)]")
        self.assertEqual(focus[0], "H1", f"focus after moving to {step} is on {focus}")

    def test_skip_link_is_first_and_moves_to_the_content(self):
        open_step(main, "photo")
        main.press("Tab")
        self.assertEqual(main.js(FOCUSED), word("skip"))
        main.press("Enter")
        self.assertEqual(main.js("return document.activeElement.id"), "main")

    def test_through_every_step_and_back(self):
        open_step(main, "photo")
        for label, step in (("work_out", "answer"), ("to_choice", "choice"), ("step_details", "details")):
            self.activate(word(label))
            self.on_step(step)
        main.js("history.back()")
        main.settle()
        self.on_step("choice")

    def test_back_and_forward_are_one_step_each_inside_a_frame_like_community_cloud(self):
        main.send("Page.navigate", url=main.url + "_stcore/health")  # a plain page from the app's origin, to be the outer one
        _wait_for(lambda: main.js("return document.body?.innerText.trim() === 'ok'"), "The plain page")
        main.send("Page.resetNavigationHistory")  # history.length stops counting at 50
        main.js(HOST)
        start = self.framed("photo")
        for button, step, entries in (("work_out", "answer", 1), ("to_choice", "choice", 2)):
            main.js(f"document.querySelector('iframe').contentDocument.querySelector('.st-key-{button} button').click()")
            self.assertEqual(self.framed(step), start + entries, f"history entries after moving to {step}")
        for move, step in (("back", "answer"), ("back", "photo"), ("forward", "answer")):
            main.js(f"history.{move}()")
            self.assertEqual(self.framed(step), start + 2, f"history entries after {move} to {step}")

    def framed(self, step):
        """Waits for the framed app and the outer address to both show this step, and stay there. Gives history.length."""
        shown, address, length = main.js(FRAMED % step)
        self.assertEqual((shown, address), (step, step), "(step shown in the frame, step in the outer address)")
        return length

    def test_zero_dep_toggle_keeps_its_place_and_says_the_new_totals(self):
        totals = "return [...document.querySelectorAll('table tfoot td')].map(c => c.innerText.trim())"
        place = "return document.querySelector('[data-testid=stMain]').scrollTop"
        open_step(main, "answer")
        self.tab_to(word("zero_dep"))
        before, scrolled = main.js(totals), main.js(place)
        main.press("Space")
        main.settle()
        after = main.js(totals)
        self.assertNotEqual(after, before)
        self.assertEqual(main.js(FOCUSED), word("zero_dep"))
        self.assertEqual(main.js(place), scrolled)
        said = main.js("return document.querySelector('[role=status]').textContent")
        self.assertIn(word("said_totals").format(insurer=after[0], you=after[1]), said)

    def test_a_bad_amount_leads_from_the_summary_to_the_field(self):
        open_step(main, "details")
        main.fill("[class*=st-key-part_cost_] input", "abc")
        self.activate(word("show_answer"))
        self.assertIn(word("errors_head"), main.js("return document.activeElement.innerText"))
        main.press("Tab")
        self.assertEqual(main.js("return document.activeElement.tagName"), "A")
        main.press("Enter")
        main.settle()
        field = main.js("""const e = document.activeElement, about = (e.getAttribute('aria-describedby') || '')
            .split(' ').map(id => (document.getElementById(id) || {}).textContent || '').join('');
            return [e.tagName, !!e.closest('[class*=st-key-part_cost_]'), e.getAttribute('aria-invalid'), about]""")
        self.assertEqual(field[:3], ["INPUT", True, "true"])
        self.assertIn("abc", field[3], "the description does not say what is wrong")

    def test_aria_pressed_follows_the_choice(self):
        def pressed(label):
            return main.js(f"""return [...document.querySelectorAll('button')]
                .find(b => b.innerText.trim() === '{label}').getAttribute('aria-pressed')""")

        open_step(main, "photo")
        self.assertEqual([pressed(word("case_front")), pressed(word("case_scrape"))], ["true", "false"])
        door = PART_NAMES["Door"][0]
        self.assertEqual(pressed(door), "false")
        main.click(door)
        self.assertEqual(pressed(door), "true")
        main.click(word("case_scrape"))
        self.assertEqual([pressed(word("case_front")), pressed(word("case_scrape"))], ["false", "true"])
        self.assertEqual([pressed("English"), pressed(MALAYALAM)], ["true", "false"])
        main.click(MALAYALAM)
        self.assertEqual([pressed("English"), pressed(MALAYALAM)], ["false", "true"])

    def test_every_control_shows_focus_and_stays_readable_under_the_mouse(self):
        for step in STEPS:
            with self.subTest(step=step):
                stops, unseen, faint = jobs["controls", step].result()
                self.assertGreater(stops, 5)
                self.assertFalse(unseen, "\n" + "\n".join(unseen))
                self.assertFalse(faint, "\n" + "\n".join(faint))


def check_controls(browser, step):
    """(Tab stops, controls with no outline or out of the keyboard's reach, controls hard to read under the mouse)."""
    open_step(browser, step)
    unseen, stops = [], 0
    for _ in range(TAB_LIMIT):
        browser.press("Tab")
        stop = browser.js(OUTLINE)
        if stop == "round":  # every stop has been visited
            break
        if stop:
            stops += 1
            unseen += [] if stop[1] else [f"focus-visible | {stop[0]} | no outline while focused"]
    unseen += [f"keyboard | {html} | Tab never reaches it" for html in browser.js(UNREACHED)]
    return stops, unseen, faint_on_hover(browser)


def faint_on_hover(browser):
    """Every control whose text is hard to read while the mouse is over it."""
    browser.js("""document.activeElement.blur();
        document.head.appendChild(document.createElement('style')).textContent =
            '* { background-image: none !important; transition: none !important }'""")
    pick = f"""[...document.querySelectorAll('{CONTROLS}')].filter(e => e.checkVisibility({{visibilityProperty: true}})
        && !e.disabled && e.type !== 'radio' && e.getBoundingClientRect().width > 1 && e.getBoundingClientRect().right > 0)"""
    faint = []
    for n in range(browser.js(f"return {pick}.length")):
        point = browser.js(f"""const e = {pick}[{n}]; e.scrollIntoView({{block: 'center'}}); const r = e.getBoundingClientRect();
            return [r.x + r.width / 2, r.y + r.height / 2]""")
        browser.hover(point)
        ratio = browser.js(f"const control = {pick}[{n}]; {CONTRAST}")
        if ratio < LEAST_CONTRAST:
            html = browser.js(f"return {pick}[{n}].outerHTML.slice(0, 120)")
            faint.append(f"color-contrast (hover) | {html} | {ratio:.2f}:1, needs {LEAST_CONTRAST}:1")
    return faint


class Mouse(unittest.TestCase):
    def test_the_wheel_over_a_number_field_scrolls_the_page_and_keeps_the_value(self):
        field = "document.querySelector('.st-key-premium input')"
        top = "return document.querySelector('[data-testid=stMain]').scrollTop"
        open_step(main, "details")
        for focused in (True, False):
            with self.subTest(focused=focused):
                point = main.js(f"""const f = {field}; f.scrollIntoView({{block: 'center'}}); f.{"focus" if focused else "blur"}();
                    const r = f.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]""")
                main.hover(point)
                before, value = main.js(top), main.js(f"return {field}.value")
                main.wheel(*point, -200)  # up: the bill above gives the page room to move
                self.assertEqual(main.js(f"return {field}.value"), value)
                self.assertLess(main.js(top), before, "the page did not scroll")


class DisplaySettings(unittest.TestCase):
    def test_reduced_motion_stops_all_movement(self):
        for step, (moving, _) in jobs["display"].result()[0].items():
            with self.subTest(step=step):
                self.assertFalse(moving, "\n" + "\n".join(moving[:12]))

    def test_forced_colours_drop_textures_and_still_show_the_choice(self):
        found, (chosen, other) = jobs["display"].result()
        for step, (_, textured) in found.items():
            with self.subTest(step=step):
                self.assertEqual(textured, [])
        self.assertNotEqual(chosen, other)


if __name__ == "__main__":
    unittest.main()
