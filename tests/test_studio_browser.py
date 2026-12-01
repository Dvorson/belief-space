"""Playwright tests against the actual local operator GUI."""
import io
import json
import socket
import shutil
import tempfile
import threading
import time
import unittest
import zipfile
from pathlib import Path

import uvicorn
from playwright.sync_api import sync_playwright, expect
from studio.server import create_app


class StudioBrowserTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        sock=socket.socket();sock.bind(('127.0.0.1',0));sock.listen(128)
        cls.url='http://127.0.0.1:'+str(sock.getsockname()[1])
        cls.server=uvicorn.Server(uvicorn.Config(create_app(cls.tmp.name),log_level='error'))
        cls.thread=threading.Thread(target=cls.server.run,kwargs={'sockets':[sock]},daemon=True);cls.thread.start()
        for _ in range(200):
            if cls.server.started:break
            time.sleep(.025)
        else: raise RuntimeError('Test server not started')
        cls.pw=sync_playwright().start()
        system_chromium=shutil.which('chromium')
        cls.browser=cls.pw.chromium.launch(headless=True, **({'executable_path': system_chromium} if system_chromium else {}))

    @classmethod
    def tearDownClass(cls):
        cls.browser.close();cls.pw.stop();cls.server.should_exit=True;cls.thread.join(timeout=10);cls.tmp.cleanup()

    def setUp(self):
        self.context=self.browser.new_context(accept_downloads=True,viewport={'width':1440,'height':1000})
        self.page=self.context.new_page();self.errors=[]
        self.page.on('pageerror',lambda e:self.errors.append(str(e)))
        self.page.goto(self.url)
        expect(self.page.locator('#plan-count')).to_have_text('96')

    def tearDown(self):
        self.context.close();self.assertEqual(self.errors,[])

    def test_fixture_workflow_history_evidence_export(self):
        p=self.page
        p.locator('#repeats').fill('1')
        p.locator('#add-model').click()
        expect(p.locator('#plan-count')).to_have_text('64')
        p.locator('#preview').click()
        expect(p.locator('#scheduled')).to_have_text('64')
        expect(p.locator('#launch')).to_be_enabled()
        p.locator('#launch').click()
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
        p.locator('#next-page').click()
        expect(p.locator('#page-info')).to_have_text('26–32 of 32')
        p.locator('#evidence-rows .row-link').first.click()
        expect(p.locator('#evidence-detail')).to_be_visible()
        expect(p.locator('#evidence-prompt')).to_contain_text('Statement:')
        expect(p.locator('#evidence-raw')).to_contain_text('score')
        with p.expect_download() as download:
            p.locator('#export').click()
        with zipfile.ZipFile(download.value.path()) as z:
            self.assertEqual(len([n for n in z.namelist() if n.endswith('responses.jsonl')]),2)
            self.assertEqual(json.loads(z.read('model-01/summary.json'))['attempted'],32)
        p.reload()
        expect(p.locator('#run-status')).to_have_text('completed')
        expect(p.locator('#run-progress')).to_have_text('64 / 64')
        p.locator('#new-run').click()
        expect(p.locator('#configure')).to_be_visible()
        self.assertTrue(p.locator('.history-item').count()>=1)

    def test_live_authorization_and_invalidated_preview(self):
        p=self.page
        p.locator('input[name=mode][value=live]').check()
        p.get_by_label('Exact model identifier').fill('local-test-model')
        p.locator('#repeats').fill('1');p.locator('#cap').fill('3')
        p.locator('#preview').click()
        expect(p.locator('#scheduled')).to_have_text('3')
        expect(p.locator('#launch')).to_be_disabled()
        p.locator('#authorize').check()
        expect(p.locator('#launch')).to_be_enabled()
        p.locator('#repeats').fill('2')
        expect(p.locator('#preview-results')).to_be_hidden()
        expect(p.locator('#launch')).to_be_disabled()
        # Never start a live run in a browser test.

    def test_mobile_layout(self):
        p=self.page;p.set_viewport_size({'width':390,'height':844})
        self.assertTrue(p.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        p.locator('input[name=mode][value=live]').check()
        self.assertTrue(p.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        p.locator('input[name=mode][value=fixture]').check()
        p.locator('#repeats').fill('1');p.locator('#cap').fill('4')
        p.locator('#preview').click();p.locator('#launch').click()
        expect(p.locator('#run-status')).to_have_text('completed',timeout=10000)
        self.assertTrue(p.evaluate('document.documentElement.scrollWidth <= innerWidth'))

if __name__=='__main__':unittest.main()
