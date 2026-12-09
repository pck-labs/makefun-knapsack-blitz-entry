"""Exact 0/1 knapsack solver (Python 3.13, standard library only).

Reads one batch from /input/<id>.in and writes one answer per case to
/output/<id>.out.  The input is: T, then per case N and W, then N lines of
weight and value.  Every answer is the exact optimal total value.

Per case the solver picks the cheapest exact method the case's bounds
allow (n = usable items, weight <= W; V = their total value):

  * every usable item fits            -> their total value
  * n * W <= 2,000,000                 -> DP over capacities
  * n * V <= 2,000,000                 -> DP over values
  * n <= 30                            -> meet in the middle
  * otherwise                          -> Pareto-frontier DP (safety net;
                                          the rules guarantee one of the
                                          four bounds above always holds)

Note: items are NOT pruned by dominance.  In a 0/1 knapsack a dominated
item can still belong to the optimum together with its dominator (e.g.
(4, 40) dominates (6, 30), yet the optimum for W = 10 takes both, 70),
so dropping dominated items would be wrong.  Only zero-value items are
dropped: they never change the answer.
"""

import os
from bisect import bisect_right

# Meet in the middle only when the DP tables would be big: below this
# many cells a plain DP is a couple of milliseconds, while enumerating
# subsets costs tens of milliseconds when most subsets fit.
_MITM_MIN_CELLS = 20000
# The rules bound every DP at 2,000,000 cells.
_DP_CELL_LIMIT = 2000000


def _dp_capacity(items, W):
    """Max value for every capacity up to W. items: (weight, value)."""
    dp = [0] * (W + 1)
    for w, v in items:
        # RHS is fully built before the slice is assigned, so the update
        # reads the previous item's table: each item is used at most once.
        dp[w:] = list(map(max, dp[w:], [x + v for x in dp[:W + 1 - w]]))
    return dp[W]


def _dp_value(items, W, total_value):
    """Min weight for every achievable value up to total_value."""
    inf = 1 << 62
    dp = [inf] * (total_value + 1)
    dp[0] = 0
    for w, v in items:
        dp[v:] = list(map(min, dp[v:], [x + w for x in dp[:total_value + 1 - v]]))
    # Largest value whose minimum weight still fits.
    return max([v for v, d in enumerate(dp) if d <= W], default=0)


def _mitm(items, W):
    """Meet in the middle: split, enumerate Pareto-optimal subsets, join."""
    half = len(items) // 2
    left, right = items[:half], items[half:]

    def subsets(part):
        res = [(0, 0)]
        for w, v in part:
            res += [(x + w, y + v) for x, y in res if x + w <= W]
        res.sort()
        pruned = []
        best = -1
        for x, y in res:
            if y > best:
                best = y
                pruned.append((x, y))
        return pruned

    a = subsets(left)
    b = subsets(right)
    b_weights = [x for x, _ in b]
    b_values = [y for _, y in b]
    ans = 0
    for x, y in a:
        i = bisect_right(b_weights, W - x) - 1
        if i >= 0:
            total = y + b_values[i]
            if total > ans:
                ans = total
    return ans


def _pareto(items, W):
    """Frontier of non-dominated (weight, value) pairs, built item by item.

    Safety net only: the competition guarantees every case meets one of
    the four bounds above, so this path should never be taken.
    """
    frontier = [(0, 0)]
    for w, v in items:
        merged = frontier + [(x + w, y + v) for x, y in frontier if x + w <= W]
        merged.sort()
        out = []
        best = -1
        for x, y in merged:
            if y > best:
                best = y
                out.append((x, y))
        frontier = out
    return frontier[-1][1] if frontier else 0


def solve_case(items, W):
    """items: all (weight, value) pairs of one case (weights >= 1)."""
    usable = []
    total_weight = 0
    total_value = 0
    for w, v in items:
        if w <= W:
            total_weight += w
            total_value += v
            if v:
                usable.append((w, v))
    if not usable or W == 0:
        return 0
    if total_weight <= W:
        return total_value

    n = len(usable)
    cost_capacity = n * W
    cost_value = n * total_value

    if n <= 30 and min(cost_capacity, cost_value) > _MITM_MIN_CELLS:
        return _mitm(usable, W)
    if cost_capacity <= cost_value:
        if cost_capacity <= _DP_CELL_LIMIT:
            return _dp_capacity(usable, W)
        if cost_value <= _DP_CELL_LIMIT:
            return _dp_value(usable, W, total_value)
    else:
        if cost_value <= _DP_CELL_LIMIT:
            return _dp_value(usable, W, total_value)
        if cost_capacity <= _DP_CELL_LIMIT:
            return _dp_capacity(usable, W)
    if n <= 34:
        return _mitm(usable, W)
    return _pareto(usable, W)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    name = names[0] if names else sorted(os.listdir(in_dir))[0]
    case_id = name[:-3] if name.endswith(".in") else name
    with open(os.path.join(in_dir, name), "rb") as f:
        nums = list(map(int, f.read().split()))

    pos = 0
    t = nums[pos]
    pos += 1
    answers = []
    for _ in range(t):
        n, w = nums[pos], nums[pos + 1]
        pos += 2
        items = []
        for _ in range(n):
            items.append((nums[pos], nums[pos + 1]))
            pos += 2
        answers.append(str(solve_case(items, w)))

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, case_id + ".out"), "w") as f:
        f.write("\n".join(answers))
        f.write("\n")


if __name__ == "__main__":
    main()
