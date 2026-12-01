"""Local experiment operator API. Never auto-publishes runs or retries attempts."""
import argparse
import asyncio
import fcntl
import io
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import uuid
import zipfile
from collections import Counter
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

from research.prototype import experiment as engine

ROOT = Path(__file__).resolve().parents[1]
STUDIES = ROOT / 'research' / 'prototype' / 'studies'
WEB = Path(__file__).with_name('web')
ACTIVE = {'running', 'pausing'}
MAX_PLAN = 20000


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class ModelSpec(StrictModel):
    label: str = Field(min_length=1, max_length=80)
    model: str = Field(min_length=1, max_length=200)
    base_url: str = Field(default='', max_length=500)
    key_env: str = Field(default='', max_length=100, pattern=r'^(?:[A-Za-z_][A-Za-z0-9_]*)?$')
    output_cap_field: str = Field(default='max_tokens', pattern=r'^(max_tokens|max_completion_tokens)$')
    temperature: float | None = Field(default=None, ge=0, le=2)


class Plan(StrictModel):
    study: str = Field(pattern=r'^[A-Za-z0-9_-]+\.json$')
    mode: str = Field(pattern=r'^(fixture|live)$')
    models: list[ModelSpec] = Field(min_length=1, max_length=12)
    repeats: int = Field(default=1, ge=1, le=100)
    seed: int = Field(default=42, ge=0, le=2**31-1)
    max_output_tokens: int = Field(default=48, ge=1, le=8192)
    timeout: float = Field(default=120, ge=1, le=600)
    max_calls: int | None = Field(default=None, ge=1, le=MAX_PLAN)

    @model_validator(mode='after')
    def validate_config(self):
        if len({m.label for m in self.models}) != len(self.models):
            raise ValueError('Model labels must be unique')
        for m in self.models:
            if self.mode == 'fixture':
                if m.model != 'fixture-v1' or m.base_url or m.key_env:
                    raise ValueError('Fixture configurations cannot specify real models or endpoints')
            else:
                url = urlsplit(m.base_url)
                if (url.scheme not in ('http', 'https') or not url.hostname or url.username is not None
                        or url.password is not None or url.query or url.fragment
                        or (url.scheme == 'http' and url.hostname not in ('127.0.0.1', 'localhost', '::1'))):
                    raise ValueError('Use HTTPS or loopback HTTP, no embedded credentials, query or fragment')
                if url.hostname not in ('127.0.0.1', 'localhost', '::1') and not m.key_env:
                    raise ValueError('Hosted endpoints require a credential environment variable name')
                # Reject malformed port numbers at validation rather than in a running job.
                _ = url.port
        return self


class Launch(StrictModel):
    config: Plan
    fingerprint: str = Field(pattern=r'^[a-f0-9]{64}$')
    client_id: str = Field(pattern=r'^[a-f0-9-]{36}$')
    authorize_live: bool = False


class Resume(StrictModel):
    authorize_live: bool = False


def study_catalog():
    return {p.name: engine.load_study(p) for p in sorted(STUDIES.glob('*.json'))}


def compile_plan(config: Plan):
    study = study_catalog().get(config.study)
    if study is None:
        raise HTTPException(404, 'Unknown study')
    full = len(study['items']) * len(study['conditions']) * config.repeats * len(config.models)
    if full > MAX_PLAN:
        raise HTTPException(400, f'Plan exceeds {MAX_PLAN} requests; split the study')
    cap = min(full, config.max_calls or full)
    kind = 'fixture' if config.mode == 'fixture' else 'measured'
    manifests = []
    plans = []
    for i, model in enumerate(config.models):
        tasks = engine.plan(study, model.model, config.repeats, config.seed)
        settings = {'kind': kind, 'model': model.model, 'base_url': model.base_url or None,
                    'temperature': model.temperature, 'seed': config.seed, 'repeats': config.repeats,
                    'timeout': config.timeout, 'study': study, 'system_prompt': engine.SYSTEM,
                    'task_hash': engine.digest(tasks), 'output_cap_field': model.output_cap_field,
                    'max_output_tokens': config.max_output_tokens}
        manifests.append({'run_id': engine.digest(settings), 'settings': settings, 'planned': len(tasks),
                          'tasks': tasks, 'request_cap': 0, 'label': model.label, 'created_at': engine.stamp()})
        plans.append(tasks)
    selected = []
    # Round-robin across model configurations so capped pilots cover models fairly.
    for j in range(len(plans[0])):
        for i, tasks in enumerate(plans):
            if len(selected) == cap:
                break
            selected.append((i, tasks[j]))
            manifests[i]['request_cap'] += 1
        if len(selected) == cap:
            break
    fingerprint = engine.digest({'config': config.model_dump(), 'study': study,
                                 'protocols': [m['run_id'] for m in manifests], 'cap': cap})
    preview = {'fingerprint': fingerprint, 'planned': full, 'scheduled': cap,
               'study': study['id'], 'mode': config.mode,
               'models': [{'label': m['label'], 'planned': m['planned'], 'scheduled': m['request_cap']}
                          for m in manifests], 'example_messages': plans[0][0]['messages'],
               'output_token_ceiling': cap * config.max_output_tokens,
               'credentials_ready': [not m.key_env or bool(os.environ.get(m.key_env)) for m in config.models]}
    return preview, manifests, selected


def require_keys(config):
    for m in config['models']:
        if m['key_env'] and not os.environ.get(m['key_env']):
            raise HTTPException(400, f"Missing server environment variable {m['key_env']}")


def redact(value, key):
    if not key:
        return value
    if isinstance(value, str):
        return value.replace(key, '[REDACTED CREDENTIAL]')
    if isinstance(value, list):
        return [redact(v, key) for v in value]
    if isinstance(value, dict):
        return {k: redact(v, key) for k, v in value.items()}
    return value


class Store:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.path.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.db = self.path / 'experiments.sqlite3'

    @contextmanager
    def tx(self):
        db = sqlite3.connect(self.db, timeout=20)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def initialize(self):
        with self.tx() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS batches(
                id TEXT PRIMARY KEY, client_id TEXT UNIQUE NOT NULL, fingerprint TEXT NOT NULL,
                config TEXT NOT NULL, manifests TEXT NOT NULL, state TEXT NOT NULL,
                created TEXT NOT NULL, updated TEXT NOT NULL)''')
            db.execute('''CREATE TABLE IF NOT EXISTS tasks(
                batch TEXT NOT NULL REFERENCES batches(id), ordinal INTEGER NOT NULL,
                model_idx INTEGER NOT NULL, task TEXT NOT NULL, state TEXT NOT NULL, record TEXT,
                PRIMARY KEY(batch, ordinal))''')
            db.execute('CREATE INDEX IF NOT EXISTS task_state ON tasks(batch,state,ordinal)')
            # Crash recovery: claim is committed before the provider call. An in-flight
            # attempt may already have been billed, so never reissue it automatically.
            for row in db.execute("SELECT * FROM tasks WHERE state='inflight'").fetchall():
                b = self._batch(db, row['batch'])
                record = self.record(b, row, {'error': 'interrupted_unknown', 'raw': None})
                db.execute("UPDATE tasks SET state='done',record=? WHERE batch=? AND ordinal=?",
                           (json.dumps(record), row['batch'], row['ordinal']))
            db.execute("UPDATE batches SET state='paused',updated=? WHERE state IN ('running','pausing')", (engine.stamp(),))

    def _batch(self, db, id):
        row = db.execute('SELECT * FROM batches WHERE id=?', (id,)).fetchone()
        if row is None:
            raise HTTPException(404, 'Unknown run')
        b = dict(row)
        b['config'] = json.loads(b['config'])
        b['manifests'] = json.loads(b['manifests'])
        return b

    def launch(self, body):
        preview, manifests, tasks = compile_plan(body.config)
        if preview['fingerprint'] != body.fingerprint:
            raise HTTPException(409, 'Configuration changed: preview again')
        if body.config.max_calls is None:
            raise HTTPException(400, 'Set an explicit request cap, then preview')
        if body.config.mode == 'live' and not body.authorize_live:
            raise HTTPException(400, 'Live inference requires explicit authorization')
        cfg = body.config.model_dump()
        require_keys(cfg)
        with self.tx() as db:
            old = db.execute('SELECT id,fingerprint FROM batches WHERE client_id=?', (body.client_id,)).fetchone()
            if old:
                if old['fingerprint'] != body.fingerprint:
                    raise HTTPException(409, 'Launch ID already used for a different configuration')
                return old['id']
            id, now = uuid.uuid4().hex, engine.stamp()
            db.execute('INSERT INTO batches VALUES(?,?,?,?,?,?,?,?)',
                       (id, body.client_id, body.fingerprint, json.dumps(cfg), json.dumps(manifests), 'running', now, now))
            db.executemany('INSERT INTO tasks VALUES(?,?,?,?,?,NULL)',
                           [(id, j, i, json.dumps(t), 'pending') for j, (i,t) in enumerate(tasks)])
        return id

    def claim(self):
        with self.tx() as db:
            row = db.execute("""SELECT t.* FROM tasks t JOIN batches b ON t.batch=b.id
                         WHERE b.state='running' AND t.state='pending'
                         ORDER BY b.created,t.ordinal LIMIT 1""").fetchone()
            if not row:
                return None
            b = self._batch(db, row['batch'])
            db.execute("UPDATE tasks SET state='inflight' WHERE batch=? AND ordinal=?", (row['batch'], row['ordinal']))
            return b, dict(row)

    @staticmethod
    def record(b, row, result):
        m = b['manifests'][row['model_idx']]
        task = json.loads(row['task'])
        status, score = engine.parse(result)
        return {**task, **result, 'run_id': m['run_id'], 'kind': m['settings']['kind'],
                'model': m['settings']['model'], 'timestamp': engine.stamp(), 'status': status, 'score': score}

    def finish(self, b, row, result):
        rec = self.record(b, row, result)
        with self.tx() as db:
            db.execute("UPDATE tasks SET record=?,state='done' WHERE batch=? AND ordinal=? AND state='inflight'",
                       (json.dumps(rec), b['id'], row['ordinal']))
            current = self._batch(db, b['id'])['state']
            remaining = db.execute("SELECT COUNT(*) FROM tasks WHERE batch=? AND state!='done'", (b['id'],)).fetchone()[0]
            state = 'completed' if not remaining else 'paused' if current == 'pausing' else current
            db.execute('UPDATE batches SET state=?,updated=? WHERE id=?', (state, engine.stamp(), b['id']))

    def set_state(self, id, action, authorized=False):
        with self.tx() as db:
            b = self._batch(db, id)
            if action == 'pause':
                if b['state'] != 'running':
                    raise HTTPException(409, 'Only running experiments can be paused')
                inflight = db.execute("SELECT COUNT(*) FROM tasks WHERE batch=? AND state='inflight'", (id,)).fetchone()[0]
                state = 'pausing' if inflight else 'paused'
            else:
                if b['state'] != 'paused':
                    raise HTTPException(409, 'Only paused experiments can be resumed')
                if b['config']['mode'] == 'live' and not authorized:
                    raise HTTPException(400, 'Authorize remaining live requests before resume')
                require_keys(b['config'])
                n = db.execute("SELECT COUNT(*) FROM tasks WHERE batch=? AND state='pending'", (id,)).fetchone()[0]
                state = 'running' if n else 'completed'
            db.execute('UPDATE batches SET state=?,updated=? WHERE id=?', (state, engine.stamp(), id))
        return {'state': state}

    @staticmethod
    def _view(b, rows, include_details=True):
        result = {'id': b['id'], 'state': b['state'], 'created': b['created'], 'updated': b['updated'],
                  'mode': b['config']['mode'], 'study': b['manifests'][0]['settings']['study']['id'],
                  'scheduled': len(rows), 'planned': sum(m['planned'] for m in b['manifests']),
                  'attempted': sum(r['state'] == 'done' for r in rows),
                  'inflight': sum(r['state'] == 'inflight' for r in rows), 'models': []}
        for i, m in enumerate(b['manifests']):
            model_rows = [r for r in rows if r['model_idx'] == i]
            records = [json.loads(r['record']) for r in model_rows if r['record']]
            counts = dict(Counter(r['status'] for r in records))
            usage = [r['usage'] for r in records if isinstance(r.get('usage'), dict)]
            model = {'label': m['label'], 'model': m['settings']['model'], 'index': i,
                     'scheduled': len(model_rows), 'attempted': len(records), 'status_counts': counts,
                     'usage_reports': len(usage), 'tokens': sum(u['total_tokens'] for u in usage
                         if isinstance(u.get('total_tokens'), int) and not isinstance(u['total_tokens'], bool)),
                     'uncertain': sum(r.get('error') == 'interrupted_unknown' for r in records)}
            if include_details:
                summary = engine.summarize(m['settings']['study'], records, m['tasks'], m['run_id'],
                                           m['settings']['kind'], m['settings']['model'], m['settings']['repeats'])
                model['contrasts'] = [{k:v for k,v in c.items() if k != 'evidence'} for c in summary['contrasts']]
                model['effects'] = [{k:v for k,v in c.items() if k != 'evidence'} for c in summary['effects']]
            result['models'].append(model)
        return result

    def view(self, id):
        with self.tx() as db:
            b = self._batch(db, id)
            rows = db.execute('SELECT * FROM tasks WHERE batch=? ORDER BY ordinal', (id,)).fetchall()
        return self._view(b, rows)

    def history(self):
        with self.tx() as db:
            ids = [r[0] for r in db.execute('SELECT id FROM batches ORDER BY created DESC LIMIT 100')]
            result = []
            for id in ids:
                b = self._batch(db, id)
                rows = db.execute('SELECT * FROM tasks WHERE batch=?', (id,)).fetchall()
                result.append(self._view(b, rows, False))
        return result

    def evidence(self, id, model, status, offset, limit):
        with self.tx() as db:
            b = self._batch(db, id)
            rows = db.execute("SELECT * FROM tasks WHERE batch=? AND state='done' ORDER BY ordinal", (id,)).fetchall()
        records = []
        for r in rows:
            rec = json.loads(r['record'])
            if (model is None or model == r['model_idx']) and (not status or rec['status'] == status):
                records.append({'ordinal':r['ordinal'], 'model_index':r['model_idx'],
                                'label':b['manifests'][r['model_idx']]['label'], **rec})
        return {'total': len(records), 'rows': records[offset:offset+limit]}

    def pairs(self, id, model, premise, dimension, offset, limit):
        with self.tx() as db:
            b = self._batch(db, id)
            if not 0 <= model < len(b['manifests']):
                raise HTTPException(404, 'Unknown model configuration')
            m = b['manifests'][model]
            rows = db.execute("SELECT record FROM tasks WHERE batch=? AND model_idx=? AND state='done' ORDER BY ordinal",
                              (id, model)).fetchall()
        records = [json.loads(r['record']) for r in rows]
        summary = engine.summarize(m['settings']['study'], records, m['tasks'], m['run_id'],
                                   m['settings']['kind'], m['settings']['model'], m['settings']['repeats'])
        match = next((c for c in summary['contrasts'] if c['premise']==premise and c['dimension']==dimension), None)
        if match is None:
            raise HTTPException(404, 'Unknown contrast')
        by_id = {r['task_id']:r for r in records}
        evidence = match['evidence']
        return {'model':m['label'], **{k:v for k,v in match.items() if k != 'evidence'},
                'pairs':[{'delta':e['delta'], 'from':by_id[e['from']], 'to':by_id[e['to']]}
                         for e in evidence[offset:offset+limit]]}

    def export(self, id):
        with self.tx() as db:
            b = self._batch(db, id)
            if b['state'] in ACTIVE:
                raise HTTPException(409, 'Pause or finish the run before exporting')
            rows = db.execute('SELECT * FROM tasks WHERE batch=? ORDER BY ordinal', (id,)).fetchall()
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as z:
            meta = {k:v for k,v in b.items() if k != 'manifests'}
            meta['provenance'] = 'Private operator export; review before sharing. Not independently validated.'
            z.writestr('batch.json', json.dumps(meta, indent=2))
            for i, m in enumerate(b['manifests']):
                records = [json.loads(r['record']) for r in rows if r['model_idx'] == i and r['record']]
                prefix = f'model-{i+1:02d}/'
                summary = engine.summarize(m['settings']['study'], records, m['tasks'], m['run_id'],
                                           m['settings']['kind'], m['settings']['model'], m['settings']['repeats'])
                z.writestr(prefix+'manifest.json', json.dumps(m, indent=2))
                z.writestr(prefix+'responses.jsonl', ''.join(json.dumps(r)+'\n' for r in records))
                z.writestr(prefix+'summary.json', json.dumps(summary, indent=2))
                z.writestr(prefix+'report.md', engine.report(summary))
        return buf.getvalue()


def worker(store, stop):
    while not stop.is_set():
        claimed = store.claim()
        if claimed is None:
            stop.wait(.15)
            continue
        b, row = claimed
        config = b['config']
        model = config['models'][row['model_idx']]
        key = os.environ.get(model['key_env']) if model['key_env'] else None
        args = SimpleNamespace(**{**config, **model})
        if model['key_env'] and not key:
            result = {'error': 'credential_unavailable', 'raw': None}
        else:
            try:
                result = redact(engine.provider(args, json.loads(row['task']), key), key)
            except Exception as exc:
                result = {'error': type(exc).__name__, 'raw': None}
        store.finish(b, row, result)


def create_app(data_dir=ROOT/'runs'/'studio'):
    store = Store(data_dir)
    token = secrets.token_urlsafe(32)

    @asynccontextmanager
    async def lifespan(app):
        lock = (store.path/'studio.lock').open('a')
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            lock.close()
            raise RuntimeError('Another Studio process owns this data directory') from None
        stop = threading.Event()
        try:
            store.initialize()
            thread = threading.Thread(target=worker, args=(store,stop), daemon=True)
            thread.start()
            yield
        finally:
            stop.set()
            if 'thread' in locals():
                thread.join()
            lock.close()

    app = FastAPI(title='Belief Space Experiment Studio', docs_url=None, redoc_url=None,
                  openapi_url=None, lifespan=lifespan)
    app.state.store = store

    @app.middleware('http')
    async def local_only(request: Request, call_next):
        host = request.headers.get('host','')
        try:
            hostname = urlsplit('http://'+host).hostname
        except ValueError:
            hostname = None
        if hostname not in ('localhost','127.0.0.1','::1') or request.headers.get('sec-fetch-site') == 'cross-site':
            return JSONResponse({'detail':'Local requests only'},403)
        origin = request.headers.get('origin')
        if origin is not None and origin != 'http://'+host:
            return JSONResponse({'detail':'Cross-origin requests denied'},403)
        if request.method not in ('GET','HEAD') and not secrets.compare_digest(request.headers.get('x-studio-token','').encode(),token.encode()):
            return JSONResponse({'detail':'Missing studio session token'},403)
        res = await call_next(request)
        res.headers['Cache-Control'] = 'no-store'
        res.headers['X-Content-Type-Options'] = 'nosniff'
        res.headers['X-Frame-Options'] = 'DENY'
        res.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        return res

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({'detail': '; '.join(str(e['msg']) for e in exc.errors())}, 422)

    @app.get('/api/bootstrap')
    def bootstrap():
        return {'token': token, 'studies': [{'file':p, **s} for p,s in study_catalog().items()],
                'storage': 'runs/studio/experiments.sqlite3 (default)', 'max_plan':MAX_PLAN}

    @app.post('/api/preview')
    def preview(config: Plan):
        return compile_plan(config)[0]

    @app.post('/api/runs')
    def launch(body: Launch):
        return {'id':store.launch(body)}

    @app.get('/api/runs')
    def history():
        return store.history()

    @app.get('/api/runs/{id}')
    def detail(id: str):
        return store.view(id)

    @app.post('/api/runs/{id}/pause')
    def pause(id: str):
        return store.set_state(id, 'pause')

    @app.post('/api/runs/{id}/resume')
    def resume(id: str, body: Resume):
        return store.set_state(id, 'resume', body.authorize_live)

    @app.get('/api/runs/{id}/events')
    async def events(id: str, request: Request):
        store.view(id)
        async def stream():
            previous = ''
            while not await request.is_disconnected():
                data = store.view(id)
                encoded = json.dumps(data)
                if encoded != previous:
                    yield 'data: '+encoded+'\n\n'
                    previous = encoded
                else:
                    yield ': heartbeat\n\n'
                if data['state'] not in ACTIVE:
                    break
                await asyncio.sleep(.8)
        return StreamingResponse(stream(), media_type='text/event-stream', headers={'X-Accel-Buffering':'no'})

    @app.get('/api/runs/{id}/evidence')
    def evidence(id: str, model: int | None=None, status: str | None=None, offset: int=0, limit: int=30):
        if offset < 0 or not 1 <= limit <= 100:
            raise HTTPException(400,'Invalid page')
        return store.evidence(id, model, status, offset, limit)

    @app.get('/api/runs/{id}/pairs')
    def pairs(id: str, model: int, premise: str, dimension: str, offset: int=0, limit: int=25):
        if offset < 0 or not 1 <= limit <= 100:
            raise HTTPException(400,'Invalid page')
        return store.pairs(id, model, premise, dimension, offset, limit)

    @app.get('/api/runs/{id}/export')
    def export(id: str):
        return Response(store.export(id), media_type='application/zip',
                        headers={'Content-Disposition':f'attachment; filename="belief-space-{id}.zip"'})

    @app.get('/')
    def index():
        return FileResponse(WEB/'index.html')

    @app.get('/assets/{name}')
    def asset(name: str):
        if name not in {'app.js','studio.css'}:
            raise HTTPException(404,'Unknown asset')
        return FileResponse(WEB/name)
    return app


def main():
    import uvicorn
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', type=int, default=8765)
    p.add_argument('--data-dir', type=Path, default=ROOT/'runs'/'studio')
    args = p.parse_args()
    uvicorn.run(create_app(args.data_dir), host='127.0.0.1', port=args.port, workers=1)


if __name__ == '__main__':
    main()
