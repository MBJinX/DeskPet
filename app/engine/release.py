"""Precompute single-drawing routes back to a pose at any interruption."""
import numpy as np
from PIL import Image


def samples(sheet, clip):
    # Use premultiplied colour so transparent padding contributes nothing.
    # Downsample on cell boundaries; retain alpha to compare silhouettes too.
    grid = sheet.convert('RGBA').convert('RGBa').resize(
        (sheet.width // 5, sheet.height // 5), Image.Resampling.BOX)
    side = grid.width // clip['cols']
    count = clip.get('linger', {}).get('cells', clip['frames'])
    tiles = np.asarray(grid).reshape(-1, side, clip['cols'], side, 4)
    cells = tiles.transpose(0, 2, 1, 3, 4).reshape(-1, side * side * 4)
    return cells[:count].astype(np.float32) / 255


def join_limit(adjacent):
    # Tune to the natural movement of this clip. Fast arcs must not give
    # permission for arbitrary cuts, even during the widest gestures.
    return np.clip(np.percentile(adjacent, 92) * 1.15, 3., 22.)


def plan(filename, clip):
    with Image.open(filename) as sheet:
        cells = samples(sheet, clip)
    n = clip['frames']
    count = len(cells)
    # Pairwise squared distances without allocating a cells² x pixels array.
    dot = np.dot(cells, cells.T)
    norm = dot.diagonal()
    delta = np.maximum(0, norm[:, None] + norm[None, :] - 2 * dot).round(2)
    limit = join_limit(delta.diagonal(1)[:n - 1])

    # Shortcuts over repeated motion are useful only at similar drawings.
    # Preserve local timing unless the intervening change is negligible.
    ids = np.arange(count)
    costs = 1.9 + .9 * delta
    costs[(delta > limit) | ((abs(ids[:, None] - ids) < 5) & (delta > .12))] = np.inf
    for track in clip.get('linger', {}).get('tracks', [range(n)]):
        a, b = track[:-1], track[1:]
        costs[b, a] = 1.1
        costs[a, b] = 1.

    # Dijkstra from both identical contact drawings, following edges in
    # reverse. A new link always points to a settled cell, so it cannot loop.
    distance = np.full(count, np.inf)
    distance[[0, n - 1]] = 0
    settled = np.zeros(count, dtype=bool)
    follow = ids.copy()
    for _ in range(count):
        j = distance.argmin()
        if not np.isfinite(distance[j]):
            raise ValueError(f'Unreachable release cell in {filename}')
        settled[j] = True
        via = distance[j] + costs[:, j]
        update = (via < distance) & ~settled
        follow[update] = j
        distance[update] = via[update]
        distance[j] = np.inf
    return follow.tolist()
