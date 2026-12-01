"""Offline, equal-budget sparse acquisition replay; never makes provider requests."""
import argparse
from pathlib import Path

import numpy as np

from discovery import benchmark, fit_matrix, read_run, split_cells
from experiment import write_json

STRATEGIES = ('random', 'balanced', 'disagreement')


def _blocks(split, families):
    groups = sorted(set(families))
    columns = [tuple(j for j, f in enumerate(families) if f == g) for g in groups]
    if len(set(map(len, columns))) != 1:
        raise ValueError('Equal-size item family blocks are required for equal cell budgets')
    return [(i, f, cols) for i in range(len(split)) for f, cols in enumerate(columns)
            if all(split[i, j] == 1 for j in cols)]


def _mask(shape, blocks):
    mask = np.zeros(shape, dtype=bool)
    for i, _, cols in blocks:
        mask[i, list(cols)] = True
    return mask


def _warm_start(blocks, shape, rng):
    """Cover every row and column using masks only, with seeded tie breaking."""
    todo = list(blocks)
    rng.shuffle(todo)
    selected = []
    rows, cols = set(), set()
    while len(rows) < shape[0] or len(cols) < shape[1]:
        def gain(b):
            i, _, js = b
            return int(i not in rows) + len(set(js) - cols)
        best = max(todo, key=gain)
        if gain(best) == 0:
            raise ValueError('Cannot obtain common warm-start coverage')
        todo.remove(best)
        selected.append(best)
        rows.add(best[0]); cols.update(best[2])
    return selected


def _acquire(strategy, selected, blocks, target, visible, seed, ranks):
    """Return ordered new blocks; visible contains only previously acquired responses."""
    remaining = [b for b in blocks if b not in set(selected)]
    rng = np.random.default_rng(seed)
    rng.shuffle(remaining)
    mask = np.isfinite(visible)
    if strategy == 'random':
        return remaining[:target - len(selected)]
    rows = mask.sum(1).astype(float)
    cols = mask.sum(0).astype(float)
    possible = _mask(mask.shape, blocks)
    row_capacity, col_capacity = possible.sum(1), possible.sum(0)
    if strategy == 'disagreement':
        # A committee of differently ranked fits, not a posterior or calibrated confidence.
        predictions = [fit_matrix(visible, mask, r, seed + k, iterations=25)[0]
                       for k, r in enumerate(ranks)]
        spread = np.std(predictions, axis=0)
    else:
        spread = np.zeros(mask.shape)
    chosen = []
    while len(selected) + len(chosen) < target:
        def score(b):
            i, _, js = b
            coverage = -(rows[i] / row_capacity[i] + np.mean(cols[list(js)] / col_capacity[list(js)]))
            if strategy == 'balanced':
                return (coverage,)
            return (float(np.mean(spread[i, list(js)])), coverage)
        best = max(remaining, key=score)
        remaining.remove(best)
        chosen.append(best)
        i, _, js = best
        rows[i] += len(js); cols[list(js)] += 1
    return chosen


def replay(y, families, seed=42, fractions=(.25, .4, .6, .8, 1.), ranks=(0, 1, 2, 3, 4),
           input_tokens=200, output_tokens=10, repeats=1):
    """Compare acquisition strategies on a complete archived matrix under locked holdouts."""
    y = np.asarray(y, dtype=float)
    if y.ndim != 2 or not np.isfinite(y).all():
        raise ValueError('Replay requires a complete judgment matrix; missing is not neutral')
    if np.any(np.abs(y) > 3) or min(input_tokens, output_tokens) < 0 or repeats < 1:
        raise ValueError('Scores must be in [-3,3] and cost inputs nonnegative, repeats positive')
    if not fractions or any(not 0 < f <= 1 for f in fractions) or 1. not in fractions:
        raise ValueError('Fractions must be in (0,1] and include 1 for the full-pool reference')
    ranks = tuple(sorted(set(ranks)))
    if len(ranks) < 2 or ranks[0] != 0 or ranks[-1] >= min(y.shape):
        raise ValueError('Compare rank zero and at least one valid positive rank')
    split = split_cells(np.ones_like(y, dtype=bool), families, seed)
    blocks = _blocks(split, families)
    warm = _warm_start(blocks, y.shape, np.random.default_rng(seed + 100))
    targets = sorted({max(len(warm), int(np.ceil(len(blocks) * f))) for f in fractions})
    val_count, test_count = (int((split == x).sum()) for x in (2, 3))
    result = {'seed': seed, 'split': split.tolist(), 'pool_cells': int((split == 1).sum()),
              'validation_cells': val_count, 'test_cells': test_count,
              'warm_start_cells': int(_mask(y.shape, warm).sum()), 'strategies': {}}
    for name in STRATEGIES:
        selected = list(warm)
        points = []
        for step, target in enumerate(targets):
            current = _mask(y.shape, selected)
            visible = np.where(current, y, np.nan)
            selected += _acquire(name, selected, blocks, target, visible, seed + 1000 + step, ranks)
            mask = _mask(y.shape, selected)
            # Unacquired pool cells are never read by the estimator; outer test is evaluation only.
            partial_split = np.where(mask, 1, np.where(split >= 2, split, 0))
            masked_y = np.where(partial_split > 0, y, np.nan)
            fit = benchmark(masked_y, partial_split, ranks=ranks, seed=seed)
            n = int(mask.sum())
            points.append({'acquired_cells_n': n, 'pool_fraction': n / result['pool_cells'],
                           'acquired_cells': np.argwhere(mask).tolist(),
                           'estimated_requests': (n + val_count) * repeats,
                           'estimated_input_tokens': (n + val_count) * repeats * input_tokens,
                           'estimated_output_tokens': (n + val_count) * repeats * output_tokens,
                           'estimated_tokens': (n + val_count) * repeats * (input_tokens + output_tokens),
                           'selected_rank': fit['selected_rank'], 'metrics': fit['metrics'],
                           'predictions': fit['predictions'].tolist()})
        result['strategies'][name] = {'points': points, 'selection_order': [
            {'row': i, 'family': str(families[js[0]]), 'columns': list(js)} for i, _, js in selected]}
    return result


def _summary(replays):
    result = []
    for strategy in STRATEGIES:
        for i in range(len(replays[0]['strategies'][strategy]['points'])):
            points = [r['strategies'][strategy]['points'][i] for r in replays]
            for estimator in ('global_mean', 'additive', 'selected'):
                errors = [p['metrics'][estimator]['mae'] for p in points]
                result.append({'strategy': strategy, 'stage': i + 1, 'estimator': estimator,
                               'mean_pool_fraction': float(np.mean([p['pool_fraction'] for p in points])),
                               'mean_requests': float(np.mean([p['estimated_requests'] for p in points])),
                               'mean_tokens': float(np.mean([p['estimated_tokens'] for p in points])),
                               'mean_mae': float(np.mean(errors)), 'sd_mae': float(np.std(errors)),
                               'mean_rmse': float(np.mean([p['metrics'][estimator]['rmse'] for p in points]))})
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument('--simulate', action='store_true')
    source.add_argument('--run', type=Path)
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--seeds', default='7,19,42')
    p.add_argument('--fractions', default='.25,.4,.6,.8,1')
    p.add_argument('--input-tokens', type=int, default=200)
    p.add_argument('--output-tokens', type=int, default=10)
    args = p.parse_args()
    try:
        seeds = [int(x) for x in args.seeds.split(',')]
        if not seeds or len(set(seeds)) != len(seeds) or min(seeds) < 0:
            raise ValueError('Use distinct nonnegative replay seeds')
        fractions = tuple(float(x) for x in args.fractions.split(','))
        if args.simulate:
            rng = np.random.default_rng(2026)
            y = np.clip(rng.uniform(-1.5, 1.5, (18, 2)) @ rng.uniform(-1, 1, (2, 32))
                        + rng.normal(0, .03, (18, 32)), -3, 3)
            families = [str(i // 2) for i in range(y.shape[1])]
            provenance = {'kind': 'fixture', 'source': 'known rank-two numerical simulation', 'repeats': 1}
        else:
            manifest, _, items, y, _, statuses, _ = read_run(args.run)
            if sum(statuses.values()) != manifest['planned']:
                raise ValueError('Replay requires a completed archived run')
            families = [i.get('family', i['id']) for i in items]
            provenance = {'kind': manifest['settings']['kind'], 'source': manifest['run_id'],
                          'repeats': manifest['settings']['repeats'], 'status_counts': dict(statuses)}
        replays = [replay(y, families, seed=s, fractions=fractions, repeats=provenance['repeats'],
                          input_tokens=args.input_tokens, output_tokens=args.output_tokens) for s in seeds]
        # Warm-start coverage can vary. Ensure the stage grid is comparable before aggregating.
        if len({len(r['strategies']['random']['points']) for r in replays}) != 1:
            raise ValueError('Replay seeds yield different stage grids; choose larger first fraction')
        summary = _summary(replays)
        result = {'schema_version': 1, **provenance, 'analysis': 'offline-replay',
                  'shape': list(y.shape), 'seeds': seeds, 'fractions': list(fractions),
                  'token_estimate_per_request': {'input': args.input_tokens, 'output': args.output_tokens},
                  'replays': replays, 'summary': summary}
        args.out.mkdir(parents=True, exist_ok=False)
        write_json(args.out / 'acquisition.json', result)
        lines = [f'# {result["kind"].upper()} — offline acquisition replay', '',
                 f'Source: {result["source"]}; shape {result["shape"]}; seeds {seeds}.',
                 'No new model calls. Fixture results are not empirical findings. Disagreement is an uncalibrated heuristic.',
                 'Train-pool acquisition budgets include fixed validation measurements; locked test measurements and manipulation checks are evaluation overhead, excluded from these estimates.',
                 'Full pool is a reference, not an oracle trained on test cells. Token counts are estimates, not actual billed usage.', '',
                 '| Strategy | Stage | Mean pool coverage | Mean estimated tokens | Estimator | Test MAE (mean ± SD) |',
                 '|---|---:|---:|---:|---|---:|']
        lines += [f'| {r["strategy"]} | {r["stage"]} | {r["mean_pool_fraction"]:.1%} | {r["mean_tokens"]:.0f} | {r["estimator"]} | {r["mean_mae"]:.4f} ± {r["sd_mae"]:.4f} |' for r in summary]
        lines += ['', 'Repeated masks are not independent models; the SD is descriptive, not a confidence interval.',
                  'Do not tune strategies on these outer-test scores and reuse the same scores as confirmation.',
                  'Acquisition histories, split masks, predictions and exact per-stage counts are in acquisition.json.']
        (args.out / 'report.md').write_text('\n'.join(lines) + '\n')
    except (OSError, ValueError, KeyError, TypeError) as e:
        p.error(str(e))
    print(f'{result["kind"]}: {len(seeds)} offline replays; report {args.out / "report.md"}')


if __name__ == '__main__':
    main()
