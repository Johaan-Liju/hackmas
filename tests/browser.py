"""The app and a headless Edge or Chrome, driven over the DevTools protocol with tornado (Streamlit already needs it)."""
import asyncio
import itertools
import json
import logging
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from tornado.websocket import websocket_connect

log = logging.getLogger(__name__)
ROOT = Path(__file__).parent.parent
AXE = Path(__file__).with_name("axe.min.js")
TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]
TIMEOUT = 90  # seconds to start a program or finish a run of the app; generous, for a machine that is busy with other work
LEAVE = 5  # seconds a program gets to end by itself
POLL, CALM_POLLS = .05, 4  # the page is settled after this many quiet looks in a row
REACTION = .15  # seconds for a key, click or new window size to take effect
NAMES = ("msedge", "microsoft-edge", "google-chrome", "google-chrome-stable", "chrome", "chromium", "chromium-browser")
KEYS = {  # key: code, Windows key code, the text it types
    "Tab": ("Tab", 9, ""), "Enter": ("Enter", 13, "\r"), "Space": ("Space", 32, " "),
}


def find_browser():
    """The path of an Edge or Chrome, or None."""
    if chosen := os.environ.get("CLAIMCHECK_BROWSER"):
        return chosen
    windows = [Path(os.environ.get(root, "-")) / program for root in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA")
               for program in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe")]
    mac = [Path(f"/Applications/{name}.app/Contents/MacOS/{name}") for name in ("Google Chrome", "Microsoft Edge", "Chromium")]
    return next(filter(None, map(shutil.which, NAMES)), None) or next((str(p) for p in windows + mac if p.exists()), None)


def _wait_for(read, what):
    """The first true value `read` gives. An OSError or IndexError means not yet."""
    end = time.monotonic() + TIMEOUT
    while True:
        try:
            if value := read():
                return value
        except (OSError, IndexError):
            pass
        if time.monotonic() > end:
            raise RuntimeError(f"{what}: not there after {TIMEOUT} s")
        time.sleep(POLL)


class Browser:
    ready = "#cc-page"  # the app puts this on the page last

    def __init__(self):
        self.processes, self.ws, self.ids = [], None, itertools.count(1)
        self.loop = asyncio.new_event_loop()
        self.temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        try:
            self._start_app()
            self._start_browser()
        except BaseException:
            self.close()
            raise

    def _start(self, *command, **options):
        # its own session outside Windows, so that _end can stop everything it starts
        self.processes.append(subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, **options))

    def _start_app(self):
        with socket.socket() as free:
            free.bind(("127.0.0.1", 0))
            port = free.getsockname()[1]
        self.url = f"http://127.0.0.1:{port}/"
        self._start(sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless=true", f"--server.port={port}",
                    "--server.address=127.0.0.1", "--server.fileWatcherType=none", "--browser.gatherUsageStats=false", cwd=ROOT)
        _wait_for(lambda: urllib.request.urlopen(self.url + "_stcore/health", timeout=TIMEOUT).status == 200, "The app")

    def _start_browser(self):
        profile = Path(self.temp.name)
        self._start(find_browser(), "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={profile}",
                    "--no-first-run", "--no-default-browser-check", "about:blank")
        port = _wait_for(lambda: (profile / "DevToolsActivePort").read_text().splitlines()[0], "The browser")
        tabs = f"http://127.0.0.1:{port}/json/list"
        page = _wait_for(lambda: [t for t in json.load(urllib.request.urlopen(tabs, timeout=TIMEOUT)) if t["type"] == "page"][0], "A tab")

        async def connect():
            return await websocket_connect(page["webSocketDebuggerUrl"], max_message_size=1 << 28)
        self.ws = self.loop.run_until_complete(connect())

    async def _disconnect(self):
        self.ws.close()  # tornado wants a running loop for this

    @staticmethod
    def _end(process):
        """Stops a program this class started, and everything that program started."""
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True, check=False)
        else:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass  # already gone
        process.wait(TIMEOUT)

    def close(self):
        if self.ws:
            try:
                self.send("Browser.close", timeout=LEAVE)  # the clean way, which takes the browser's child processes with it
                self.processes[-1].wait(LEAVE)
            except Exception:  # whatever went wrong, its process tree is ended below
                log.warning("The browser did not close by itself", exc_info=True)
            self.loop.run_until_complete(self._disconnect())
        for process in reversed(self.processes):
            if process.poll() is None:
                self._end(process)
        self.loop.close()
        self.temp.cleanup()

    def send(self, method, timeout=TIMEOUT, **params):
        async def call():
            number = next(self.ids)
            await self.ws.write_message(json.dumps({"id": number, "method": method, "params": params}))
            while True:
                reply = await self.ws.read_message()
                if reply is None:
                    raise RuntimeError("The browser closed the connection")
                reply = json.loads(reply)
                if reply.get("id") == number:
                    if "error" in reply:
                        raise RuntimeError(f"{method}: {reply['error']}")
                    return reply["result"]
        return self.loop.run_until_complete(asyncio.wait_for(call(), timeout))

    def js(self, code):
        """Runs the body of an async function in the page and gives what it returns."""
        result = self.send("Runtime.evaluate", expression=f"(async()=>{{{code}}})()", awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in result:
            raise RuntimeError(json.dumps(result["exceptionDetails"])[:600])
        return result["result"].get("value")

    def settle(self):
        """Waits until the app has finished its run and the page has stopped changing."""
        time.sleep(REACTION)
        end, calm, before = time.monotonic() + TIMEOUT, 0, None
        look = f"""const state = document.querySelector('[data-testid=stApp]')?.dataset.testScriptState;
            const stale = document.querySelectorAll('[data-stale=true]').length, ready = !!document.querySelector({json.dumps(self.ready)});
            return state === 'notRunning' && !stale && ready ? document.getElementsByTagName('*').length + ' ' + document.body.textContent.length : [state, stale, ready]"""
        while calm < CALM_POLLS:
            if time.monotonic() > end:
                raise RuntimeError(f"The page did not settle in {TIMEOUT} s. Last seen: {before} (wanted {self.ready})")
            now = self.js(look)
            calm, before = calm + 1 if isinstance(now, str) and now == before else 0, now
            time.sleep(POLL)

    def wait_until(self, condition):
        """Waits until this JavaScript expression is true, then until the page has settled."""
        _wait_for(lambda: self.js(f"return !!({condition})"), f"Waiting until {condition}")
        self.settle()

    def wait_for(self, words):
        """Waits until the page's content holds these words."""
        self.wait_until(f"document.querySelector('.st-key-main')?.textContent.includes({json.dumps(words)})")

    def open_all(self):
        """Opens every closed section. Streamlit draws an expander's content only after a real click on it."""
        closed = "[data-testid=stExpander] details:not([open])"
        for _ in range(self.js(f"return document.querySelectorAll('{closed}').length")):
            self._click_at(*self._centre(f"document.querySelector('{closed} summary')", "a closed expander"))
            self.settle()
        if self.js(f"return !!document.querySelector('{closed}')"):
            raise RuntimeError("An expander did not open")
        self.js("document.querySelectorAll('details').forEach(d => d.open = true)")
        time.sleep(REACTION)  # a new layout, not a run of the app

    def _click_at(self, x, y):
        self._mouse("mouseMoved", x, y)
        for kind in ("mousePressed", "mouseReleased"):
            self._mouse(kind, x, y, button="left", clickCount=1)

    def go(self, query=""):
        """Loads the app afresh, as a new visitor."""
        self.send("Page.navigate", url=self.url + (f"?{query}" if query else ""))
        self.settle()

    def _mouse(self, kind, x, y, **options):
        self.send("Input.dispatchMouseEvent", type=kind, x=x, y=y, **options)

    def _centre(self, find, what):
        point = self.js(f"""const e = {find}; if (!e) return null; e.scrollIntoView({{block: 'center', inline: 'nearest'}});
            const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]""")
        if not point:
            raise RuntimeError(f"Not on the page: {what}")
        return point

    def click(self, text, until=None):
        """A real mouse click on the visible button, link, summary or option with exactly this text.
        until: a JavaScript expression that is true once the app has answered."""
        x, y = self._centre(f"""[...document.querySelectorAll('button, a, summary, label, [role=option]')]
            .find(e => e.checkVisibility() && e.innerText.trim() === {json.dumps(text)})""", text)
        self._click_at(x, y)
        if until:
            self.wait_until(until)
        else:
            self.settle()

    def hover(self, target):
        """Moves the mouse over a CSS selector or an (x, y) point."""
        x, y = self._centre(f"document.querySelector({json.dumps(target)})", target) if isinstance(target, str) else target
        self._mouse("mouseMoved", x, y)

    def wheel(self, x, y, down):
        """Turns the mouse wheel over a point; a negative number turns it up."""
        self._mouse("mouseWheel", x, y, deltaX=0, deltaY=down)
        time.sleep(REACTION * 2)  # the page scrolls after the event

    def press(self, key):
        """A real key press: Tab, Enter or Space. Call settle() if it starts a run."""
        code, number, text = KEYS[key]
        event = {"key": " " if key == "Space" else key, "code": code, "windowsVirtualKeyCode": number}
        self.send("Input.dispatchKeyEvent", type="keyDown" if text else "rawKeyDown", text=text, **event)
        self.send("Input.dispatchKeyEvent", type="keyUp", **event)

    def type(self, text):
        self.send("Input.insertText", text=text)

    def fill(self, selector, text):
        """Replaces what a field holds and leaves it with Tab, which is when Streamlit takes the value."""
        self.js(f"const f = document.querySelector({json.dumps(selector)}); f.focus(); f.select()")
        self.type(text)
        self.press("Tab")
        self.settle()

    def upload(self, selector, path):
        root = self.send("DOM.getDocument")["root"]["nodeId"]
        node = self.send("DOM.querySelector", nodeId=root, selector=selector)["nodeId"]
        self.send("DOM.setFileInputFiles", nodeId=node, files=[str(path)])
        self.settle()

    def size(self, width, height):
        self.send("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)
        time.sleep(REACTION)  # a new layout, not a run of the app

    def media(self, **features):
        """media(prefers_reduced_motion="reduce"); media() puts everything back."""
        self.send("Emulation.setEmulatedMedia",
                  features=[{"name": name.replace("_", "-"), "value": value} for name, value in features.items()])
        time.sleep(REACTION)

    def axe(self):
        """{"violations": [...], "incomplete": [...]}, one line of text for each element. Textures are off meanwhile."""
        # The big car is put back in the flow too: axe ignores the clipping that keeps it from under the header, and gives up on contrast.
        self.js("if (!window.axe) {" + AXE.read_text(encoding="utf-8") + "}")
        return self.js(f"""const plain = document.head.appendChild(document.createElement('style'));
            plain.textContent = '* {{ background-image: none !important }} .cc-car {{ position: static !important; transform: none !important }}';
            const result = await axe.run(document, {{runOnly: {json.dumps(TAGS)}}});
            plain.remove();
            const lines = list => list.flatMap(rule => rule.nodes.map(node => ({{rule: rule.id, text:
                `${{rule.id}} | ${{node.target.join(' ')}} | ${{node.html.slice(0, 140)}} | ${{node.failureSummary || rule.help}}`}})));
            return {{violations: lines(result.violations), incomplete: lines(result.incomplete)}}""")
