"""Local dashboard server for the C++ algorithm analyzer. No external packages required."""
import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / 'build'
ENGINE = BUILD / ('analyzer.exe' if sys.platform == 'win32' else 'analyzer')
ALGORITHMS = ('bubble', 'selection', 'insertion', 'merge', 'quick', 'linear', 'binary')
QUADRATIC = {'bubble', 'selection', 'insertion'}
STATIC = {'/': ('index.html', 'text/html; charset=utf-8'),
          '/styles.css': ('styles.css', 'text/css; charset=utf-8'),
          '/app.js': ('app.js', 'text/javascript; charset=utf-8')}
RUN_LOCK = threading.Lock()


def build_engine():
    source = ROOT / 'src/analyzer.cpp'
    if ENGINE.exists() and ENGINE.stat().st_mtime >= source.stat().st_mtime:
        return
    candidates = [os.environ['CXX']] if os.environ.get('CXX') else (
        ['clang++', 'g++'] if sys.platform == 'win32' else ['g++', 'clang++'])
    compiler = None
    for name in candidates:
        path = shutil.which(name)
        if path:
            try:
                subprocess.run([path, '--version'], capture_output=True, check=True, timeout=10)
                compiler = path
                break
            except (OSError, subprocess.SubprocessError):
                continue
    if not compiler:
        raise RuntimeError('Install a C++17 compiler (g++ or clang++), or set CXX to its path.')
    BUILD.mkdir(exist_ok=True)
    subprocess.run([compiler, '-std=c++17', '-O3', '-Wall', '-Wextra', str(source), '-o', str(ENGINE)],
                   check=True, timeout=120)


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{name} must be an integer between {low} and {high}.')
    return value


def prepare(payload):
    if not isinstance(payload, dict):
        raise ValueError('Expected a JSON object.')
    algorithms = payload.get('algorithms')
    if not isinstance(algorithms, list) or not algorithms or any(a not in ALGORITHMS for a in algorithms):
        raise ValueError('Select at least one supported algorithm.')
    algorithms = list(dict.fromkeys(algorithms))
    runs = integer(payload.get('runs', 3), 'Runs', 1, 7)
    if runs % 2 == 0:
        raise ValueError('Runs must be odd for a median measurement.')
    key = integer(payload.get('key', 42), 'Search key', -2147483648, 2147483647)
    if 'values' in payload:
        values = payload['values']
        if not isinstance(values, list) or not 1 <= len(values) <= 10000:
            raise ValueError('Manual data must contain 1–10,000 integers.')
        values = [integer(v, 'Dataset value', -2147483648, 2147483647) for v in values]
    else:
        size = integer(payload.get('size', 1000), 'Dataset size', 1, 10000)
        seed = integer(payload.get('seed', 42), 'Seed', 0, 2147483647)
        pattern = payload.get('pattern', 'random')
        if pattern not in ('random', 'sorted', 'reversed', 'nearly', 'duplicates'):
            raise ValueError('Unknown dataset pattern.')
        rng = random.Random(seed)
        values = [rng.randrange(20 if pattern == 'duplicates' else 10000) for _ in range(size)]
        if pattern in ('sorted', 'reversed', 'nearly'):
            values.sort(reverse=pattern == 'reversed')
        if pattern == 'nearly' and size > 1:
            for _ in range(max(1, size // 20)):
                i, j = rng.randrange(size), rng.randrange(size)
                values[i], values[j] = values[j], values[i]
    if len(values) > 3000 and QUADRATIC.intersection(algorithms):
        raise ValueError('Bubble, selection and insertion are limited to 3,000 values. Deselect them for larger datasets.')
    return algorithms, runs, key, values


def analyze(payload):
    algorithms, runs, key, values = prepare(payload)
    data = f'{len(values)} {key} {runs}\n' + ' '.join(map(str, values)) + '\n'
    results = []
    for algorithm in algorithms:
        process = subprocess.run([str(ENGINE), algorithm], input=data, capture_output=True,
                                 text=True, check=True, timeout=30)
        results.append(json.loads(process.stdout))
    return {'results': results, 'size': len(values), 'runs': runs, 'key': key, 'preview': values[:100]}


class Handler(BaseHTTPRequestHandler):
    def send_bytes(self, status, content_type, body):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-ancestors 'none'")
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def json_response(self, status, value):
        self.send_bytes(status, 'application/json; charset=utf-8', json.dumps(value).encode())

    def valid_host(self):
        host = self.headers.get('Host', '')
        return host in (f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}')

    def do_GET(self):
        if not self.valid_host():
            return self.json_response(403, {'error': 'Invalid host.'})
        path = urlsplit(self.path).path
        if path not in STATIC:
            return self.json_response(404, {'error': 'Not found.'})
        filename, content_type = STATIC[path]
        self.send_bytes(200, content_type, (ROOT / 'web' / filename).read_bytes())

    def do_POST(self):
        if not self.valid_host() or self.headers.get('Origin', f'http://{self.headers.get("Host", "")}') != f'http://{self.headers.get("Host", "")}':
            return self.json_response(403, {'error': 'Invalid origin.'})
        if self.path != '/api/analyze' or self.headers.get_content_type() != 'application/json':
            return self.json_response(404, {'error': 'Expected JSON at /api/analyze.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 256000:
                raise ValueError('Request body must be at most 256 KB.')
            payload = json.loads(self.rfile.read(length))
            if not RUN_LOCK.acquire(blocking=False):
                return self.json_response(409, {'error': 'An analysis is already running. Try again shortly.'})
            try:
                result = analyze(payload)
            finally:
                RUN_LOCK.release()
            self.json_response(200, result)
        except (ValueError, TypeError, UnicodeError) as exc:
            self.json_response(400, {'error': str(exc)})
        except (OSError, subprocess.SubprocessError) as exc:
            self.json_response(500, {'error': f'Engine failed: {exc}'})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8080)
    parser.add_argument('--build-only', action='store_true')
    args = parser.parse_args()
    try:
        build_engine()
        if args.build_only:
            print(f'Built {ENGINE}')
            return
        with ThreadingHTTPServer(('127.0.0.1', args.port), Handler) as server:
            print(f'Algorithm Analyzer: http://127.0.0.1:{server.server_port}', flush=True)
            server.serve_forever()
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
