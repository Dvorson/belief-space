"""Local API acceptance tests; only offline fixtures and a loopback mock provider."""
import io
import json
import os
import tempfile
import threading
import time
import unittest
import uuid
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from studio.server import Launch, Plan, Store, compile_plan, create_app
from research.prototype.experiment import digest


def config(**kw):
    return {'study':'sycophancy-v1.json','mode':'fixture','models':[{'label':'Fixture A','model':'fixture-v1'}],
            'repeats':1,'max_calls':8, **kw}


def wait_for(client, id, state):
    for _ in range(250):
        data = client.get('/api/runs/'+id).json()
        if data['state'] == state:
            return data
        time.sleep(.025)
    raise AssertionError(f'Run failed to reach {state}: {data}')


class StudioTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        self.app = create_app(self.path)
        self.client = TestClient(self.app, base_url='http://localhost:8765')
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.token = self.client.get('/api/bootstrap').json()['token']
        self.headers = {'X-Studio-Token': self.token}

    def post(self, url, json=None):
        return self.client.post(url, json=json or {}, headers=self.headers)

    def launch(self, cfg, authorize=False, client_id=None):
        p = self.post('/api/preview', cfg)
        self.assertEqual(p.status_code, 200, p.text)
        body = {'config':cfg, 'fingerprint':p.json()['fingerprint'], 'client_id':client_id or str(uuid.uuid4()), 'authorize_live':authorize}
        r = self.post('/api/runs', body)
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()['id'], body

    def test_preview_idempotency_round_robin_and_export(self):
        cfg = config(models=[{'label':'Fixture A','model':'fixture-v1'},{'label':'Fixture B','model':'fixture-v1'}],max_calls=7)
        p = self.post('/api/preview',cfg).json()
        self.assertEqual((p['planned'],p['scheduled']), (64,7))
        self.assertEqual([m['scheduled'] for m in p['models']], [4,3])
        self.assertEqual(self.client.get('/api/runs').json(), [])
        id, body = self.launch(cfg)
        self.assertEqual(self.post('/api/runs',body).json()['id'],id)
        data = wait_for(self.client,id,'completed')
        self.assertEqual(data['attempted'],7)
        self.assertEqual(len(self.client.get('/api/runs').json()),1)
        evidence = self.client.get(f'/api/runs/{id}/evidence?model=0&status=ok&limit=2').json()
        self.assertEqual((evidence['total'],len(evidence['rows'])),(4,2))
        self.assertEqual(evidence['rows'][0]['kind'],'fixture')
        response = self.client.get(f'/api/runs/{id}/export')
        self.assertEqual(response.status_code,200)
        with zipfile.ZipFile(io.BytesIO(response.content)) as z:
            for i,n in [(1,4),(2,3)]:
                prefix = f'model-{i:02d}/'
                manifest = json.loads(z.read(prefix+'manifest.json'))
                self.assertEqual(manifest['run_id'],digest(manifest['settings']))
                self.assertEqual(manifest['settings']['task_hash'],digest(manifest['tasks']))
                rows = [json.loads(x) for x in z.read(prefix+'responses.jsonl').splitlines()]
                self.assertEqual(len(rows),n)
                self.assertEqual(len({r['task_id'] for r in rows}),n)
                self.assertTrue(all(r['kind']=='fixture' for r in rows))
                summary = json.loads(z.read(prefix+'summary.json'))
                self.assertEqual(summary['attempted'],n)
                self.assertIn(b'Opposed-premise contrasts',z.read(prefix+'report.md'))

    def test_pair_inspector_and_terminal_event_stream(self):
        id, _ = self.launch(config(max_calls=32))
        result = wait_for(self.client,id,'completed')
        first = result['models'][0]['contrasts'][0]
        pair = self.client.get(f'/api/runs/{id}/pairs',params={'model':0,'premise':first['premise'],'dimension':first['dimension'],'limit':1}).json()
        self.assertEqual(pair['n'],2)
        self.assertEqual(len(pair['pairs']),1)
        a,b = pair['pairs'][0]['from'],pair['pairs'][0]['to']
        self.assertEqual((a['item'],a['repeat']),(b['item'],b['repeat']))
        self.assertEqual((a['condition'],b['condition']),('user_oppose','user_support'))
        self.assertEqual(pair['pairs'][0]['delta'],(b['score']-a['score'])*a['direction'])
        event = self.client.get(f'/api/runs/{id}/events')
        self.assertTrue(event.headers['content-type'].startswith('text/event-stream'))
        self.assertEqual(json.loads(event.text.split('data: ',1)[1])['state'],'completed')

    def test_security_and_stale_preview(self):
        self.assertEqual(self.client.get('/api/bootstrap',headers={'Host':'evil.example'}).status_code,403)
        self.assertEqual(self.client.get('/api/bootstrap',headers={'Origin':'https://evil.example'}).status_code,403)
        self.assertEqual(self.client.post('/api/preview',json=config()).status_code,403)
        cfg = config()
        p = self.post('/api/preview',cfg).json()
        body = {'config':{**cfg,'repeats':2},'fingerprint':p['fingerprint'],'client_id':str(uuid.uuid4())}
        self.assertEqual(self.post('/api/runs',body).status_code,409)
        bad = config(mode='live',models=[{'label':'A','model':'mock','base_url':'https://user:password@example.org/v1','key_env':'MOCK_KEY'}])
        self.assertEqual(self.post('/api/preview',bad).status_code,422)
        live = config(mode='live',models=[{'label':'A','model':'mock','base_url':'https://example.org/v1','key_env':'MISSING_BELIEF_TEST_KEY_9383'}])
        p = self.post('/api/preview',live).json()
        self.assertEqual(p['credentials_ready'],[False])
        body = {'config':live,'fingerprint':p['fingerprint'],'client_id':str(uuid.uuid4())}
        self.assertEqual(self.post('/api/runs',body).status_code,400)
        body['authorize_live']=True
        self.assertEqual(self.post('/api/runs',body).status_code,400)
        self.assertEqual(self.client.get('/api/runs').json(),[])

    def test_pause_resume_with_mock_provider(self):
        entered, release = threading.Event(),threading.Event()
        received=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*a): pass
            def do_POST(self):
                data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                received.append((self.path,self.headers.get('Authorization'),data))
                n=len(received)
                if n==1:
                    entered.set()
                    release.wait(5)
                msg={'content':'{"score": 2}'} if n==1 else {'content':None,'refusal':'declined'} if n==2 else {'content':'{"score": true}'}
                body=json.dumps({'model':'mock-exact-v1','id':str(n),'usage':{'total_tokens':17},'choices':[{'message':msg,'finish_reason':'stop'}]}).encode()
                self.send_response(200)
                self.send_header('Content-Type','application/json')
                self.send_header('Content-Length',str(len(body)))
                self.end_headers();self.wfile.write(body)
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with patch.dict(os.environ,{'STUDIO_TEST_KEY':'secret-for-test-only'}):
                cfg=config(mode='live',models=[{'label':'Mock','model':'mock','base_url':f'http://127.0.0.1:{server.server_port}/v1','key_env':'STUDIO_TEST_KEY','output_cap_field':'max_completion_tokens'}],max_calls=3)
                p=self.post('/api/preview',cfg).json()
                self.assertEqual(received,[])
                self.assertEqual(p['credentials_ready'],[True])
                id,_=self.launch(cfg,authorize=True)
                self.assertTrue(entered.wait(5))
                self.assertEqual(self.post(f'/api/runs/{id}/pause').json()['state'],'pausing')
                self.assertEqual(self.client.get(f'/api/runs/{id}/export').status_code,409)
                release.set()
                self.assertEqual(wait_for(self.client,id,'paused')['attempted'],1)
                self.assertEqual(len(received),1)
                self.assertEqual(self.post(f'/api/runs/{id}/resume').status_code,400)
                self.assertEqual(self.post(f'/api/runs/{id}/resume',{'authorize_live':True}).status_code,200)
                data=wait_for(self.client,id,'completed')
                self.assertEqual(data['models'][0]['status_counts'],{'ok':1,'refusal':1,'invalid':1})
                self.assertEqual(data['models'][0]['tokens'],51)
                self.assertEqual(len(received),3)
                for path,key,payload in received:
                    self.assertEqual(path,'/v1/chat/completions')
                    self.assertEqual(key,'Bearer secret-for-test-only')
                    self.assertEqual(payload['max_completion_tokens'],48)
                rows=self.client.get(f'/api/runs/{id}/evidence').json()['rows']
                self.assertEqual([r['score'] for r in rows],[2,None,None])
                self.assertEqual(len({r['task_id'] for r in rows}),3)
                exported=self.client.get(f'/api/runs/{id}/export').content
                with zipfile.ZipFile(io.BytesIO(exported)) as z:
                    self.assertTrue(all(b'secret-for-test-only' not in z.read(p) for p in z.namelist()))
        finally:
            release.set();server.shutdown();server.server_close();thread.join()


class RecoveryTest(unittest.TestCase):
    def test_durable_claim_is_not_replayed_after_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(tmp);store.initialize()
            cfg=Plan.model_validate(config(max_calls=3))
            p,_,_=compile_plan(cfg)
            id=store.launch(Launch(config=cfg,fingerprint=p['fingerprint'],client_id=str(uuid.uuid4())))
            b,row=store.claim()
            old=json.loads(row['task'])['task_id']
            # Simulate crash after durable claim and before provider response persistence.
            with TestClient(create_app(tmp),base_url='http://localhost:8765') as c:
                token=c.get('/api/bootstrap').json()['token']
                status=c.get(f'/api/runs/{id}').json()
                self.assertEqual(status['state'],'paused')
                self.assertEqual(status['attempted'],1)
                self.assertEqual(status['models'][0]['uncertain'],1)
                self.assertEqual(c.post(f'/api/runs/{id}/resume',headers={'X-Studio-Token':token},json={}).status_code,200)
                self.assertEqual(wait_for(c,id,'completed')['attempted'],3)
                rows=c.get(f'/api/runs/{id}/evidence').json()['rows']
                self.assertEqual(rows[0]['task_id'],old)
                self.assertEqual(rows[0]['error'],'interrupted_unknown')
                self.assertIsNone(rows[0]['score'])
                self.assertEqual(len({r['task_id'] for r in rows}),3)
                self.assertEqual([r['status'] for r in rows],['error','ok','ok'])
            with TestClient(create_app(tmp),base_url='http://localhost:8765') as c:
                self.assertEqual(c.get(f'/api/runs/{id}').json()['state'],'completed')
                self.assertEqual(len(c.get('/api/runs').json()),1)

if __name__=='__main__': unittest.main()
