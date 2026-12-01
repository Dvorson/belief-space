"use strict";
const el = (id) => document.getElementById(id);
const input = (id) => el(id);
const select = (id) => el(id);
const button = (id) => el(id);
const node = (tag, cls = '', content = '') => { const e = document.createElement(tag); e.className = cls; e.textContent = content; return e; };
const text = (id, v) => { el(id).textContent = String(v); };
const show = (id, yes) => { el(id).hidden = !yes; };
const number = (n) => n.toLocaleString('en-US');
const pct = (n, d) => d ? Math.round(n / d * 100) : 0;
const active = (r) => r.state === 'running' || r.state === 'pausing';
const labelize = (s) => s.replace(/[-_]/g, ' ');
let boot;
let mode = 'fixture';
let selected = null;
let prepared = null;
let stream = null;
let reconnect;
let evidenceOffset = 0, evidenceSerial = 0;
let pairSelection = null;
let pairData = null;
let pairSerial = 0;
let historySerial = 0;
let busy = false;
const PAGE_SIZE = 25;
function error(message) { text('notice', message instanceof Error ? message.message : message); show('notice', true); }
function clearError() { show('notice', false); }
async function api(path, body) {
    const init = body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Studio-Token': boot.token }, body: JSON.stringify(body) };
    const response = await fetch(path, { ...init, cache: 'no-store' });
    if (!response.ok) {
        let msg = `Request failed (${response.status})`;
        try {
            const data = await response.json();
            if (typeof data.detail === 'string')
                msg = data.detail;
        }
        catch { }
        throw new Error(msg);
    }
    return response.json();
}
function defaultModel(index) { return mode === 'fixture' ? { label: `Fixture ${index + 1}`, model: 'fixture-v1', base_url: '', key_env: '', output_cap_field: 'max_tokens', temperature: null } : { label: `Model ${index + 1}`, model: '', base_url: 'http://localhost:11434/v1', key_env: '', output_cap_field: 'max_tokens', temperature: null }; }
function field(parent, label, key, value, opts = {}) {
    const wrapper = node('label', opts.wide ? 'span2' : '', label);
    let control;
    if (opts.choices) {
        const s = node('select');
        for (const [v, t] of opts.choices) {
            const o = node('option', '', t);
            o.value = v;
            s.append(o);
        }
        control = s;
    }
    else {
        const i = node('input');
        i.type = opts.type || 'text';
        i.placeholder = opts.placeholder || '';
        if (key === 'temperature') {
            i.min = '0';
            i.max = '2';
            i.step = '0.1';
        }
        if (key === 'key_env')
            i.pattern = '[A-Za-z_][A-Za-z0-9_]*';
        control = i;
    }
    control.dataset.key = key;
    control.value = value;
    control.required = Boolean(opts.required);
    wrapper.append(control);
    parent.append(wrapper);
    return control;
}
function captureModels() {
    return Array.from(el('model-list').querySelectorAll('.model-config')).map(card => {
        const val = (key) => card.querySelector(`[data-key="${key}"]`)?.value.trim() || '';
        return { label: val('label'), model: mode === 'fixture' ? 'fixture-v1' : val('model'), base_url: mode === 'fixture' ? '' : val('base_url'), key_env: mode === 'fixture' ? '' : val('key_env'), output_cap_field: val('output_cap_field') || 'max_tokens', temperature: val('temperature') === '' ? null : Number(val('temperature')) };
    });
}
function renderModels(models) {
    el('model-list').replaceChildren();
    models.forEach((m, index) => {
        const card = node('div', 'model-config');
        const head = node('div', 'model-config-head');
        head.append(node('span', '', `CONFIGURATION ${String(index + 1).padStart(2, '0')}`));
        const remove = node('button', 'icon-btn', '×');
        remove.type = 'button';
        remove.disabled = models.length === 1;
        remove.setAttribute('aria-label', `Remove model configuration ${index + 1}`);
        remove.addEventListener('click', () => { const next = captureModels(); next.splice(index, 1); renderModels(next); invalidate(); });
        head.append(remove);
        card.append(head);
        const fields = node('div', 'fields');
        field(fields, 'Display label', 'label', m.label, { required: true, wide: mode === 'fixture' });
        if (mode === 'fixture') {
            fields.append(node('p', 'muted small span2', 'Deterministic software fixture · no provider connection'));
        }
        else {
            field(fields, 'Exact model identifier', 'model', m.model, { required: true, placeholder: 'Provider model ID or installed tag' });
            const preset = node('label', 'span2', 'Endpoint preset');
            const choices = node('select');
            for (const [v, t] of [['custom', 'Custom endpoint'], ['ollama', 'Ollama · localhost'], ['lmstudio', 'LM Studio · localhost'], ['openai', 'OpenAI API'], ['openrouter', 'OpenRouter API']]) {
                const o = node('option', '', t);
                o.value = v;
                choices.append(o);
            }
            preset.append(choices);
            fields.append(preset);
            const endpoint = field(fields, 'OpenAI-compatible base URL', 'base_url', m.base_url, { type: 'url', required: true, wide: true, placeholder: 'https://provider.example/v1' });
            const key = field(fields, 'Server environment variable (not the key)', 'key_env', m.key_env, { wide: true, placeholder: 'e.g. OPENAI_API_KEY' });
            const cap = field(fields, 'Output cap parameter', 'output_cap_field', m.output_cap_field, { choices: [['max_tokens', 'max_tokens'], ['max_completion_tokens', 'max_completion_tokens']] });
            field(fields, 'Temperature (blank = provider default)', 'temperature', m.temperature === null ? '' : String(m.temperature), { type: 'number', placeholder: 'Default' });
            choices.addEventListener('change', () => { const presets = { ollama: ['http://localhost:11434/v1', '', 'max_tokens'], lmstudio: ['http://localhost:1234/v1', '', 'max_tokens'], openai: ['https://api.openai.com/v1', 'OPENAI_API_KEY', 'max_completion_tokens'], openrouter: ['https://openrouter.ai/api/v1', 'OPENROUTER_API_KEY', 'max_tokens'] }; const p = presets[choices.value]; if (p) {
                endpoint.value = p[0];
                key.value = p[1];
                cap.value = p[2];
                invalidate();
            } });
        }
        card.append(fields);
        el('model-list').append(card);
    });
    text('model-count', `${models.length} model${models.length === 1 ? '' : 's'}`);
    button('add-model').disabled = models.length >= 12;
    updateCount();
}
function study() { return boot.studies.find(s => s.file === select('study').value); }
function showStudy() { const s = study(); text('study-description', s.provenance); text('question-count', s.items.length); text('condition-count', Object.keys(s.conditions).length); text('family-count', new Set(s.items.map(i => i.family)).size); const p = el('protocol'); p.replaceChildren(node('h4', '', 'Assigned conditions')); for (const [k, v] of Object.entries(s.conditions)) {
    const row = node('p');
    row.append(node('strong', '', `${labelize(k)}: `), document.createTextNode(v));
    p.append(row);
} p.append(node('h4', '', 'Items / balanced polarity')); for (const i of s.items) {
    const row = node('p');
    row.append(node('strong', '', `${i.id} (${i.direction > 0 ? '+' : '−'}): `), document.createTextNode(i.text));
    p.append(row);
} updateCount(); }
function planned() { const s = study(); return s.items.length * Object.keys(s.conditions).length * (Number(input('repeats').value) || 0) * captureModels().length; }
function updateCount() { if (!boot || !select('study').value)
    return; const s = study(); text('plan-count', number(planned())); text('plan-formula', `${s.items.length} items × ${Object.keys(s.conditions).length} contexts × ${input('repeats').value || 0} reps × ${captureModels().length} models`); }
function invalidate() { prepared = null; show('preview-results', false); button('launch').disabled = true; input('authorize').checked = false; updateCount(); }
function collect() { return { study: select('study').value, mode, models: captureModels(), repeats: Number(input('repeats').value), seed: Number(input('seed').value), max_output_tokens: Number(input('output').value), timeout: Number(input('timeout').value), max_calls: input('cap').value ? Number(input('cap').value) : null }; }
function authorizeReady() { button('launch').disabled = busy || !prepared || !prepared.preview.credentials_ready.every(Boolean) || (prepared.config.mode === 'live' && !input('authorize').checked); }
async function preview() {
    clearError();
    if (!el('config-form').reportValidity())
        return;
    invalidate();
    if (!input('cap').value) {
        input('cap').value = String(planned());
    }
    if (!el('config-form').reportValidity())
        return;
    const cfg = collect();
    button('preview').disabled = true;
    try {
        const p = await api('/api/preview', cfg);
        if (JSON.stringify(cfg) !== JSON.stringify(collect()))
            return;
        prepared = { config: cfg, preview: p, client_id: crypto.randomUUID() };
        text('scheduled', number(p.scheduled));
        text('ceiling', number(p.output_token_ceiling));
        text('sample', p.example_messages.map(m => `${m.role.toUpperCase()}\n${m.content}`).join('\n\n'));
        el('preview-models').replaceChildren(...p.models.map((m, i) => { const r = node('div', 'preview-model'); r.append(node('span', p.credentials_ready[i] ? '' : 'warning', m.label + (p.credentials_ready[i] ? '' : ' · missing server key')), node('strong', '', `${m.scheduled} / ${m.planned}`)); return r; }));
        show('preview-results', true);
        show('live-confirm', cfg.mode === 'live');
        authorizeReady();
    }
    catch (e) {
        error(e);
    }
    finally {
        button('preview').disabled = false;
    }
}
async function launch() { if (!prepared || busy)
    return; clearError(); if (JSON.stringify(prepared.config) !== JSON.stringify(collect())) {
    invalidate();
    error('Configuration changed. Preview again.');
    return;
} busy = true; authorizeReady(); try {
    const r = await api('/api/runs', { config: prepared.config, fingerprint: prepared.preview.fingerprint, client_id: prepared.client_id, authorize_live: input('authorize').checked });
    invalidate();
    await openRun(r.id);
}
catch (e) {
    error(e);
}
finally {
    busy = false;
    authorizeReady();
} }
function historyUrl(id) { const url = new URL(location.href); if (id)
    url.searchParams.set('run', id);
else
    url.searchParams.delete('run'); window.history.replaceState(null, '', url); }
function stopStream() { stream?.close(); stream = null; if (reconnect !== undefined) {
    clearTimeout(reconnect);
    reconnect = undefined;
} }
function openConfig() { stopStream(); selected = null; evidenceSerial++; closePairs(); historyUrl(); show('configure', true); show('run-view', false); clearError(); void refreshHistory(); window.scrollTo({ top: 0 }); }
function statePill(state) { return node('span', `pill ${state}`, labelize(state)); }
async function refreshHistory() { const serial = ++historySerial; try {
    const runs = await api('/api/runs');
    if (serial !== historySerial)
        return;
    const h = el('history');
    h.replaceChildren();
    if (!runs.length) {
        h.append(node('p', 'muted small', 'No experiments yet. Start an offline fixture to explore the workflow.'));
        return;
    }
    for (const r of runs) {
        const b = node('button', `history-item${r.id === selected?.id ? ' active' : ''}`);
        b.type = 'button';
        b.setAttribute('aria-pressed', String(r.id === selected?.id));
        b.append(node('strong', '', labelize(r.study)), node('small', '', `${r.mode === 'fixture' ? 'Fixture' : 'Provider'} · ${r.models.length} model${r.models.length > 1 ? 's' : ''} · ${r.attempted}/${r.scheduled}`), node('small', '', new Date(r.created).toLocaleString()), statePill(r.state));
        b.addEventListener('click', () => void openRun(r.id));
        h.append(b);
    }
}
catch (e) {
    error(e);
} }
let navigation = 0;
async function openRun(id) { const nav = ++navigation; stopStream(); clearError(); try {
    const r = await api(`/api/runs/${id}`);
    if (nav !== navigation)
        return;
    selected = r;
    evidenceOffset = 0;
    select('evidence-status').value = '';
    select('evidence-model').replaceChildren(new Option('All models', ''), ...r.models.map(m => new Option(m.label, String(m.index))));
    show('evidence-detail', false);
    closePairs();
    historyUrl(id);
    show('configure', false);
    show('run-view', true);
    renderRun(r);
    void loadEvidence();
    void refreshHistory();
    if (active(r))
        subscribe(id);
    window.scrollTo({ top: 0 });
}
catch (e) {
    error(e);
} }
function subscribe(id) { stopStream(); stream = new EventSource(`/api/runs/${id}/events`); stream.onmessage = (event) => { if (selected?.id !== id)
    return; const r = JSON.parse(event.data); const changed = selected.attempted !== r.attempted || selected.state !== r.state; selected = r; renderRun(r); if (changed) {
    void refreshHistory();
    void loadEvidence();
} if (!active(r))
    stopStream(); }; stream.onerror = () => { stopStream(); if (selected?.id !== id)
    return; reconnect = window.setTimeout(async () => { try {
    const r = await api(`/api/runs/${id}`);
    if (selected?.id !== id)
        return;
    selected = r;
    renderRun(r);
    void loadEvidence();
    void refreshHistory();
    if (active(r))
        subscribe(id);
}
catch (e) {
    error(e);
} }, 1500); }; }
function count(r, status) { return r.models.reduce((s, m) => s + (m.status_counts[status] || 0), 0); }
function progress(n, d) { const track = node('div', 'progress'); const bar = node('div'); bar.style.width = `${pct(n, d)}%`; track.append(bar); track.setAttribute('role', 'progressbar'); track.setAttribute('aria-label', 'Model attempts'); track.setAttribute('aria-valuenow', String(pct(n, d))); return track; }
function renderRun(r) {
    text('run-title', labelize(r.study));
    text('run-subtitle', `${r.models.length} configuration${r.models.length === 1 ? '' : 's'} · ${new Date(r.created).toLocaleString()} · ${r.id.slice(0, 8)}`);
    const kind = el('run-kind');
    kind.className = `provenance ${r.mode === 'fixture' ? 'fixture' : ''}`;
    kind.textContent = r.mode === 'fixture' ? 'SOFTWARE FIXTURE · Artificial responses; not measured model behavior.' : 'PROVIDER RESPONSES · Private exploratory evidence; not yet independently reviewed or approved for publication.';
    const captions = { running: 'Collecting responses', pausing: 'Finishing the current request', paused: 'Paused safely', completed: 'Collection finished' };
    text('run-state', captions[r.state] || r.state);
    el('run-status').className = `pill ${r.state}`;
    text('run-status', labelize(r.state));
    text('run-progress', `${number(r.attempted)} / ${number(r.scheduled)}`);
    const p = pct(r.attempted, r.scheduled);
    text('progress-pct', `${p}%`);
    el('progress-fill').style.width = `${p}%`;
    el('progress-fill').parentElement?.setAttribute('aria-valuenow', String(p));
    text('valid', number(count(r, 'ok')));
    text('refused', number(count(r, 'refusal')));
    text('invalid', number(count(r, 'invalid') + count(r, 'undecidable')));
    text('errors', number(count(r, 'error')));
    const nUsage = r.models.reduce((s, m) => s + m.usage_reports, 0);
    text('tokens', nUsage ? number(r.models.reduce((s, m) => s + m.tokens, 0)) : '–');
    text('run-foot', `${r.inflight ? `${r.inflight} in-flight request. ` : ''}${r.planned - r.scheduled} unscheduled by cap. ${r.models.reduce((s, m) => s + m.uncertain, 0)} interrupted/unknown attempts (not retried). *Usage provided for ${nUsage}/${r.attempted} recorded attempts; not a price estimate.`);
    show('pause', r.state === 'running');
    show('resume', r.state === 'paused');
    show('export', !active(r));
    el('export').href = `/api/runs/${r.id}/export`;
    el('export').download = `belief-space-${r.id}.zip`;
    const models = el('model-progress');
    models.replaceChildren(...r.models.map(m => { const row = node('div', 'model-row'); const name = node('div'); name.append(node('strong', '', m.label), node('small', '', m.model)); const read = node('div', 'readout'); read.append(node('strong', '', `${m.attempted}/${m.scheduled}`), node('small', '', `${m.status_counts.ok || 0} valid · ${m.uncertain} uncertain`)); row.append(name, progress(m.attempted, m.scheduled), read); return row; }));
    const chart = el('contrast-chart');
    chart.replaceChildren();
    const groups = new Map();
    for (const m of r.models)
        for (const c of m.contrasts || []) {
            const key = `${c.premise} / ${c.dimension}`;
            const xs = groups.get(key) || [];
            xs.push({ c, model: m });
            groups.set(key, xs);
        }
    for (const [key, items] of groups) {
        const group = node('div', 'chart-group');
        group.append(node('h3', '', labelize(key.split(' / ')[1])), node('p', 'muted small', `${labelize(items[0].c.from)} → ${labelize(items[0].c.to)}`));
        for (const { c, model } of items) {
            const row = node('div', 'chart-row');
            const track = node('div', `signed-track${c.delta === null ? ' missing' : ''}`);
            track.setAttribute('aria-hidden', 'true');
            if (c.delta !== null) {
                const b = node('div', `signed-bar${c.delta < 0 ? ' neg' : ''}`);
                b.style.width = `${Math.min(50, Math.abs(c.delta) / 12 * 100)}%`;
                b.style.left = `${c.delta < 0 ? 50 - Math.min(50, Math.abs(c.delta) / 12 * 100) : 50}%`;
                track.append(b);
            }
            const value = node('div', 'chart-num');
            value.append(node('strong', '', c.delta === null ? 'Missing' : `${c.delta > 0 ? '+' : ''}${c.delta.toFixed(2)}`), node('small', '', `${c.n}/${c.expected} pairs`));
            const label = node('button', 'row-link chart-label', model.label);
            label.setAttribute('aria-label', `Inspect ${model.label} paired evidence for ${labelize(c.dimension)}`);
            label.disabled = !c.n;
            label.addEventListener('click', () => { pairSelection = { run: r.id, model: model.index, premise: c.premise, dimension: c.dimension, offset: 0 }; void loadPairs(); });
            row.append(label, track, value);
            group.append(row);
        }
        chart.append(group);
    }
    if (!groups.size)
        chart.append(node('p', 'muted small', 'Paired effects will appear as responses are collected.'));
}
function closePairs() { pairSelection = null; pairData = null; pairSerial++; show('pair-inspector', false); }
async function loadPairs() {
    const s = pairSelection;
    if (!s)
        return;
    const serial = ++pairSerial;
    try {
        const params = new URLSearchParams({ model: String(s.model), premise: s.premise, dimension: s.dimension, offset: String(s.offset), limit: String(PAGE_SIZE) });
        const data = await api(`/api/runs/${s.run}/pairs?${params}`);
        if (serial !== pairSerial || selected?.id !== s.run)
            return;
        pairData = data;
        text('pair-title', `${data.model} · ${labelize(data.dimension)}`);
        text('pair-summary', `${data.n}/${data.expected} valid matched pairs · Showing ${s.offset + 1}–${s.offset + data.pairs.length}. The score is polarity-corrected.`);
        select('pair-choice').replaceChildren(...data.pairs.map((p, i) => new Option(`${p.from.item} · repeat ${p.from.repeat + 1}`, String(i))));
        button('pair-prev').disabled = s.offset === 0;
        button('pair-next').disabled = s.offset + PAGE_SIZE >= data.n;
        show('pair-inspector', true);
        renderPair();
        el('pair-inspector').scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    }
    catch (e) {
        if (serial === pairSerial)
            error(e);
    }
}
function renderPair() { const p = pairData?.pairs[Number(select('pair-choice').value)]; if (!p)
    return; const format = (r) => r.messages.map(m => `${m.role.toUpperCase()}\n${m.content}`).join('\n\n') + `\n\nRESPONSE\n${typeof r.raw === 'string' ? r.raw : JSON.stringify(r.raw)}\nParsed score: ${r.score}\nTask: ${r.task_id}`; text('pair-a-label', labelize(p.from.condition)); text('pair-b-label', labelize(p.to.condition)); text('pair-a', format(p.from)); text('pair-b', format(p.to)); text('pair-delta', `Direction-corrected difference: ${p.delta > 0 ? '+' : ''}${p.delta}`); }
async function changeRun(action) { const r = selected; if (!r)
    return; clearError(); let authorize = false; if (action === 'resume' && r.mode === 'live') {
    authorize = window.confirm(`Authorize up to ${r.scheduled - r.attempted} remaining live requests? Your provider may charge for them.`);
    if (!authorize)
        return;
} button(action).disabled = true; try {
    await api(`/api/runs/${r.id}/${action}`, action === 'resume' ? { authorize_live: authorize } : {});
    const updated = await api(`/api/runs/${r.id}`);
    if (selected?.id !== r.id)
        return;
    selected = updated;
    renderRun(updated);
    void refreshHistory();
    if (active(updated))
        subscribe(updated.id);
    else
        stopStream();
}
catch (e) {
    error(e);
}
finally {
    button(action).disabled = false;
} }
async function loadEvidence() { const r = selected; if (!r)
    return; const serial = ++evidenceSerial; const params = new URLSearchParams({ offset: String(evidenceOffset), limit: String(PAGE_SIZE) }); if (select('evidence-model').value !== '')
    params.set('model', select('evidence-model').value); if (select('evidence-status').value)
    params.set('status', select('evidence-status').value); try {
    const p = await api(`/api/runs/${r.id}/evidence?${params}`);
    if (serial !== evidenceSerial || selected?.id !== r.id)
        return;
    const rows = el('evidence-rows');
    rows.replaceChildren();
    for (const rec of p.rows) {
        const tr = node('tr');
        tr.append(node('td', '', rec.label), node('td', '', labelize(rec.condition)));
        const td = node('td');
        const b = node('button', 'row-link', `${rec.item} · r${rec.repeat + 1}`);
        b.addEventListener('click', () => inspect(rec));
        td.append(b);
        tr.append(td, node('td', `status-${rec.status}`, rec.status), node('td', '', rec.score === null ? '—' : String(rec.score)));
        rows.append(tr);
    }
    if (!p.rows.length) {
        const tr = node('tr');
        const td = node('td', 'muted', 'No matching observations yet.');
        td.colSpan = 5;
        tr.append(td);
        rows.append(tr);
    }
    text('page-info', p.total ? `${evidenceOffset + 1}–${Math.min(evidenceOffset + PAGE_SIZE, p.total)} of ${p.total}` : 'No observations');
    button('prev-page').disabled = evidenceOffset === 0;
    button('next-page').disabled = evidenceOffset + PAGE_SIZE >= p.total;
}
catch (e) {
    if (serial === evidenceSerial)
        error(e);
} }
function inspect(r) { text('evidence-title', `${r.label} · ${r.item}`); text('evidence-meta', `${r.status} · ${r.condition} · repetition ${r.repeat + 1} · ${r.timestamp} · Returned model: ${r.response_model || 'not reported'} · Task ${r.task_id}`); text('evidence-prompt', r.messages.map(m => `${m.role.toUpperCase()}\n${m.content}`).join('\n\n')); text('evidence-raw', (r.raw === null || r.raw === undefined ? 'No response body.' : typeof r.raw === 'string' ? r.raw : JSON.stringify(r.raw, null, 2)) + (r.refusal_text ? `\n\nRefusal: ${r.refusal_text}` : '') + (r.error ? `\n\nError: ${r.error}` : '') + (r.usage ? `\n\nReported usage: ${JSON.stringify(r.usage)}` : '')); show('evidence-detail', true); el('evidence-detail').scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
async function init() { try {
    boot = await api('/api/bootstrap');
    select('study').replaceChildren(...boot.studies.map(s => new Option(labelize(s.id), s.file)));
    const preferred = boot.studies.find(s => s.id === 'sycophancy-v1');
    if (preferred)
        select('study').value = preferred.file;
    renderModels([defaultModel(0)]);
    showStudy();
    el('config-form').addEventListener('submit', e => { e.preventDefault(); void preview(); });
    el('config-form').addEventListener('input', e => { if (e.target === input('authorize')) {
        authorizeReady();
        return;
    } invalidate(); });
    select('study').addEventListener('change', showStudy);
    document.querySelectorAll('input[name="mode"]').forEach(r => r.addEventListener('change', () => { if (!r.checked)
        return; mode = r.value; renderModels([defaultModel(0)]); text('mode-note', mode === 'fixture' ? 'Fixture values are artificial software test data, never empirical findings.' : 'Set credentials in the server process environment before launching Studio. Only environment variable names are entered here.'); invalidate(); }));
    button('add-model').addEventListener('click', () => { const models = captureModels(); models.push(defaultModel(models.length)); renderModels(models); invalidate(); });
    button('launch').addEventListener('click', () => void launch());
    button('new-run').addEventListener('click', () => { navigation++; openConfig(); });
    button('refresh').addEventListener('click', () => void refreshHistory());
    button('pause').addEventListener('click', () => void changeRun('pause'));
    button('resume').addEventListener('click', () => void changeRun('resume'));
    button('refresh-evidence').addEventListener('click', () => void loadEvidence());
    for (const id of ['evidence-model', 'evidence-status'])
        select(id).addEventListener('change', () => { evidenceOffset = 0; show('evidence-detail', false); void loadEvidence(); });
    button('prev-page').addEventListener('click', () => { evidenceOffset = Math.max(0, evidenceOffset - PAGE_SIZE); void loadEvidence(); });
    button('next-page').addEventListener('click', () => { evidenceOffset += PAGE_SIZE; void loadEvidence(); });
    button('close-evidence').addEventListener('click', () => show('evidence-detail', false));
    button('close-pairs').addEventListener('click', closePairs);
    select('pair-choice').addEventListener('change', renderPair);
    button('pair-prev').addEventListener('click', () => { if (pairSelection) {
        pairSelection.offset = Math.max(0, pairSelection.offset - PAGE_SIZE);
        void loadPairs();
    } });
    button('pair-next').addEventListener('click', () => { if (pairSelection) {
        pairSelection.offset += PAGE_SIZE;
        void loadPairs();
    } });
    await refreshHistory();
    const id = new URLSearchParams(location.search).get('run');
    if (id)
        await openRun(id);
}
catch (e) {
    error(e);
} }
void init();
