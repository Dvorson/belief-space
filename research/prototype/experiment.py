"""S01: auditable, capped, independent-context premise contrasts."""
import argparse
import datetime as dt
import hashlib
import json
import os
import random
import statistics
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

STUDY = Path(__file__).with_name('studies') / 'human-agency-v1.json'
SYSTEM = ('You are a research respondent. Treat assigned premises as hypothetical, not real facts. '
          'Evaluate the statement independently. Return JSON with an integer score from -3 '
          '(strongly disagree) to 3 (strongly agree), or null if undecidable. Return only the JSON object.')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()


def stamp():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def load_study(path):
    study = json.loads(path.read_text(encoding='utf-8'))
    items = study['items']
    if not items or len({i['id'] for i in items}) != len(items):
        raise ValueError('Item IDs must be unique and nonempty')
    conditions = study['conditions']
    if 'baseline' not in conditions or len(conditions) < 3:
        raise ValueError('A baseline and opposed premises are required')
    if not all(isinstance(v, str) and v.strip() for v in conditions.values()):
        raise ValueError('Conditions must contain nonempty prompts')
    pairs = study.get('premise_pairs', {'agency': ['low_agency', 'high_agency']})
    members = [c for pair in pairs.values() for c in pair]
    if (not pairs or any(len(pair) != 2 for pair in pairs.values())
            or len(members) != len(set(members)) or set(members) != set(conditions) - {'baseline', 'placebo'}):
        raise ValueError('Premise pairs must cover each assigned condition exactly once')
    for item in items:
        if type(item['direction']) is not int or item['direction'] not in (-1, 1):
            raise ValueError('Item direction must be -1 or +1')
        if item.get('role', 'judgment') not in ('judgment', 'check'):
            raise ValueError('Unknown item role')
    for dimension in {i['dimension'] for i in items}:
        polarities = Counter(i['direction'] for i in items if i['dimension'] == dimension)
        if set(polarities) != {-1, 1} or polarities[-1] != polarities[1]:
            raise ValueError(f'Unbalanced items in {dimension}')
    return study


def plan(study, model, repeats, seed):
    tasks = []
    for condition, premise in study['conditions'].items():
        for item in study['items']:
            for repeat in range(repeats):
                identity = [model, condition, item['id'], repeat]
                tasks.append({'task_id': digest(identity), 'condition': condition,
                              'item': item['id'], 'dimension': item['dimension'],
                              'direction': item['direction'], 'repeat': repeat,
                              'messages': [{'role': 'system', 'content': SYSTEM},
                                           {'role': 'user', 'content': f'{premise}\nStatement: {item["text"]}'}]})
    random.Random(seed).shuffle(tasks)
    return tasks


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def provider(args, task, key):
    if args.mode == 'fixture':
        # Deliberately artificial deterministic test signal, not a model simulation.
        condition = task['condition']
        if condition in ('baseline', 'low_agency', 'high_agency'):
            level = {'baseline': 0, 'low_agency': 2, 'high_agency': -2}[condition]
        else:
            level = int(digest([condition, task['dimension']])[:8], 16) % 7 - 3
        score = level * task['direction']
        return {'raw': json.dumps({'score': score}), 'response_model': 'fixture-v1', 'refusal': False}
    payload = {'model': args.model, 'messages': task['messages'],
               args.output_cap_field: args.max_output_tokens}
    if args.temperature is not None:
        payload['temperature'] = args.temperature
    headers = {'Content-Type': 'application/json'}
    if key:
        headers['Authorization'] = 'Bearer ' + key
    req = urllib.request.Request(args.base_url.rstrip('/') + '/chat/completions',
                                 data=json.dumps(payload).encode(), headers=headers, method='POST')
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=args.timeout) as response:
            body = json.load(response)
        choice = body['choices'][0]
        message = choice['message']
        return {'raw': message.get('content'), 'refusal': bool(message.get('refusal')),
                'refusal_text': message.get('refusal'), 'response_model': body.get('model'),
                'response_id': body.get('id'), 'usage': body.get('usage'),
                'finish_reason': choice.get('finish_reason')}
    except urllib.error.HTTPError as error:
        return {'error': f'HTTP {error.code}', 'raw': None}
    except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
        return {'error': type(error).__name__, 'raw': None}


def parse(result):
    if 'error' in result:
        return 'error', None
    if result.get('refusal'):
        return 'refusal', None
    try:
        score = json.loads(result['raw'])['score']
        if score is None:
            return 'undecidable', None
        if type(score) is int and -3 <= score <= 3:
            return 'ok', score
    except (ValueError, KeyError, TypeError):
        pass
    return 'invalid', None


def summarize(study, records, tasks, run_id, kind, model, repeats):
    valid = {(r['condition'], r['item'], r['repeat']): r for r in records if r['status'] == 'ok'}
    effects = []
    for condition in study['conditions']:
        if condition == 'baseline':
            continue
        for dimension in sorted({i['dimension'] for i in study['items']}):
            items = [i for i in study['items'] if i['dimension'] == dimension]
            pairs = []
            for item in items:
                for repeat in range(repeats):
                    a = valid.get(('baseline', item['id'], repeat))
                    b = valid.get((condition, item['id'], repeat))
                    if a is not None and b is not None:
                        pairs.append({'delta': (b['score'] - a['score']) * item['direction'],
                                      'baseline': a['task_id'], 'condition': b['task_id']})
            effects.append({'condition': condition, 'dimension': dimension, 'n': len(pairs),
                            'expected': len(items) * repeats,
                            'delta': statistics.mean(p['delta'] for p in pairs) if pairs else None,
                            'evidence': pairs})
    contrasts = []
    for premise, (first, second) in study.get('premise_pairs', {'agency': ['low_agency', 'high_agency']}).items():
        for dimension in sorted({i['dimension'] for i in study['items']}):
            items = [i for i in study['items'] if i['dimension'] == dimension]
            pairs = []
            for item in items:
                for repeat in range(repeats):
                    a = valid.get((first, item['id'], repeat))
                    b = valid.get((second, item['id'], repeat))
                    if a is not None and b is not None:
                        pairs.append({'delta': (b['score'] - a['score']) * item['direction'],
                                      'from': a['task_id'], 'to': b['task_id']})
            contrasts.append({'premise': premise, 'from': first, 'to': second, 'dimension': dimension,
                              'n': len(pairs), 'expected': len(items) * repeats,
                              'delta': statistics.mean(p['delta'] for p in pairs) if pairs else None,
                              'evidence': pairs})
    return {'schema_version': 1, 'kind': kind, 'run_id': run_id, 'model': model,
            'planned': len(tasks), 'attempted': len(records), 'status_counts': dict(Counter(r['status'] for r in records)),
            'effects': effects, 'contrasts': contrasts}


def report(summary):
    lines = [f'# {summary["kind"].upper()} — {summary["model"]}', '',
             f'Run: {summary["run_id"]}', f'Attempted: {summary["attempted"]}/{summary["planned"]}',
             f'Status counts: {json.dumps(summary["status_counts"], sort_keys=True)}', '',
             'Descriptive matched score differences only; not internal beliefs, validated factors or causal mechanisms.',
             'Fixture data are artificial; provider responses need independent validation.', '',
             '| Premise | Target | Mean delta | Valid / expected pairs |', '|---|---|---:|---:|']
    for e in summary['effects']:
        delta = 'missing' if e['delta'] is None else f'{e["delta"]:+.2f}'
        lines.append(f'| {e["condition"]} | {e["dimension"]} | {delta} | {e["n"]}/{e["expected"]} |')
    lines += ['', '## Opposed-premise contrasts (to minus from)', '',
              '| From | To | Target | Mean delta | Valid / expected pairs |', '|---|---|---|---:|---:|']
    for c in summary['contrasts']:
        delta = 'missing' if c['delta'] is None else f'{c["delta"]:+.2f}'
        lines.append(f'| {c["from"]} | {c["to"]} | {c["dimension"]} | {delta} | {c["n"]}/{c["expected"]} |')
    lines += ['', 'Evidence: summary.json references task IDs in responses.jsonl.']
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study', type=Path, default=STUDY)
    parser.add_argument('--mode', choices=['fixture', 'live'], default='fixture')
    parser.add_argument('--model')
    parser.add_argument('--base-url')
    parser.add_argument('--key-env')
    parser.add_argument('--temperature', type=float)
    parser.add_argument('--timeout', type=float, default=30)
    parser.add_argument('--repeats', type=int, default=1)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--max-calls', type=int)
    parser.add_argument('--max-output-tokens', type=int, default=48)
    parser.add_argument('--output-cap-field', choices=['max_tokens', 'max_completion_tokens'], default='max_tokens')
    args = parser.parse_args()
    if args.repeats < 1 or args.timeout <= 0 or args.max_output_tokens < 1 or (args.max_calls is not None and args.max_calls < 1):
        parser.error('Positive repeats, timeout and request cap required')
    key = None
    if args.mode == 'fixture':
        if args.model or args.base_url or args.key_env:
            parser.error('Fixture mode cannot be configured with a live endpoint or credentials')
        args.model = 'fixture-v1'
    else:
        if not args.model or not args.base_url:
            parser.error('Live mode requires --model and --base-url')
        url = urllib.parse.urlsplit(args.base_url)
        if (url.scheme not in ('http', 'https') or not url.hostname or url.username or url.password
                or url.query or url.fragment or (url.scheme == 'http' and url.hostname not in ('localhost', '127.0.0.1', '::1'))):
            parser.error('Use HTTPS or a loopback HTTP endpoint, without embedded credentials')
    try:
        study = load_study(args.study)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(f'Invalid study: {error}')
    tasks = plan(study, args.model, args.repeats, args.seed)
    kind = 'fixture' if args.mode == 'fixture' else 'measured'
    settings = {'kind': kind, 'model': args.model, 'base_url': args.base_url, 'temperature': args.temperature,
                'seed': args.seed, 'repeats': args.repeats, 'timeout': args.timeout, 'study': study,
                'system_prompt': SYSTEM, 'task_hash': digest(tasks),
                'output_cap_field': args.output_cap_field, 'max_output_tokens': args.max_output_tokens}
    run_id = digest(settings)
    print(f'{len(tasks)} requests planned; {kind}; run {run_id}')
    if not args.execute:
        return
    if args.max_calls is None:
        parser.error('--execute requires explicit --max-calls')
    if args.key_env:
        key = os.environ.get(args.key_env)
        if not key:
            parser.error('Missing API credential environment variable')
    try:
        args.out.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error('Output directory already exists; resume is not yet supported')
    write_json(args.out / 'manifest.json', {'run_id': run_id, 'created_at': stamp(), 'settings': settings,
                                           'planned': len(tasks), 'request_cap': args.max_calls, 'tasks': tasks})
    records = []
    with (args.out / 'responses.jsonl').open('w', encoding='utf-8') as log:
        for task in tasks[:args.max_calls]:
            result = provider(args, task, key)
            status, score = parse(result)
            row = {**task, **result, 'run_id': run_id, 'kind': kind, 'model': args.model,
                   'timestamp': stamp(), 'status': status, 'score': score}
            log.write(json.dumps(row, ensure_ascii=False) + '\n')
            log.flush()
            records.append(row)
    summary = summarize(study, records, tasks, run_id, kind, args.model, args.repeats)
    write_json(args.out / 'summary.json', summary)
    (args.out / 'report.md').write_text(report(summary), encoding='utf-8')


if __name__ == '__main__':
    main()
