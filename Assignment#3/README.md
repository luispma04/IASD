# Assignment #3: informed search

```
python3 run_tests.py public3
```

`run_tests.py`, `search.py` and `utils.py` are the same files as in Assignment #2. `run_tests.py` tests `solution.py`, which is also the name Moodle expects.

## To do

**The current solution probably needs to be made simpler and more readable while keeping the same performance.** The parts that are hardest to explain are `place_tasks` (backtracking) and `shared_bound`.

## 1. Files

| File | Moodle grade (of 20) | Idea |
|---|---|---|
| `solution_teve_9.6_nos_testes_do_moodle.py` | 9.6 | Positions searched, simple heuristic |
| `solution_teve_10_nos_testes_do_moodle.py` | 10 | Positions searched, stronger heuristic |
| `solution_teve_16.25_nos_testes_do_moodle.py` | 16.25 | Fewer positions tried (edge rule) |
| `solution_teve_18.85_nos_testes_do_moodle.py` | 18.85 | Only start times searched |
| `solution.py` | not tested yet | The 18.85 file with A* tree search |

## 2. Timeline

Local times are from an AMD Ryzen 7 9700X with Python 3.10. Moodle looked about 2.5 to 3 times slower on `ex106`.

### 2.1 First version (9.6)

- State `(now, free, waiting, last)`: when each cpu becomes free. Action `(i, v)`: start task `i` on cpus `v..v+s-1` as early as possible.
- Replaced the Assignment #2 "advance time" action and uniform cost search with A*.
- Shortcuts: identical tasks in index order, same start time in index order, gap rule, time moved forward, first task only on the lower half of the cpus.
- Heuristic: each task alone, and a queue of the wide tasks (more than half the cpus).
- This was a deliberate simplification of 2.2, chosen to be easy to explain.
- Local: 40 inputs in 32.3 s (slowest 10.8 s). With 11 and 12 tasks it reached 60.9 s.

**Moodle:** 9.6. No log was saved. It passed no private test.

### 2.2 Stronger heuristic (10)

- `shared_bound`: tasks cut into 1 cpu by 1 time unit pieces, instead of the wide queue.
- Upside down cpu states merged in every step (mirroring), which needs extra code in `solve`.
- Local: the same 40 inputs in 7.7 s. Slowest 11 task input 8.7 s, `ex106` 1.6 s.

**Moodle:** public 10 of 10, all optimal, `ex106` in 4.19 s. `ey100` to `ey106` all passed the 60 s limit. The log ended at `ey107` and no private test passed.

**Conclusion:** the public tests say little about the private ones. A solver can be fast on all public tests and fail the private ones.

### 2.3 Edge rule and speed-ups (16.25)

- **Edge rule:** only try positions at the cluster ends or where the free times change. Not exact.
- Earliest start times computed once per task size, only at those positions (exact).
- `shared_bound` fills whole time intervals, so long durations cost nothing extra (exact).
- Third estimate: the wide task queue, taken together with the other two.
- Local: `ex106` 0.13 s. On 58 stress inputs it solved 54, against 43 for 2.2. It matched brute force on 13,693 small inputs, but gave 735 instead of 729 on one 11 task input.

**Moodle:** 16.25. Public 10, private 6.25.

**Conclusion:** the outputs show the private tests have few tasks (7 to 10 in the ones that finished) and many cpus (first cpus printed up to 94). Many cpus meant many positions. Three answers were marked sub-optimal, as the edge rule could cause, and two timed out.

### 2.4 Search only the start times (18.85)

- State `(now, start_times, last)`. Action `(i, u)`: start task `i` at time `u`, either as early as enough cpus are free or later, when a running task ends.
- No cpu numbers during the search, so the number of cpus matters much less.
- `goal_test` calls `place_tasks`, which checks by backtracking that the tasks fit on neighbouring cpus. If not, A* continues with the next cheapest schedule. The edge rule is gone and the search is exact again.
- `shared_bound` now respects when each task can first start.
- The gap rule became weaker (only the completely empty cluster), because without positions the stronger form is not safe.
- Local, on 30 inputs shaped like the private tests: 9.1 s in total (slowest 4.9 s), against 35.1 s (slowest 9.6 s) for 2.3. Worse than 2.3 on some inputs with many tasks (18 or 20).

**Moodle:** 18.85. Public 10, private 8.85.

**Conclusion:** `ey104` went from 8558 to the optimal 8542, so the edge rule had lost it, and both timeouts disappeared. Points are still lost on `ey102` (speed, 11 tasks, first cpus up to 234), `ey105` and `ey106` (section 3).

### 2.5 A* tree search (current `solution.py`, not tested on Moodle)

- Same code as 2.4, except the search call: `astar_tree_search` if `search.py` has it, otherwise `astar_search`.
- Why: two different action sequences never give the same state, so graph search finds no repeats, yet it scans its whole frontier for each new node. On an 11 task input this scan was most of the running time.
- Local, 12 inputs with 11 tasks, 15 s limit: graph search solved 11 in 45.2 s, tree search 12 in 2.7 s, recursive best-first search 8 in 79.8 s.
- Local, 151 inputs, 20 s limit: 149 solved in 53 s total, against 144 in 241 s for 2.4. Same cost on every input both finished.
- It matched brute force on 3,357 small inputs.
- **Unknown:** whether Moodle's `search.py` has the tree version. It lacked `uniform_cost_tree_search` in Assignment #2, so it may not. Then this behaves exactly like 2.4.
- The assignment asks for one search algorithm. This calls one search once, but picks the tree or graph version of A* when it runs.

### 2.6 All Moodle results

Time in seconds, then grade in brackets. "over" means more than 60 s. "-" means not in the log. There is no log for the 9.6 file.

| Test | 10 | 16.25 | 18.85 | Cost (18.85) |
|---|---|---|---|---|
| ex100 | 0.004 (1) | 0.002 (1) | 0.001 (1) | 287 |
| ex101 | 0.020 (1) | 0.003 (1) | 0.002 (1) | 194 |
| ex102 | 0.003 (1) | 0.003 (1) | 0.004 (1) | 964 |
| ex103 | 0.008 (1) | 0.004 (1) | 0.006 (1) | 108 |
| ex104 | 0.006 (1) | 0.006 (1) | 0.004 (1) | 367 |
| ex105 | 0.008 (1) | 0.003 (1) | 0.004 (1) | 268 |
| ex106 | 4.188 (1) | 0.298 (1) | 0.074 (1) | 562 |
| ex107 | 0.005 (1) | 0.013 (1) | 0.038 (1) | 259 |
| ex108 | 0.027 (1) | 0.009 (1) | 0.007 (1) | 320 |
| ex109 | 0.189 (1) | 0.039 (1) | 0.019 (1) | 37 |
| ey100 | over (0) | 46.57 (0.75) | 1.38 (1) | 11236 |
| ey101 | over (0) | over (0) | 2.37 (1) | 11563 |
| ey102 | over (0) | over (0) | 2.15 (0.85, fair time) | 6769 |
| ey103 | over (0) | 5.31 (1) | 0.07 (1) | 2822 |
| ey104 | over (0) | 1.50 (0.5, sub-optimal 8558) | 0.22 (1) | 8542 |
| ey105 | over (0) | 0.40 (0.5, sub-optimal) | 0.09 (0.5, sub-optimal) | 10806 |
| ey106 | over (0) | 0.10 (0.5, sub-optimal) | 0.04 (0.5, sub-optimal) | 17078 |
| ey107 | - | 0.035 (1) | 0.005 (1) | 8266 |
| ey108 | - | 0.069 (1) | 0.022 (1) | 10423 |
| ey109 | - | 0.026 (1) | 0.008 (1) | 3158112570 |

## 3. Open problem: `ey105` and `ey106`

The 16.25 and 18.85 files use very different searches and return the same costs, 10806 and 17078, both marked sub-optimal.

| Check of the 18.85 solver | Result |
|---|---|
| Independent brute force, arrivals up to 40 | 11,869 inputs, 0 differences |
| Same search without heuristic or shortcuts, up to 256 cpus and arrivals up to 150 | 1,271 inputs, 0 differences |
| Brute force, including inputs where neighbouring cpus force a delay | 7,444 inputs, 0 differences |

No error was found, but that is not a proof. The reason is **unknown**. Ideas to reach 20:

1. Re-read the problem definition in Assignment #1: must a task use neighbouring cpus, and is there any other rule? Our model assumes cpus `v..v+s-1`.
2. Ask the instructors for the expected cost of `ey105` and `ey106`. If it is lower than ours, the model differs from theirs. If it is higher, our schedule breaks a rule that the validation does not check.
3. For `ey102`, submit `solution.py` and see whether the time becomes "good".

## 4. How the current solution works

| Search concept | In the code |
|---|---|
| State | `(now, start_times, last_task_index)`, `-1` for tasks not started |
| Action `(i, u)` | Task `i` starts at time `u` |
| Goal test | All tasks started and `place_tasks` finds cpus for them |
| Path cost | `w * (u + p - a)` for the task just started |

### Heuristic

`h = max(alone_bound, shared_bound, queue_bound)`. Each is a lower bound from a relaxed (easier) problem, so none overestimates, and each is consistent, so their maximum is too.

- **alone:** each waiting task starts as soon as it has arrived and enough cpus are free, ignoring the other waiting tasks.
- **shared:** tasks are cut into `p * s` pieces. Free cpus are filled over time, highest `w / (p * s)` first, only with tasks that can already start. A real task has its average piece at `end - p/2`.
- **queue:** tasks needing more than half the cpus cannot run together, so they run one after another, highest `w / p` first (Smith's rule). The other tasks are counted as in *alone*.

### Why no optimal schedule is lost

Take, among the optimal schedules, one with the smallest sum of start times, and add its tasks in order of start time (ties by index).

| Rule | Reason |
|---|---|
| Start at the earliest time or when a running task ends | Otherwise the task could move earlier, with no extra cost. |
| Same start time in index order | Another order is the same schedule. |
| Identical tasks in index order | Swapping them changes no cost. |
| No start after a waiting task could have run on the empty cluster | That task could move there, giving a smaller sum. |

### Why `place_tasks` is complete

In any valid placement, each task can be pushed down until it rests on cpu 0 or on a task that runs at the same time. So dropping the tasks from the bottom up, trying every order, finds a placement whenever one exists. It agreed with an exhaustive check on 9.1 million cases.

### Why A*

A* with an admissible heuristic returns the cheapest goal. Greedy search is not optimal. Recursive best-first search was slower (2.5). The tree version is enough because no state repeats.

## 5. What changed from Assignment #2

Assignment #2 used uniform cost search, placed tasks at the current time and had an action to advance time. Its rule "a task must touch a busy cpu or the cluster edge" can lose the optimum: it returns **69** instead of **68** on

```
5 6
0 2 4 1
0 1 2 3
3 4 4 4
0 3 1 7
0 2 3 5
0 4 1 1
```

## 6. What comes from the course slides

| From the slides | Not in the slides |
|---|---|
| State, actions, goal test, path cost | Cutting tasks into pieces (the idea of relaxing a problem is in the slides) |
| A*, admissible and consistent heuristics | Smith's rule |
| Relaxed problems and `max` of heuristics (Search part B, slide 24) | The shortcuts |
| Backtracking search (CSP slides, used in `place_tasks`) | Pushing tasks down to place them |
| Recursive best-first search | |
