"""Exploratory single-model, context-conditioned matrix completion; not psychometric validation."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from experiment import digest, parse, write_json

LABELS = {0: 'unobserved', 1: 'train', 2: 'validation', 3: 'test'}


def split_cells(observed, families, seed):
    """Hold out family blocks within rows. This tests seen-state/seen-item reconstruction."""
    observed = np.asarray(observed, dtype=bool)
    n, m = observed.shape
    if n < 8 or m < 12 or len(set(families)) < 6 or len(families) != m:
        raise ValueError('Insufficient states or item families for this exploratory benchmark')
    groups = [np.flatnonzero(np.asarray(families) == f) for f in sorted(set(families))]
    rng = np.random.default_rng(seed)
    # Retry only based on the observed mask, never on observed values.
    for _ in range(100):
        split = observed.astype(np.int8)
        for i in range(n):
            present = [g for g in groups if observed[i, g].any()]
            if len(present) < 5:
                raise ValueError('Insufficient observed families per state')
            k = max(1, round(len(present) * .2))
            order = rng.permutation(len(present))
            for label, selection in ((2, order[:k]), (3, order[k:2*k])):
                for j in selection:
                    g = present[j]
                    split[i, g[observed[i, g]]] = label
        train = split == 1
        if np.all(train.sum(0) >= 3) and np.all(train.sum(1) >= 3):
            return split
    raise ValueError('Insufficient coverage for train/validation/test without cold-start items')


def fit_matrix(y, mask, rank, seed, penalty=.15, iterations=45):
    """Ridge alternating least squares with row and column biases; only reads training entries."""
    n, m = y.shape
    mu = float(y[mask].mean())
    a, b = np.zeros(n), np.zeros(m)
    u = np.zeros((n, rank))
    v = np.random.default_rng(seed).normal(0, .1, (m, rank))
    ridge = np.eye(rank + 1) * penalty
    for _ in range(iterations):
        for i in range(n):
            j = np.flatnonzero(mask[i])
            x = np.column_stack((np.ones(len(j)), v[j]))
            z = np.linalg.solve(x.T @ x + ridge, x.T @ (y[i, j] - mu - b[j]))
            a[i], u[i] = z[0], z[1:]
        for j in range(m):
            i = np.flatnonzero(mask[:, j])
            x = np.column_stack((np.ones(len(i)), u[i]))
            z = np.linalg.solve(x.T @ x + ridge, x.T @ (y[i, j] - mu - a[i]))
            b[j], v[j] = z[0], z[1:]
    interaction = u @ v.T
    return np.clip(mu + a[:, None] + b[None, :] + interaction, -3, 3), interaction


def score_predictions(y, pred, mask):
    errors = y[mask] - pred[mask]
    return {'n': int(len(errors)), 'mae': float(np.abs(errors).mean()),
            'rmse': float(np.sqrt(np.mean(errors**2)))}


def benchmark(y, split, ranks=(0, 1, 2, 3, 4), seed=42):
    """Choose rank on validation only, then evaluate once on the outer test cells."""
    y, split = np.asarray(y, dtype=float), np.asarray(split)
    if (y.ndim != 2 or y.shape != split.shape or not np.isin(split, list(LABELS)).all()
            or not np.isfinite(y[split > 0]).all() or np.any(np.abs(y[split > 0]) > 3)):
        raise ValueError('Invalid matrix or split')
    train, val, test = (split == i for i in (1, 2, 3))
    if not all(mask.any() for mask in (train, val, test)) or not train.any(0).all() or not train.any(1).all():
        raise ValueError('Insufficient train, validation or test coverage')
    ranks = sorted(set(ranks))
    if not ranks or ranks[0] != 0 or ranks[-1] >= min(y.shape):
        raise ValueError('Ranks must include zero and be smaller than the matrix dimensions')
    validation = []
    for rank in ranks:
        pred, _ = fit_matrix(y, train, rank, seed)
        validation.append({'rank': rank, **score_predictions(y, pred, val)})
    rank = min(validation, key=lambda x: (x['mae'], x['rank']))['rank']
    fit = train | val
    pred, interaction = fit_matrix(y, fit, rank, seed)
    additive, _ = fit_matrix(y, fit, 0, seed)
    global_mean = np.full(y.shape, y[fit].mean())
    metrics = {name: score_predictions(y, p, test) for name, p in
               [('global_mean', global_mean), ('additive', additive), ('selected', pred)]}
    # Rotate the fitted interaction, not the observed/test matrix, to an ordered orthogonal basis.
    if rank:
        u, s, vt = np.linalg.svd(interaction, full_matrices=False)
        coords, loadings = u[:, :rank] * np.sqrt(s[:rank]), vt[:rank].T * np.sqrt(s[:rank])
        for k in range(rank):
            if loadings[np.argmax(np.abs(loadings[:, k])), k] < 0:
                coords[:, k] *= -1
                loadings[:, k] *= -1
    else:
        coords, loadings = np.empty((y.shape[0], 0)), np.empty((y.shape[1], 0))
    return {'selected_rank': rank, 'validation': validation, 'metrics': metrics,
            'predictions': pred, 'coordinates': coords, 'loadings': loadings}


def read_run(path):
    manifest = json.loads((path / 'manifest.json').read_text())
    settings, tasks = manifest['settings'], manifest['tasks']
    if (manifest['run_id'] != digest(settings) or settings['task_hash'] != digest(tasks)
            or manifest['planned'] != len(tasks) or settings['kind'] not in ('fixture', 'measured')):
        raise ValueError('Inconsistent manifest fingerprint or plan')
    expected = {t['task_id']: t for t in tasks}
    if len(expected) != len(tasks):
        raise ValueError('Duplicate task IDs in plan')
    study = settings['study']
    rows = list(study['conditions'])
    items = [i for i in study['items'] if i.get('role', 'judgment') == 'judgment']
    row_ix = {c: i for i, c in enumerate(rows)}
    item_ix = {item['id']: j for j, item in enumerate(items)}
    check_items = {i['id']: i for i in study['items'] if i.get('role') == 'check'}
    values = defaultdict(list)
    checks = defaultdict(list)
    evidence = defaultdict(list)
    seen = set()
    statuses = Counter()
    for line in (path / 'responses.jsonl').read_text().splitlines():
        rec = json.loads(line)
        tid = rec['task_id']
        if (tid in seen or tid not in expected or rec['run_id'] != manifest['run_id']
                or rec['kind'] != settings['kind'] or rec['model'] != settings['model']
                or any(rec.get(k) != v for k, v in expected[tid].items())
                or parse(rec) != (rec['status'], rec['score'])):
            raise ValueError('Inconsistent or duplicate response evidence')
        seen.add(tid)
        statuses[rec['status']] += 1
        c, item = rec['condition'], rec['item']
        if item in check_items:
            if rec['status'] == 'ok':
                checks[c, check_items[item]['family']].append(rec['score'] * rec['direction'])
            continue
        cell = row_ix[c], item_ix[item]
        evidence[cell].append({'task_id': tid, 'status': rec['status']})
        if rec['status'] == 'ok':
            values[cell].append(rec['score'] * rec['direction'])
    matrix = np.full((len(rows), len(items)), np.nan)
    for cell, scores in values.items():
        matrix[cell] = np.mean(scores)
    if not seen:
        raise ValueError('Insufficient observations')
    return manifest, rows, items, matrix, evidence, statuses, checks


def analyze(run, out, seed):
    manifest, rows, items, y, evidence, statuses, checks = read_run(run)
    families = [i.get('family', i['id']) for i in items]
    split = split_cells(np.isfinite(y), families, seed)
    fit = benchmark(y, split, seed=seed)
    result = {'schema_version': 1, 'source_run_id': manifest['run_id'],
              'kind': manifest['settings']['kind'], 'model': manifest['settings']['model'],
              'study_id': manifest['settings']['study']['id'], 'analysis_seed': seed,
              'method': 'ridge-als-with-family-block-cell-holdout', 'shape': list(y.shape),
              'rows': rows, 'items': items, 'status_counts': dict(statuses),
              'split_counts': {label: int((split == code).sum()) for code, label in LABELS.items()},
              'split': split.tolist(), 'observed': [[float(v) if np.isfinite(v) else None for v in row] for row in y],
              'evidence': {f'{i}:{j}': refs for (i, j), refs in evidence.items()},
              'manipulation_check_descriptive': [{'condition': c, 'family': f, 'mean': float(np.mean(v)), 'n': len(v)}
                                                 for (c, f), v in sorted(checks.items())],
              **{k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in fit.items()}}
    out.mkdir(parents=True, exist_ok=False)
    write_json(out / 'discovery.json', result)
    lines = [f'# {result["kind"].upper()} — exploratory reconstruction', '',
             f'Model: {result["model"]}', f'Run: {result["source_run_id"]}',
             f'Shape: {y.shape[0]} conditions × {y.shape[1]} judgment items',
             f'Split: {result["split_counts"]}', f'Chosen interaction rank: {result["selected_rank"]}', '',
             '| Outer test estimator | MAE | RMSE | N |', '|---|---:|---:|---:|']
    for name, scores in result['metrics'].items():
        lines.append(f'| {name} | {scores["mae"]:.4f} | {scores["rmse"]:.4f} | {scores["n"]} |')
    lines += ['', 'Fixture results are artificial. These are context-conditioned behavioral coordinates, not internal neural beliefs.',
              'Rank is a predictive hyperparameter, not the number of true beliefs. The holdout tests reconstruction for seen conditions and item families only.',
              'No unseen-family generalization, calibration, statistical significance, cross-model alignment or causal propagation is established.',
              'Raw evidence is in the source run. Predictions and observed values are stored separately. Manipulation checks are excluded from fitting.']
    (out / 'report.md').write_text('\n'.join(lines) + '\n')
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', required=True, type=Path)
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--seed', type=int, default=42)
    args = p.parse_args()
    try:
        result = analyze(args.run, args.out, args.seed)
    except (OSError, ValueError, KeyError, TypeError) as e:
        p.error(str(e))
    print(f'{result["kind"]}: {result["shape"]}; selected rank {result["selected_rank"]}; report {args.out / "report.md"}')


if __name__ == '__main__':
    main()
