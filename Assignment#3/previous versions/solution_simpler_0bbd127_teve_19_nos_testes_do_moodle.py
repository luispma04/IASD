from collections import namedtuple

import search

# Named tuple representing a task:
# a: arrival time, p: processing time (duration), s: number of CPU cores required, w: priority weight
Task = namedtuple('Task', ['a', 'p', 's', 'w'])


class CRSproblem(search.Problem):
    def __init__(self):
        """Method that instantiate your class.
        You can change the content of this.
        self.initial is where the initial state of
        the CRS problem should be saved."""
        super().__init__(initial=None)

        self.S = None          # Total number of CPU cores in the cluster
        self.N = None          # Total number of tasks to schedule
        self.tasks = []        # List of Task objects

    def result(self, state, action):
        """Returns the state that results from executing the given action in the given state."""
        i, start = action
        starts = list(state[1])
        starts[i] = start
        return (start, tuple(starts), i)

    def actions(self, state):
        """Returns the list of actions that can be executed in the given state.
        An action (i, u) starts task i at time u."""
        now, starts, last = state
        waiting = [i for i, start in enumerate(starts) if start < 0]
        if not waiting:
            return []

        running = []
        for i, start in enumerate(starts):
            if start >= 0 and start + self.tasks[i].p > now:
                running.append((start + self.tasks[i].p, self.tasks[i].s))
        running.sort()
        earliest = {}
        free_now = self.S - sum(cpus for _, cpus in running)
        for i in waiting:
            task = self.tasks[i]
            time = now
            free = free_now
            # Wait for running tasks to end until there is room
            for end, cpus in running:
                if free >= task.s:
                    break
                time = end
                free += cpus
            earliest[i] = max(task.a, time)
        end_times = sorted({end for end, cpus in running})

        # Find when the first waiting task could finish on the idle cluster.
        all_idle = end_times[-1] if end_times else now
        first_end = min(max(all_idle, self.tasks[i].a) + self.tasks[i].p for i in waiting)

        acts = []
        for i in waiting:
            # Identical tasks are interchangeable: start them in index order
            if any(j < i and self.tasks[j] == self.tasks[i] for j in waiting):
                continue

            # As early as possible, or later, when some running task ends (the
            # free cpus may not be next to each other before that)
            first = earliest[i]
            for start in [first] + [end for end in end_times if end > first]:
                # Tasks starting at the same time are added in index order
                if start == now and i < last:
                    continue

                # If the next start leaves a full slot idle, moving a waiting
                # task into that slot would lower the weighted flow time.
                if start >= first_end:
                    continue

                acts.append((i, start))

        return acts

    def goal_test(self, state):
        """Return whether the complete schedule fits on contiguous cores."""
        starts = state[1]
        if -1 in starts:
            return False

        ends = [start + task.p for start, task in zip(starts, self.tasks)]
        active = [{j for j in range(self.N) if starts[j] <= start < ends[j]}
                  for start in starts]
        # Two tasks overlap if either starts during the other's run.
        overlaps = [active[i] | {j for j in range(self.N) if i in active[j]}
                    for i in range(self.N)]
        # Place blocks from the lowest core upward. Each block rests on
        # core zero or just above a previously placed overlapping block.
        stack = [([-1] * self.N, 0)]
        while stack:
            cores, lowest = stack.pop()
            waiting = [i for i, core in enumerate(cores) if core < 0]
            if not waiting:
                self.placement = cores
                return True

            options = []
            for i in waiting:
                # All unplaced tasks active at this time must fit above
                # both the current floor and the active placed blocks.
                floor = lowest
                needed = 0
                for j in active[i]:
                    if cores[j] < 0:
                        needed += self.tasks[j].s
                    else:
                        floor = max(floor, cores[j] + self.tasks[j].s)
                if floor + needed > self.S:
                    break
                base = max((cores[j] + self.tasks[j].s for j in overlaps[i]
                            if cores[j] >= 0), default=0)
                if base + self.tasks[i].s > self.S:
                    break
                if base >= lowest:
                    options.append((base, i))
            else:
                # Expand these options only if every capacity check passed.
                for base, i in sorted(options, reverse=True):
                    child = cores.copy()
                    child[i] = base
                    stack.append((child, base))
        return False

    def path_cost(self, c, state1, action, state2):
        """Returns the cost of a solution path that arrives at state2 from
        state1 via action, assuming cost c to get up to state1. Each action adds
        the weighted flow time of its task: weight * (end - arrival)."""
        i, start = action
        task = self.tasks[i]
        return c + task.w * (start + task.p - task.a)

    def solve(self):
        """Run A* tree search and return the placements in input order."""
        node = search.astar_tree_search(self)
        if node is None:
            return None
        return list(zip(node.state[1], self.placement))

    def load(self, fh):
        """loads a CRS problem from the file object fh.
        You may initialize self.initial here."""
        # Split every line into words, skipping empty lines and comment lines
        rows = [line.split() for line in fh]
        rows = [row for row in rows if row and not row[0].startswith('#')]

        # The first row contains S (number of CPUs) and N (number of tasks),
        # the following rows define each task: arrival, duration, cpus, weight
        self.S, self.N = int(rows[0][0]), int(rows[0][1])
        self.tasks = [Task(*map(int, row[:4])) for row in rows[1:]]

        # State representation: (current_time, start_times, last_task_index)
        # start_times has one entry per task, -1 while the task has not started.
        # last_task_index is the last task started at current_time.
        # A* chooses start times. goal_test assigns contiguous cores.
        self.initial = (0, (-1,) * self.N, -1)

    def h(self, node):
        """Sum the minimum weighted flow time of each unscheduled task."""
        now, starts, _ = node.state
        running = []
        for task, start in zip(self.tasks, starts):
            end = start + task.p
            if start >= 0 and end > now:
                running.append((end, task.s))
        running.sort()
        free_now = self.S - sum(cpus for _, cpus in running)

        estimate = 0
        for task, start in zip(self.tasks, starts):
            if start >= 0:
                continue

            # Give this task all available cores, including scattered ones.
            # Ignoring contention from other waiting tasks gives a lower bound.
            time = now
            free = free_now
            for end, cpus in running:
                if free >= task.s:
                    break
                time = end
                free += cpus
            earliest_start = max(task.a, time)
            estimate += task.w * (earliest_start + task.p - task.a)

        return estimate
