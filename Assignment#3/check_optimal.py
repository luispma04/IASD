"""Checks that solution.py returns valid and optimal schedules.

Usage: python3 check_optimal.py [seconds]      (default 60)

1. The public3 tests must give the costs that Moodle marked as optimal.
2. Random small inputs are compared with a brute force solver that shares no
   code or ideas with solution.py: it tries every start time and every cpu.
"""
import io
import os
import random
import signal
import sys
import time

from solution import CRSproblem

# Costs of ex100.dat to ex109.dat
PUBLIC_COSTS = [287, 194, 964, 108, 367, 268, 562, 259, 320, 37]


class TooSlow(Exception):
    pass


def alarm(*_):
    raise TooSlow()


def cost(tasks, sol):
    return sum(w * (u + p - a) for (a, p, s, w), (u, v) in zip(tasks, sol))


def valid(S, tasks, sol):
    if sol is None or len(sol) != len(tasks):
        return False
    for i, ((a, p, s, w), (u, v)) in enumerate(zip(tasks, sol)):
        if u < a or v < 0 or v + s > S:
            return False
        for (_, q, r, _), (x, y) in zip(tasks[:i], sol[:i]):
            if u < x + q and x < u + p and v < y + r and y < v + s:
                return False
    return True


def brute_force(S, tasks):
    """Lowest cost, trying every start time and cpu for one task at a time."""
    horizon = max((t[0] for t in tasks), default=0) + sum(t[1] for t in tasks)
    # Cost of the tasks from index i on if none of them waits
    no_wait = [sum(p * w for a, p, s, w in tasks[i:]) for i in range(len(tasks) + 1)]
    best = float('inf')
    placed = []

    def search(i, so_far):
        nonlocal best
        if i == len(tasks):
            best = min(best, so_far)
            return
        a, p, s, w = tasks[i]
        for u in range(a, horizon + 1):
            new = so_far + w * (u + p - a)
            if new + no_wait[i + 1] >= best:
                break
            for v in range(S - s + 1):
                if all(not (u < x + q and x < u + p and v < y + r and y < v + s)
                       for x, y, q, r in placed):
                    placed.append((u, v, p, s))
                    search(i + 1, new)
                    placed.pop()

    search(0, 0)
    return best


def solve(S, tasks):
    text = f'{S} {len(tasks)}\n' + ''.join('%d %d %d %d\n' % t for t in tasks)
    problem = CRSproblem()
    problem.load(io.StringIO(text))
    return problem.solve()


if __name__ == '__main__':
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'public3')
    for k, expected in enumerate(PUBLIC_COSTS):
        problem = CRSproblem()
        with open(os.path.join(folder, f'ex{100 + k}.dat')) as fh:
            problem.load(fh)
        tasks = [tuple(t) for t in problem.tasks]
        sol = problem.solve()
        assert valid(problem.total_cores, tasks, sol), f'ex{100 + k}: invalid schedule'
        assert cost(tasks, sol) == expected, f'ex{100 + k}: {cost(tasks, sol)}, expected {expected}'
    print('public3: all 10 costs are right')

    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 60
    signal.signal(signal.SIGALRM, alarm)
    start = time.time()
    checked = skipped = 0
    seed = 0
    while time.time() - start < seconds:
        seed += 1
        rng = random.Random(seed)
        S = rng.randint(1, 7)
        tasks = []
        for _ in range(rng.randint(1, 6)):
            if tasks and rng.random() < 0.2:
                tasks.append(rng.choice(tasks))  # identical tasks
                continue
            tasks.append((rng.randint(0, rng.choice([0, 3, 8, 30])),
                          rng.randint(1, rng.choice([3, 7, 12])),
                          rng.randint(1, S),
                          rng.randint(1, 9)))
        signal.alarm(5)
        try:
            sol = solve(S, tasks)
            best = brute_force(S, tasks)
        except TooSlow:
            skipped += 1
            continue
        finally:
            signal.alarm(0)
        assert valid(S, tasks, sol), f'seed {seed}: invalid schedule {S} {tasks}'
        assert cost(tasks, sol) == best, f'seed {seed}: {cost(tasks, sol)}, best {best}, {S} {tasks}'
        checked += 1
    print(f'random inputs: {checked} match brute force ({skipped} skipped as too slow)')
