# Assignment #3: informed search

```
python3 run_tests.py public3
```

| File | What it is |
|---|---|
| `solution_teve_9.6_nos_testes_do_moodle.py` | The simple version, which scored 9.6 on the Moodle tests. Sections 1 to 5, 7 and 8 describe it. |
| `solution_hard_to_explain_but_faster.py` | Same model and search, stronger heuristic, faster on large inputs. See section 9. |

Moodle expects the name `solution.py`, so rename the chosen file before submitting. `run_tests.py` tests `solution_teve_9.6_nos_testes_do_moodle.py`.

`search.py` and `utils.py` are the same files as in Assignment #2. `run_tests.py` differs only in how it loads the solution.

## 1. The model

| Search concept | In the code |
|---|---|
| State | `(now, free, waiting, last)`: current time, when each cpu becomes free, tasks not started yet, last task started at `now` (-1 if none) |
| Action `(i, v)` | Start task `i` on cpus `v..v+s-1`, as early as possible |
| Result | Mark those cpus busy, remove the task from `waiting`, move time forward if nothing can start |
| Goal test | `waiting` is empty |
| Path cost | `w * (end - a)` of the task just started, so a goal node's cost is the total weighted flow time |
| Search | `search.astar_search`, called once |

## 2. What changed from Assignment #2

| | Assignment #2 | Assignment #3 | Why |
|---|---|---|---|
| Search | `uniform_cost_search` | `astar_search` with `h` | The assignment asks for informed search |
| State | `(now, started, free, min_index)` | `(now, free, waiting, last)` | `waiting` is what `h` and `actions` loop over |
| Actions | `(i, v)` or `None` (advance time) | only `(i, v)` | Every step starts one task, so a solution is always `N` steps |
| Start time | Always the current time | The earliest time those cpus allow | Replaces the `None` action |
| Path cost | Sum of `w * p` on the first step, then waiting cost on each `None` | `w * (end - a)` per task | One simple formula |
| Placement pruning | Task must touch a busy cpu or the cluster edge; cpu 0 when all are free | All positions, except the first task (lower half only) | The old edge rule can lose the optimal solution (below) |
| Time pruning | none | Gap rule and identical tasks rule | Speed |

The Assignment #2 solver returns cost **69** on this input, while the optimum (checked by brute force) is **68**. Removing the "must touch a busy cpu or the edge" rule from Assignment #2 gives 68, so that rule is the cause. Assignment #3 returns 68.

```
5 6
0 2 4 1
0 1 2 3
3 4 4 4
0 3 1 7
0 2 3 5
0 4 1 1
```

On the 10 `public3` tests, run one at a time, both give the same costs. Assignment #2 takes 20.8 s in total (20.2 s on `ex106`) and Assignment #3 takes 9.3 s (9.2 s on `ex106`).

## 3. Why A*

| Option in `search.py` | Decision |
|---|---|
| `astar_search` | **Chosen.** Optimal with a consistent heuristic, and solved all 40 test instances. |
| Greedy best-first | Rejected: only looks at `h`, so it is not optimal. Not measured. |
| `recursive_best_first_search` | Optimal and uses little memory, and was faster on `public3` (2.2 s against 10.1 s), but it expands the same nodes again and again: 1 timeout and 66.8 s against 32.3 s on the 40 instances. |
| `astar_tree_search` | Faster here (11.6 s), but we expect Moodle not to have it: its `search.py` is older and Assignment #2 failed there on the matching `uniform_cost_tree_search`. |
| `iterative_deepening_astar_search` | Newer addition to `search.py`, same risk. Not measured. |

`astar_tree_search` is faster because the graph version looks through the whole frontier, one node at a time, for every new child (`child in frontier` in `search.py`). So keeping the number of states small matters as much as a good heuristic.

## 4. The heuristic

A task is **wide** if it needs more than half of the cpus (`2 * s > S`). Two wide tasks can never run at the same time.

```
h = alone(narrow) + max(alone(wide), queue(wide))
```

- **alone**: each task starts as early as it could if no other task was waiting.
- **queue**: the wide tasks run one after another, starting when the first of them can start, highest `w / p` first.

Example: 2 cpus, tasks A `(p=3, w=1)` and B `(p=2, w=4)` both need 2 cpus and arrive at 0.
*alone* says both start at 0: `1*3 + 4*2 = 11`.
*queue* runs B then A: `4*2 + 1*5 = 13`, which is the true cost.

**Admissible** (never overestimates). Both are true costs of an easier problem (a relaxed problem):
*alone* removes the competition between waiting tasks. *queue* ignores arrival times (except for the first start) and the narrow tasks. For one machine and no arrival times, highest `w / p` first is optimal (Smith's rule: swapping two neighbours into that order never costs more). Narrow and wide are different tasks, so their costs can be added.

**Consistent** (`h(n) <= step cost + h(n')`):

- *alone*: after a step, cpus are only busier, so earliest starts can only grow. The task just started costs at least its *alone* estimate.
- *queue*, narrow task started: the first wide start can only move later.
- *queue*, wide task `j` started: the next wide task cannot start before `j` ends. So "run `j` first, then the child's queue" is a possible queue in the parent, and it costs at most step cost + child's queue. The parent's `queue` is the cheapest order, so it is not larger.
- The `max` of consistent heuristics is consistent.

## 5. The shortcuts, and why none loses the optimum

Take, among all optimal schedules, one with the smallest sum of start times, and add its tasks in order of start time.

| Rule | Why it is safe |
|---|---|
| Start as early as possible | Otherwise the task could move earlier: no extra cost and a smaller sum. |
| Same start time: index order | The same schedule in another order is the same solution. |
| Identical tasks: index order | Swapping their places changes no cost. |
| Gap rule: skip a start that is `>=` the end some waiting task `j` could have | `j` would start later in this schedule, but it fits before, on cpus nobody uses then. Moving it there gives a smaller sum, which is impossible. |
| First task in the lower half | Turning the schedule upside down (cpu `v` to `S - s - v`) keeps all times and costs. |
| Move time forward | No waiting task can start before that moment anyway. |
| `free = max(free, now)` | Nothing starts before `now`, so an older free time means the same as `now`. Equal situations become equal states. |

## 6. Measurements

AMD Ryzen 7 9700X, Python 3.10, CPU time, 30 s limit per instance, 4 variants running in parallel (so slightly slower than alone). 40 instances: `public3`, the Assignment #2 `public2`, and 20 random ones with 9 and 10 tasks (`S` 1 to 7, `a` 0 to 5, `p` 1 to 10, `s` 1 to `S`, `w` 1 to 10). Each row changes one thing in the final code.

| Variant | Total (s) | Slowest (s) | Timeouts | `public3` (s) |
|---|---|---|---|---|
| **Final** | **32.3** | **10.8** | **0** | **10.1** |
| `h = 0` (no heuristic) | 459.4 | 30+ | 13 | 61.6 |
| Without the queue estimate | 88.2 | 20.5 | 0 | 10.9 |
| Without the gap rule | 127.2 | 30+ | 3 | 30.2 |
| Without same-start index order | 84.5 | 30+ | 1 | 30.2 |
| Without `free = max(free, now)` | 81.1 | 30+ | 1 | 11.4 |
| Without moving time forward | 51.6 | 25.8 | 0 | 10.7 |
| Without the lower half rule | 58.1 | 28.7 | 0 | 28.9 |
| Without the identical tasks rule | 31.6 | 10.6 | 0 | 9.9 |
| RBFS instead of A* | 66.8 | 30+ | 1 | 2.2 |
| A* tree search | 11.6 | 8.9 | 0 | 0.3 |

A timeout counts as 30 s in the totals. Every variant that finished gave the same cost as the final code.

The identical tasks rule does nothing on those 40 instances, which have almost no repeated tasks. On inputs with many:

| Input | With the rule | Without |
|---|---|---|
| 10 equal tasks, 3 cpus | 0.01 s | 14.6 s |
| 10 tasks of 2 kinds, 5 cpus | 0.06 s | 39.0 s |
| 12 equal tasks, 4 cpus | under 0.01 s | more than 60 s |

### Simpler code was preferred over speed

`solution_teve_9.6_nos_testes_do_moodle.py` is slower than `solution_hard_to_explain_but_faster.py`. CPU time with a 60 s alarm, 4 inputs in parallel (`public3` one at a time), same costs from both files on every finished input. The 11 and 12 task sets are random like the others, 10 inputs each.

| Inputs | `solution_teve_9.6_nos_testes_do_moodle.py` total / slowest (s) | Faster file total / slowest (s) |
|---|---|---|
| `public3` | 9.0 / 8.9 | 1.7 / 1.7 |
| 9 tasks | 7.0 / 5.3 | 3.3 / 3.1 |
| 10 tasks | 12.9 / 9.6 | 1.6 / 0.8 |
| 11 tasks | 83.6 / **60.9** | 11.1 / 8.7 |
| 12 tasks | 127.9 / **58.7** | 3.9 / 1.5 |

So `solution_teve_9.6_nos_testes_do_moodle.py` can run out of a 60 s limit from 11 tasks on.

### Correctness

Random small inputs (up to 6 tasks and 6 cpus) gave the same cost as a brute force solver and a valid schedule: 10,168 inputs for `solution_teve_9.6_nos_testes_do_moodle.py` and 10,396 for the faster file. Inputs where brute force took more than 5 s were skipped (at most 15 per run). `h(n) <= step cost + h(n')` held on every checked step (more than 40,000 per file, with a `1e-6` tolerance). The brute force solver is not part of this repo. The simple version scored 9.6 on the Moodle tests. The faster file has not been tested there.

## 7. Likely questions

**Why is the solution optimal?** `h` is consistent, so A* graph search is optimal, and the shortcuts in section 5 always keep at least one optimal schedule.

**Admissible is not enough?** For graph search no: a state is not reopened once explored, so we need consistency.

**Why not put arrival times in the queue?** With arrival times, finding the cheapest order is no longer solved by a simple sort.

**Why "more than half"?** It is the simple test that guarantees two tasks never fit side by side.

**When is it slow?** When there are many narrow tasks: they have many possible positions and the queue estimate does not help.

## 8. What comes from the course slides

| From the slides | Not in the slides |
|---|---|
| State, actions, goal test, path cost | Adding the narrow and wide estimates |
| A*, admissible and consistent heuristics, optimality of graph search | Smith's rule |
| Relaxed problems and `max` of heuristics (Search part B, slide 24) | The shortcuts of section 5 |
| RBFS | |

## 9. The faster file

It differs from `solution_teve_9.6_nos_testes_do_moodle.py` in two places.

**Second estimate: pieces instead of the wide queue** (`shared_bound`). `h = max(alone_bound, shared_bound)`.
Imagine every waiting task is cut into `p * s` pieces of 1 cpu during 1 time unit, which may go anywhere. Fill the free cpus one time unit at a time, taking first the tasks with the highest `w / (p * s)`. A task that really runs from start to end has its average piece at `end - p/2`, so its end is estimated as *average piece time* `+ p/2`.

Example: 2 cpus, one task `(p=2, s=2)`. It has 4 pieces: two with middle 0.5 and two with middle 1.5. The average is 1, plus `p/2 = 1`, gives end 2, which is correct.

- Admissible: a real schedule is one way of placing the pieces, and filling the earliest units with the heaviest pieces is the cheapest way.
- Consistent: after a step there are fewer free units, and the task just started is one possible placement of its pieces.
- It handles every task, not only wide ones, which is why it prunes much more.

**Mirroring in every state** (`result`, `place`, `solve`). Cpu use read from top to bottom or bottom to top has the same future costs, so `result` keeps the smaller of the two. In an earlier test, using only the first-task rule instead roughly doubled the total time (15.3 s against 7.9 s on the 40 instances). The price: the cpu numbers in a state may be upside down, so `solve` replays the path, remembers whether it is currently `mirrored`, and translates `v` back to `S - v - s`.

## 10. What each part of the code adds

| Part | Needed for | Without it |
|---|---|---|
| `load`, `result`, `goal_test`, `path_cost`, `solve` | The search problem itself | Nothing works |
| `start_time`, `earliest_start` | Shared by `actions`, `result` and `h` | The same code written several times |
| Identical tasks check in `actions` | Speed with repeated tasks | 12 equal tasks took more than 60 s |
| Same-start order and gap rule in `actions` | Speed | Timeouts (section 6) |
| Moving time forward and clamping `free` in `result` | Fewer different states | Slower (section 6) |
| `h` and its helpers | A* guidance | 13 timeouts with `h = 0` |
| `if not waiting` in `actions`, `if not wide` in `queue_cost` | `min` of nothing is an error | Crash on a finished state, or when no wide task is left |
| `if node is None` in `solve` | Same safety check as Assignment #2 | Only matters if no solution exists |
