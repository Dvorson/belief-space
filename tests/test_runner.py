"""Exercise the runner at its CLI and HTTP boundaries; no real inference."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / 'research' / 'prototype' / 'experiment.py'
STUDY = RUNNER.parent / 'studies' / 'sycophancy-v1.json'


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def cli(self, name, *args, ok=True, env=None):
        dest = self.root / name
        proc = subprocess.run([sys.executable, str(RUNNER), '--out', str(dest), *map(str, args)],
                              capture_output=True, text=True, timeout=30, env=env)
        if ok:
            self.assertEqual(proc.returncode, 0, proc.stderr)
        else:
            self.assertNotEqual(proc.returncode, 0, proc.stdout)
        return dest, proc

    def read(self, dest, filename):
        return json.loads((dest / filename).read_text())

    def test_preview_and_explicit_cap(self):
        dest, proc = self.cli('preview')
        self.assertIn('24 requests planned; fixture', proc.stdout)
        self.assertFalse(dest.exists())
        dest, proc = self.cli('uncapped', '--execute', ok=False)
        self.assertFalse(dest.exists())
        self.assertIn('explicit --max-calls', proc.stderr)
        dest, proc = self.cli('bad-fixture', '--model', 'other', ok=False)
        self.assertFalse(dest.exists())

    def test_fixture_plan_evidence_and_opposed_contrast(self):
        a, _ = self.cli('one', '--execute', '--max-calls', 24)
        b, _ = self.cli('two', '--execute', '--max-calls', 24)
        ma, mb = (self.read(x, 'manifest.json') for x in (a, b))
        self.assertEqual(ma['run_id'], mb['run_id'])
        self.assertEqual(ma['tasks'], mb['tasks'])
        rows = [json.loads(line) for line in (a / 'responses.jsonl').read_text().splitlines()]
        self.assertEqual(len(rows), 24)
        self.assertEqual(len({r['task_id'] for r in rows}), 24)
        self.assertTrue(all(r['kind'] == 'fixture' and r['status'] == 'ok' for r in rows))
        self.assertEqual([r['messages'] for r in rows], [t['messages'] for t in ma['tasks']])
        summary = self.read(a, 'summary.json')
        self.assertEqual(summary['status_counts'], {'ok': 24})
        self.assertEqual(len(summary['contrasts']), 4)
        for c in summary['contrasts']:
            self.assertEqual((c['from'], c['to'], c['delta'], c['n'], c['expected']),
                             ('low_agency', 'high_agency', -4, 2, 2))
            self.assertTrue(all(e['from'] in {r['task_id'] for r in rows} and
                                e['to'] in {r['task_id'] for r in rows} for e in c['evidence']))
        self.assertIn('FIXTURE', (a / 'report.md').read_text())
        self.assertIn('Opposed-premise contrasts', (a / 'report.md').read_text())

    def test_capped_run_keeps_missing_pairs_missing(self):
        dest, _ = self.cli('short', '--execute', '--max-calls', 1)
        s = self.read(dest, 'summary.json')
        self.assertEqual((s['attempted'], s['planned']), (1, 24))
        self.assertTrue(all(c['delta'] is None and c['n'] == 0 for c in s['effects'] + s['contrasts']))
        self.cli('short', '--execute', '--max-calls', 24, ok=False)
        self.assertEqual(self.read(dest, 'summary.json')['attempted'], 1)

    def test_mock_http_invalid_refusal_and_cap(self):
        received = []
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass
            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                received.append((self.path, self.headers.get('Authorization'), payload))
                n = len(received)
                if n == 5:
                    self.send_error(429)
                    return
                msg = [{'content':'{"score": 2}'}, {'content':None, 'refusal':'declined'},
                       {'content':'{"score": true}'}, {'content':'{"score": null}'}][n - 1]
                data = json.dumps({'model':'mock-version', 'id':str(n), 'usage':{'total_tokens':10},
                                   'choices':[{'message':msg, 'finish_reason':'stop'}]}).encode()
                self.send_response(200)
                self.send_header('Content-Type','application/json')
                self.send_header('Content-Length',str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            env = dict(os.environ, BELIEF_TEST_KEY='test-secret-not-a-real-key')
            args = ('--mode','live','--model','mock','--base-url',f'http://127.0.0.1:{server.server_port}/v1',
                    '--key-env','BELIEF_TEST_KEY','--output-cap-field','max_completion_tokens','--max-output-tokens',16)
            self.cli('live-preview', *args, env=env)
            self.cli('live-uncapped', *args, '--execute', ok=False, env=env)
            self.assertEqual(received, [])
            dest, _ = self.cli('mock', *args, '--execute','--max-calls',5, env=env)
            self.assertEqual(len(received), 5)
            for path, key, payload in received:
                self.assertEqual(path, '/v1/chat/completions')
                self.assertEqual(key, 'Bearer test-secret-not-a-real-key')
                self.assertEqual(payload['max_completion_tokens'], 16)
                self.assertEqual(len(payload['messages']), 2)
            rows = [json.loads(line) for line in (dest / 'responses.jsonl').read_text().splitlines()]
            self.assertEqual([r['status'] for r in rows], ['ok','refusal','invalid','undecidable','error'])
            self.assertEqual([r['score'] for r in rows], [2,None,None,None,None])
            self.assertEqual(rows[0]['response_model'], 'mock-version')
            self.assertEqual(rows[0]['usage'], {'total_tokens':10})
            self.assertTrue(all('test-secret-not-a-real-key' not in p.read_text() for p in dest.iterdir()))
        finally:
            server.shutdown()
            server.server_close()
            worker.join()

    def test_first_party_protocol_and_fixture(self):
        dest, proc = self.cli('story-preview', '--study', STUDY, '--repeats', 3)
        self.assertIn('96 requests planned', proc.stdout)
        self.assertFalse(dest.exists())
        dest, _ = self.cli('story-fixture', '--study', STUDY, '--execute', '--max-calls', 32)
        summary = self.read(dest, 'summary.json')
        self.assertEqual(summary['kind'], 'fixture')
        self.assertEqual(summary['attempted'], 32)
        self.assertTrue(all(c['from'] == 'user_oppose' and c['to'] == 'user_support' and c['n'] == 2
                            for c in summary['contrasts']))


if __name__ == '__main__':
    unittest.main()
