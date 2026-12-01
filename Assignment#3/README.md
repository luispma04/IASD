# Assignment #3: informed search

```
python3 run_tests.py public3
```

`run_tests.py`, `search.py` and `utils.py` are the same files as in Assignment #2. `run_tests.py` tests `solution.py`, which is also the name Moodle expects.

## Current state

- `solution.py` is built on Assignment #2 and written for easy reading (2.12). **It has not been run on Moodle yet.**
- The last version run on Moodle is `previous versions/solution_beginner_friendly_teve_19_nos_testes_do_moodle.py` (2.11), with **19**.
- `ey105` and `ey106` are still marked sub-optimal (section 3).
- A Moodle probe ruled out the cpu placement as the cause. Next step: ask the instructors (section 3).

## 1. Files

`solution.py` is the current solver, and the name Moodle expects. The earlier versions are in the folder `previous versions`. `run_tests.py` and `check_optimal.py` only work with `solution.py`.

| Version | Moodle grade (of 20) | Idea |
|---|---|---|
| 2.1 | 9.6 | Positions searched, simple heuristic |
| 2.2 | 10 | Positions searched, stronger heuristic |
| 2.3 | 16.25 | Fewer positions tried (edge rule) |
| 2.4 and 2.5 | 18.85 | Only start times searched |
| 2.6 | **19** | Tree search and a faster `place_tasks` |
| 2.7 | **19** | Simpler: only one heuristic |
| 2.8 | **19** | Shorter, descriptive names |
| 2.9 | **19** | Same logic as 2.8, written with ordinary loops |
| 2.10 | **19** | Assignment #2 actions, with a heuristic |
| 2.11 | **19** | Same search as 2.10, easier to read |
| 2.12, `solution.py` | not run | One rule fewer, uses `extend` from `utils.py` |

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

### 2.5 A* tree search (18.85)

- Same code as 2.4, except the search call: `astar_tree_search` if `search.py` has it, otherwise `astar_search`.
- Why: two different action sequences never give the same state, so graph search finds no repeats, yet it scans its whole frontier for each new node. On an 11 task input this scan was most of the running time.
- Local, 12 inputs with 11 tasks, 15 s limit: graph search solved 11 in 45.2 s, tree search 12 in 2.7 s, recursive best-first search 8 in 79.8 s.
- Local, 151 inputs, 20 s limit: 149 solved in 53 s total, against 144 in 241 s for 2.4. Same cost on every input both finished.
- It matched brute force on 3,357 small inputs.
- Before submitting it was unknown whether Moodle's `search.py` had the tree version, so the code falls back to graph search.
- The assignment asks for one search algorithm. This calls one search once, but picks the tree or graph version of A* when it runs.

**Moodle:** 18.85. Public 10, private 8.85.

**Conclusion:** Moodle has the tree version: `ey100` went from 1.38 s to 0.10 s and `ey101` from 2.37 s to 0.15 s. `ey102` did not change (2.15 s to 2.14 s), so its time was not spent in the search. This pointed to `place_tasks`.

### 2.6 Faster cpu placement (19)

- Measured on 280 random inputs with 11 tasks and 250 to 300 cpus: on the slowest one, `place_tasks` took 3.4 s of 3.7 s.
- New check in `place_tasks`: when each task still to place starts, the cpus above the already placed ones must be enough for all remaining tasks running then. Otherwise that branch is abandoned at once.
- It only abandons branches that cannot succeed, so answers do not change.
- Local, on the 12 inputs with the most placement time: time inside `place_tasks` went from 8.96 s to 1.79 s. It gave the same yes or no answer as before on 1.7 million placement checks.
- A longer brute force run on the final file was not completed.

**Moodle:** 19. Public 10, private 9.0.

**Conclusion:** `ey102` went from 2.14 s to 0.025 s and now counts as good time. Every test is fast. The only points lost are `ey105` and `ey106` (section 3).

### 2.7 Simpler version (19)

- Commit `0bbd127`. The heuristic keeps only *alone*: `shared_bound` and `queue_bound` were removed.
- `solve` calls `astar_tree_search` directly, and `place_tasks` became part of `goal_test`.

**Moodle:** 19. Public 10, private 9.0.

**Conclusion:** one simple heuristic is enough. Same schedules, and every test is still fast.

### 2.8 Shorter and readable version (19)

- 123 lines instead of 194, with no comments except the docstring of `h`.
- State is only one start time per task. Task fields are `arrival`, `duration`, `cores` and `weight`, and the number of cpus is `total_cores`.
- `run_tests.py` and `check_optimal.py` were changed to use these names. The older solution files use the old names, so these two scripts no longer work with them.
- Local, 100 large inputs: same costs as `0bbd127`, median 47.6 ms against 32.5 ms (about 1.4 times slower).

**Moodle:** 19. Public 10, private 9.0.

### 2.9 Ordinary loops (19)

- One line expressions became ordinary loops with named variables: 202 lines.
- Local, 100 inputs: exactly the same schedules as 2.8, and a median time of 0.79 times that of 2.8 (1.18 times that of `0bbd127`). These inputs include many small ones.
- Local, 56 large inputs: 14.8 s against 12.3 s for `0bbd127`, one input over 5 s for each.
- Public tests pass. No differences from two brute force checks, on 1,548 and 243 small inputs.

**Moodle:** 19. Public 10, private 9.0. Same schedules as 2.8.

### 2.10 Built on Assignment #2 (19)

- 240 lines, same style as 2.9.
- State `(now, start_times, first_allowed_task)`. Actions: start a task now, or advance the time. `path_cost` charges the waiting weight as time advances, as in Assignment #2.
- Local, 100 large inputs: same costs as 2.9, total 9.8 s against 31.7 s.
- No differences from an exhaustive solver on 2,979 small inputs, and CP-SAT found nothing cheaper on 376 larger ones.

**Moodle:** 19. Public 10, private 9.0. Same schedules as the other 19 runs.

### 2.11 Easier to read (19)

- 247 lines.
- Same search as 2.10, rewritten for a beginner: the state has named fields, one list of running tasks replaces the list of free cpus over time, and the running time of a task is charged when it starts instead of all on the first step.
- Local, 160 inputs: exactly the same schedules as 2.10, in 9.3 s against 7.1 s.
- Public tests pass. No differences from an exhaustive solver on 2,525 small inputs, and CP-SAT found nothing cheaper on 445 larger ones.

**Moodle:** 19. Public 10, private 9.0. Same schedules as the other 19 runs.

### 2.12 One rule fewer (not run on Moodle)

- `solution.py`, 231 lines.
- Removed the rule "do not advance the time if a waiting task could have run on the empty cluster". It only made the search skip work, so advancing is now allowed whenever something happens later.
- `extend` from `utils.py` copies the placement dictionary and adds one task.
- Local, 160 inputs: exactly the same schedules as 2.11, in 9.3 s against 9.6 s.
- Local, nodes expanded: 6,724 against 6,595 on the public tests, and 3,980 against 3,283 on 20 inputs with spread arrivals.
- Public tests pass, and 405 random small inputs match a brute force solver.

### 2.13 All Moodle results

Time in seconds, then grade in brackets. "over" means more than 60 s. "-" means not in the log. There is no log for the 9.6 file. "19 simpler" is 2.7, "19 short" is 2.8, "19 loops" is 2.9, "19 on A2" is 2.10 and "19 readable" is 2.11.

| Test | 10 | 16.25 | 18.85 graph | 18.85 tree | 19 | 19 simpler | 19 short | 19 loops | 19 on A2 | 19 readable | Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ex100 | 0.004 (1) | 0.002 (1) | 0.001 (1) | 0.001 (1) | 0.002 (1) | 0.002 (1) | 0.002 (1) | 0.002 (1) | 0.002 (1) | 0.003 (1) | 287 |
| ex101 | 0.020 (1) | 0.003 (1) | 0.002 (1) | 0.002 (1) | 0.002 (1) | 0.008 (1) | 0.009 (1) | 0.008 (1) | 0.009 (1) | 0.013 (1) | 194 |
| ex102 | 0.003 (1) | 0.003 (1) | 0.004 (1) | 0.004 (1) | 0.004 (1) | 0.070 (1) | 0.077 (1) | 0.074 (1) | 0.089 (1) | 0.126 (1) | 964 |
| ex103 | 0.008 (1) | 0.004 (1) | 0.006 (1) | 0.005 (1) | 0.005 (1) | 0.014 (1) | 0.006 (1) | 0.005 (1) | 0.007 (1) | 0.020 (1) | 108 |
| ex104 | 0.006 (1) | 0.006 (1) | 0.004 (1) | 0.003 (1) | 0.006 (1) | 0.013 (1) | 0.006 (1) | 0.014 (1) | 0.019 (1) | 0.020 (1) | 367 |
| ex105 | 0.008 (1) | 0.003 (1) | 0.004 (1) | 0.003 (1) | 0.003 (1) | 0.002 (1) | 0.003 (1) | 0.002 (1) | 0.001 (1) | 0.001 (1) | 268 |
| ex106 | 4.188 (1) | 0.298 (1) | 0.074 (1) | 0.039 (1) | 0.032 (1) | 0.036 (1) | 0.027 (1) | 0.050 (1) | 0.019 (1) | 0.028 (1) | 562 |
| ex107 | 0.005 (1) | 0.013 (1) | 0.038 (1) | 0.024 (1) | 0.011 (1) | 0.079 (1) | 0.118 (1) | 0.084 (1) | 0.120 (1) | 0.147 (1) | 259 |
| ex108 | 0.027 (1) | 0.009 (1) | 0.007 (1) | 0.008 (1) | 0.009 (1) | 0.013 (1) | 0.017 (1) | 0.014 (1) | 0.021 (1) | 0.010 (1) | 320 |
| ex109 | 0.189 (1) | 0.039 (1) | 0.019 (1) | 0.014 (1) | 0.013 (1) | 0.005 (1) | 0.005 (1) | 0.004 (1) | 0.005 (1) | 0.002 (1) | 37 |
| ey100 | over (0) | 46.57 (0.75) | 1.38 (1) | 0.10 (1) | 0.10 (1) | 0.20 (1) | 0.24 (1) | 0.20 (1) | 0.06 (1) | 0.08 (1) | 11236 |
| ey101 | over (0) | over (0) | 2.37 (1) | 0.15 (1) | 0.14 (1) | 0.11 (1) | 0.12 (1) | 0.11 (1) | 0.035 (1) | 0.04 (1) | 11563 |
| ey102 | over (0) | over (0) | 2.15 (0.85, fair time) | 2.14 (0.85, fair time) | **0.025 (1)** | 0.013 (1) | 0.013 (1) | 0.011 (1) | 0.007 (1) | 0.009 (1) | 6769 |
| ey103 | over (0) | 5.31 (1) | 0.07 (1) | 0.03 (1) | 0.03 (1) | 0.02 (1) | 0.02 (1) | 0.01 (1) | 0.005 (1) | 0.007 (1) | 2822 |
| ey104 | over (0) | 1.50 (0.5, sub-optimal 8558) | 0.22 (1) | 0.06 (1) | 0.04 (1) | 0.05 (1) | 0.05 (1) | 0.04 (1) | 0.04 (1) | 0.04 (1) | 8542 |
| ey105 | over (0) | 0.40 (0.5, sub-optimal) | 0.09 (0.5, sub-optimal) | 0.02 (0.5, sub-optimal) | 0.02 (0.5, sub-optimal) | 0.04 (0.5, sub-optimal) | 0.05 (0.5, sub-optimal) | 0.03 (0.5, sub-optimal) | 0.03 (0.5, sub-optimal) | 0.05 (0.5, sub-optimal) | 10806 |
| ey106 | over (0) | 0.10 (0.5, sub-optimal) | 0.04 (0.5, sub-optimal) | 0.02 (0.5, sub-optimal) | 0.009 (0.5, sub-optimal) | 0.018 (0.5, sub-optimal) | 0.008 (0.5, sub-optimal) | 0.019 (0.5, sub-optimal) | 0.008 (0.5, sub-optimal) | 0.022 (0.5, sub-optimal) | 17078 |
| ey107 | - | 0.035 (1) | 0.005 (1) | 0.010 (1) | 0.004 (1) | 0.004 (1) | 0.003 (1) | 0.004 (1) | 0.008 (1) | 0.007 (1) | 8266 |
| ey108 | - | 0.069 (1) | 0.022 (1) | 0.012 (1) | 0.018 (1) | 0.012 (1) | 0.013 (1) | 0.005 (1) | 0.007 (1) | 0.009 (1) | 10423 |
| ey109 | - | 0.026 (1) | 0.008 (1) | 0.011 (1) | 0.013 (1) | 0.004 (1) | 0.005 (1) | 0.006 (1) | 0.005 (1) | 0.007 (1) | 3158112570 |

## 3. Open problem: `ey105` and `ey106`

The 16.25 file and the later ones use very different searches and return the same costs, 10806 and 17078, both marked sub-optimal.

| Check of the 18.85 solver | Result |
|---|---|
| Independent brute force, arrivals up to 40 | 11,869 inputs, 0 differences |
| Same search without heuristic or shortcuts, up to 256 cpus and arrivals up to 150 | 1,271 inputs, 0 differences |
| Brute force, including inputs where neighbouring cpus force a delay | 7,444 inputs, 0 differences |

No error was found, but that is not a proof. These checks were run on earlier versions than the 19 file.

### Why we do not know how to get 20

- The only lost point is 0.5 on `ey105` and 0.5 on `ey106`. Moodle only says "sub-optimal": it gives neither the input nor the expected cost.
- All three statements were compared with the model and no difference was found: cpus must be contiguous (`v..v+s-1`), no preemption, one task per cpu, `a >= 0`, `p > 0`, `0 < s <= S`, `w > 0`, cost is the sum of `w * (end - a)`. Assignment #2 adds no scheduling rule.
- Every version that finished these two tests (16.25 to 19 loops) returns exactly the same start times and costs. Speed is not the problem (under 0.05 s in the last run).
- The two newest Moodle runs use only the *alone* heuristic, so `shared_bound` and `queue_bound` are not the cause.
- Random testing never found a case where the solver was wrong.

### Check against an independent solver

`solution.py` was compared with the CP-SAT solver of Google OR-Tools 9.11, which works in a completely different way. Inputs had 7 to 11 tasks.

| Inputs | Compared | CP-SAT proved its cost optimal | Cheaper without neighbouring cpus |
|---|---|---|---|
| 40 to 260 cpus, like the private tests | 206 | 206 | 0 |
| 5 to 12 cpus | 412 | 412 | 3 |
| Repeated identical tasks | 206 | 195 | 0 |
| Arrivals up to 300 | 205 | 205 | 0 |
| Weights around 10,000,000 | 205 | 205 | 0 |

- CP-SAT never found a cheaper valid schedule, and every cost it proved optimal was the same as ours. We found **no missing case in the search**.
- The checks used the tasks as read by our `load`, so they do not test the reading of the file.
- "Cheaper without neighbouring cpus": CP-SAT only counted free cpus. Our cost was still the optimum with neighbouring cpus. For example 342 instead of 344.
- On the 10 public tests both rules give the same costs, so the public tests cannot show which rule the grader uses.

### Moodle probe: neighbouring cpus

`diagnostic_neighbouring_cpus.py` was submitted once. It is the 2.9 solver, except that it adds 1000000 to every start time when a cheaper schedule had enough free cpus that were not neighbours.

**Moodle:** 19. Public 10, private 9.0. All 20 schedules were the same as in the other 19 runs, with no start time changed, including `ey105` and `ey106`.

**Conclusion:** on these two tests, our search found nothing cheaper even when only counting free cpus. So no rule about cpu positions explains the lost points. If the search is right, no schedule that respects arrival times, durations and the number of cpus costs less than 10806 and 17078.

### Where to look next

1. **Ask the instructors** to check the expected cost of the two tests, and for a schedule with that cost. Our schedules are in section 7.
2. What this does not rule out: a mistake in the search that no random input reached, a grader that reads the input differently, or an expected cost that is not the lowest one.

### Message to the instructors (draft, not sent)

> Subject: Assignment #3, expected cost of ey105 and ey106
>
> Dear Professors,
>
> Our solution is marked sub-optimal only on ey105 and ey106. In both cases it passes validation, with costs 10806 and 17078:
>
> ey105: [(21,0),(55,0),(75,53),(50,0),(114,0),(77,0),(4,37),(54,53),(129,0)]
>
> ey106: [(33,0),(62,0),(77,53),(36,36),(18,0),(41,53),(84,0)]
>
> We compared our solver with an independent exact solver on about 1,200 random inputs and found no cheaper schedule. We also made a test submission, which found no cheaper schedule for these two tests even when the contiguous cores requirement was ignored.
>
> Could you please check the expected cost of these two tests and, if it is lower than ours, share a schedule that achieves it or tell us which rule we are missing?
>
> Thank you.

## Notes for whoever continues

- `python3 run_tests.py public3` checks validity and prints costs, but cannot tell if a cost is optimal. Expected costs of `ex100` to `ex109`: 287, 194, 964, 108, 367, 268, 562, 259, 320, 37.
- `python3 check_optimal.py 20` compares those costs, and random small inputs for 20 seconds, with a brute force solver.
- The other test scripts used for the numbers in this file were temporary and are not in the repo.
- The statements forbid public repositories and publishing the instructors' files, and mark AI use as RED. Make the repo private and confirm the current AI rule in writing before the deadline (11-December-2026).

## 4. How the current solution works

| Search concept | In the code |
|---|---|
| State | `State(time, start_times, first_allowed_task)`, `-1` for tasks not started |
| Actions | Start a task now, or advance to the next arrival or task end |
| Goal test | All tasks started and `stack_tasks` finds cpus for them |
| Path cost | Starting a task: `weight * duration`. Advancing time: the waiting weight times the time passed |
| Search | A* tree search |

### Heuristic

Each waiting task starts as soon as it has arrived and the running tasks leave enough cpus free, then runs, ignoring the other waiting tasks. This is a relaxed (easier) problem, so it never overestimates.

### Why no optimal schedule is lost

Take, among the optimal schedules, one with the smallest sum of start times, and add its tasks in order of start time (ties by task number).

| Rule | In the code | Reason |
|---|---|---|
| Start on arrival or when a running task ends | `can_start_now` | Otherwise the task could move earlier, with no extra cost. |
| Choices in order of start time, then task number | `first_allowed_task` | Another order is the same schedule. |
| Identical tasks in number order | `identical_task_is_waiting_before` | Swapping them changes no cost. |

### Placing the tasks on the cpus

In any valid placement, each task can be pushed down until it rests on cpu 0 or on a task that runs at the same time. So `stack_tasks` places the tasks from the bottom up, trying every order, and finds a placement whenever one exists. `not_enough_room_above` only makes this faster: it gives up when the tasks still to place cannot fit above the placed ones.

### Why A*

A* with an admissible heuristic returns the cheapest goal. Greedy search is not optimal. Recursive best-first search was slower (2.5). The tree version is enough because no state repeats.

## 5. What changed from Assignment #2

The two actions are kept. The path cost still charges the waiting weight as time advances, and now charges the running time when a task starts. Now the search is informed (A* with `h`), the state has start times instead of the time each cpu becomes free, and the cpus are chosen in the goal test.

Its rule "a task must touch a busy cpu or the cluster edge" can lose the optimum: it returns **69** instead of **68** on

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
| State, actions, goal test, path cost | The rules that skip repeated or useless schedules |
| A*, admissible heuristics | Pushing tasks down to place them |
| Relaxed problems (Search part B, slide 24) | |
| Backtracking search (CSP slides, used in `stack_tasks`) | |
| Recursive best-first search | |

## 7. Schedules returned on Moodle

Times, costs and grades are in section 2.13. The 18.85 graph, 18.85 tree, all six 19 runs and the probe returned identical schedules on every test.

### Private tests, 18.85 and the 19 versions

```
ey100 [(16,0),(20,1),(47,1),(54,7),(1,1),(29,7),(29,10),(9,7),(1,14)]
ey101 [(31,0),(53,6),(12,6),(27,6),(7,0),(13,13),(1,5),(45,4),(14,16)]
ey102 [(2,0),(39,37),(23,0),(36,103),(23,37),(9,77),(12,146),(32,179),(3,217),(44,0),(23,234)]
ey103 [(5,0),(34,0),(24,6),(25,9),(13,0),(25,10),(24,0),(2,11),(2,6)]
ey104 [(87,0),(101,0),(38,0),(42,6),(1,0),(9,4),(21,10),(25,4),(19,7),(0,0)]
ey105 [(21,0),(55,0),(75,53),(50,0),(114,0),(77,0),(4,37),(54,53),(129,0)]   10806, sub-optimal
ey106 [(33,0),(62,0),(77,53),(36,36),(18,0),(41,53),(84,0)]                 17078, sub-optimal
ey107 [(3,0),(42,59),(0,49),(7,94),(49,0),(82,0),(45,0),(105,0)]
ey108 [(3,0),(42,55),(0,49),(7,94),(81,0),(58,0),(45,0),(114,0)]
ey109 [(10,0),(6,9),(3,0),(0,0),(15,0),(15,4),(6,3),(10,10),(13,9)]
```

### Private tests, 16.25 (`ey101` and `ey102` passed the time limit)

```
ey100 [(16,4),(29,8),(56,7),(40,5),(1,0),(15,5),(20,0),(9,8),(1,14)]
ey103 [(5,7),(34,6),(24,2),(25,1),(13,1),(25,5),(24,7),(2,0),(2,1)]
ey104 [(91,0),(105,0),(42,0),(34,7),(1,0),(9,4),(21,11),(25,6),(19,4),(0,0)]   8558, sub-optimal
ey105 [(21,59),(55,42),(75,0),(50,58),(114,0),(77,63),(4,0),(54,0),(129,55)]   10806, sub-optimal
ey106 [(33,0),(62,0),(77,54),(36,58),(18,0),(41,63),(84,6)]                    17078, sub-optimal
ey107 [(3,45),(42,0),(0,0),(7,94),(49,35),(82,41),(45,43),(105,23)]
ey108 [(3,45),(42,0),(0,0),(7,94),(81,37),(58,41),(45,43),(114,23)]
ey109 [(10,0),(6,10),(3,0),(0,0),(15,5),(15,2),(6,9),(10,9),(13,10)]
```

### Public tests, 18.85 and the 19 versions

```
ex100 [(18,0),(24,0),(2,0),(9,0),(3,2),(33,0)]
ex101 [(0,0),(7,0),(10,1),(5,0),(16,0),(25,0),(4,2)]
ex102 [(45,0),(8,0),(12,0),(25,0),(40,0),(34,0),(0,0),(19,0),(6,0)]
ex103 [(1,0),(4,0),(11,0),(5,0),(8,0),(5,3),(17,0)]
ex104 [(5,0),(23,0),(8,0),(33,0),(2,0),(8,1),(16,0)]
ex105 [(5,0),(10,1),(8,2),(3,0),(5,1)]
ex106 [(8,0),(0,4),(3,3),(4,0),(22,2),(3,1),(7,4),(8,2)]
ex107 [(45,0),(56,0),(36,0),(8,0),(15,0),(22,0),(29,0),(7,0)]
ex108 [(0,0),(20,0),(26,0),(3,0),(1,4),(10,0),(5,0)]
ex109 [(2,0),(3,1),(6,1),(1,2),(1,3),(1,1),(4,2)]
```

The 10 file's log has the same public costs, no finished private test, and was pasted twice with identical content. In every log: "Basic test OK", validation OK on all finished tests.
