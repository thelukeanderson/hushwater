"""Run the Hushwater tests from the command line.

    python run_tests.py            # headless browser tests + Python timeline tests
    python run_tests.py --show     # open tests.html in your browser instead

Serves this folder on a local port, opens tests.html in headless Edge or Chrome
(set HUSHWATER_BROWSER to use another Chromium-based browser) and waits for the
page to post its results back. No packages to install.
"""
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
TIMEOUT = 120  # seconds for the whole suite


def find_browser():
    if os.environ.get('HUSHWATER_BROWSER'):
        return os.environ['HUSHWATER_BROWSER']
    candidates = [
        r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
        r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
        r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        os.path.expandvars(r'%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe'),
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    for name in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge', 'msedge', 'chrome'):
        if shutil.which(name):
            return shutil.which(name)
    return None


class Handler(http.server.SimpleHTTPRequestHandler):
    results = None
    done = threading.Event()

    def do_POST(self):
        if self.path != '/report':
            self.send_error(404)
            return
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        Handler.results = json.loads(body)
        self.send_response(204)
        self.end_headers()
        Handler.done.set()

    def send_head(self):
        # Byte ranges, so the browser can seek in the audio (GitHub Pages serves ranges too).
        rng = self.headers.get('Range', '')
        path = self.translate_path(self.path)
        if not rng.startswith('bytes=') or not os.path.isfile(path):
            return super().send_head()
        size = os.path.getsize(path)
        start_s, _, end_s = rng[6:].split(',')[0].partition('-')
        if start_s:
            start, end = int(start_s), int(end_s) if end_s else size - 1
        else:
            start, end = max(0, size - int(end_s)), size - 1
        end = min(end, size - 1)
        if start > end:
            self.send_error(416)
            return None
        f = open(path, 'rb')
        f.seek(start)
        self.send_response(206)
        self.send_header('Content-Type', self.guess_type(path))
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.send_header('Content-Length', str(end - start + 1))
        self.end_headers()
        self._range_left = end - start + 1
        return f

    def copyfile(self, source, outputfile):
        left = getattr(self, '_range_left', None)
        if left is None:
            return super().copyfile(source, outputfile)
        while left > 0:
            chunk = source.read(min(65536, left))
            if not chunk:
                break
            outputfile.write(chunk)
            left -= len(chunk)
        self._range_left = None

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')  # always test the current file
        super().end_headers()

    def log_message(self, *args):
        pass


def main():
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=HERE))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_address[1]}/tests.html'

    if '--show' in sys.argv:
        print(f'Tests running at {url}  (Ctrl+C to stop)')
        webbrowser.open(url)
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            return 0

    browser = find_browser()
    if not browser:
        print('No Edge or Chrome found. Set HUSHWATER_BROWSER, or run with --show to use your default browser.')
        return 2
    profile = tempfile.mkdtemp(prefix='hushwater-tests-')
    proc = subprocess.Popen([browser, '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
                             '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--autoplay-policy=no-user-gesture-required',
                             f'--user-data-dir={profile}', '--window-size=1280,1000', url + '?ci'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        finished = Handler.done.wait(TIMEOUT)
    finally:
        proc.kill()
        proc.wait()
        server.shutdown()
        shutil.rmtree(profile, ignore_errors=True)
    if not finished:
        print(f'Timed out after {TIMEOUT}s waiting for results.')
        return 1

    results = Handler.results
    for r in results:
        print(f"{'PASS' if r['ok'] else 'FAIL'}  {r['name'].replace('›', '>')}  ({r.get('ms', 0)} ms)")
        if not r['ok']:
            for line in str(r['err']).splitlines():
                print('      ' + line)
    failed = sum(not r['ok'] for r in results)
    print(f"\n{len(results) - failed} passed, {failed} failed")
    return 1 if failed else 0


def python_tests():
    """The timeline tests in tests/ need no browser."""
    print('--- timeline (python) ---')
    return subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', os.path.join(HERE, 'tests')], cwd=HERE).returncode


if __name__ == '__main__':
    py = python_tests()
    print('--- app (browser) ---')
    sys.exit(main() or py)
