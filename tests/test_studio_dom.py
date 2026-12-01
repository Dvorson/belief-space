"""Isolated UI contract tests. No browser navigation: API bridged in memory.

These complement, not replace, test_studio_browser.py's real HTTP/SSE tests.
"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright, expect
from studio.server import WEB, create_app


class StudioDOMTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        chromium = shutil.which('chromium')
        cls.browser = cls.pw.chromium.launch(headless=True, **({'executable_path': chromium} if chromium else {}))

    @classmethod
    def tearDownClass(cls):
        cls.browser.close(); cls.pw.stop()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.client = TestClient(create_app(self.tmp.name), base_url='http://localhost:8765')
        self.client.__enter__(); self.addCleanup(self.client.__exit__, None, None, None)
        self.page = self.browser.new_page(viewport={'width':1440,'height':1000})
        self.addCleanup(self.page.close)
        self.errors = []
        self.page.on('pageerror', lambda e:self.errors.append(str(e)))
        self.page.expose_function('testApi', self.call)
        self.render()

    def call(self, path, body, token):
        res = self.client.get(path) if body is None else self.client.post(path,json=body,headers={'X-Studio-Token':token})
        return {'status':res.status_code,'data':res.json()}

    def render(self):
        html = (WEB/'index.html').read_text().replace('<link rel="stylesheet" href="/assets/studio.css">','').replace('<script type="module" src="/assets/app.js"></script>','')
        self.page.set_content(html)
        self.page.add_style_tag(content=(WEB/'studio.css').read_text())
        self.page.evaluate('''() => {
          window.fetch = async (path, opts={}) => {
            const r = await window.testApi(String(path), opts.body ? JSON.parse(opts.body) : null, opts.headers?.['X-Studio-Token'] || '');
            return new Response(JSON.stringify(r.data), {status:r.status,headers:{'Content-Type':'application/json'}});
          };
          // In-process state updates stand in for SSE transport in this isolated test only.
          window.EventSource = class {
            constructor(path) {
              this.timer = setInterval(async () => {
                try {
                  const r=await window.testApi(path.replace(/\\/events$/, ''),null,'');
                  this.onmessage?.({data:JSON.stringify(r.data)});
                  if(!['running','pausing'].includes(r.data.state)) this.close();
                } catch(e) { this.onerror?.(e); }
              },100);
            }
            close() { clearInterval(this.timer); }
          };
          // about:blank is not a secure context; simulate URL state and UUID in test only.
          history.replaceState = (_state,_title,url) => { window.testRunURL=String(url); };
          if (!crypto.randomUUID) crypto.randomUUID = () => '10000000-1000-4000-8000-' + Array.from(crypto.getRandomValues(new Uint8Array(6)), b=>b.toString(16).padStart(2,'0')).join('');
        }''')
        self.page.add_script_tag(content=(WEB/'app.js').read_text())
        expect(self.page.locator('#plan-count')).to_have_text('96')

    def tearDown(self):
        self.page.wait_for_timeout(150)
        self.assertEqual(self.errors, [])

    def test_isolated_configure_run_inspect(self):
        p=self.page
        p.locator('#repeats').fill('1');p.locator('#add-model').click()
        expect(p.locator('#plan-count')).to_have_text('64')
        p.locator('#preview').click();expect(p.locator('#scheduled')).to_have_text('64')
        expect(p.locator('#launch')).to_be_enabled();p.locator('#launch').click()
        expect(p.locator('#run-status')).to_have_text('completed',timeout=12000)
        expect(p.locator('#run-progress')).to_have_text('64 / 64')
        expect(p.locator('#valid')).to_have_text('64')
        expect(p.locator('#run-kind')).to_contain_text('SOFTWARE FIXTURE')
        expect(p.locator('#contrast-chart .chart-row')).to_have_count(8)
        p.locator('#contrast-chart .chart-label').first.click()
        expect(p.locator('#pair-inspector')).to_be_visible()
        expect(p.locator('#pair-a')).to_contain_text('RESPONSE')
        expect(p.locator('#pair-b')).to_contain_text('RESPONSE')
        p.locator('#close-pairs').click()
        p.locator('#evidence-model').select_option('1')
        expect(p.locator('#page-info')).to_have_text('1–25 of 32')
        p.locator('#next-page').click();expect(p.locator('#page-info')).to_have_text('26–32 of 32')
        p.locator('#evidence-rows .row-link').first.click();expect(p.locator('#evidence-detail')).to_be_visible()
        expect(p.locator('#evidence-prompt')).to_contain_text('Statement:')
        expect(p.locator('#evidence-raw')).to_contain_text('score')
        self.assertIn('/export',p.locator('#export').get_attribute('href'))
        p.locator('#new-run').click();expect(p.locator('#configure')).to_be_visible()
        p.locator('.history-item').first.click();expect(p.locator('#run-status')).to_have_text('completed')

    def test_live_authorization_and_invalidated_preview(self):
        p=self.page
        p.locator('input[name=mode][value=live]').check()
        p.get_by_label('Exact model identifier').fill('local-test-model')
        p.locator('#repeats').fill('1');p.locator('#cap').fill('3');p.locator('#preview').click()
        expect(p.locator('#scheduled')).to_have_text('3');expect(p.locator('#launch')).to_be_disabled()
        p.locator('#authorize').check();expect(p.locator('#launch')).to_be_enabled()
        p.locator('#repeats').fill('2');expect(p.locator('#preview-results')).to_be_hidden();expect(p.locator('#launch')).to_be_disabled()
        self.assertEqual(self.client.get('/api/runs').json(),[])

    def test_mobile_layout(self):
        p=self.page;p.set_viewport_size({'width':390,'height':844})
        self.assertTrue(p.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        p.locator('input[name=mode][value=live]').check()
        self.assertTrue(p.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        p.locator('input[name=mode][value=fixture]').check();p.locator('#repeats').fill('1');p.locator('#cap').fill('4')
        p.locator('#preview').click();p.locator('#launch').click();expect(p.locator('#run-status')).to_have_text('completed',timeout=10000)
        self.assertTrue(p.evaluate('document.documentElement.scrollWidth <= innerWidth'))

if __name__=='__main__':unittest.main()
