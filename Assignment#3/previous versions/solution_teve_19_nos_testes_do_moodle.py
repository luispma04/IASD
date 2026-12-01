import search
from collections import namedtuple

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
        self.by_priority = []  # Task indices, most weight per unit of work first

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

        # Used by the heuristic, so it is sorted only once
        self.by_priority = sorted(
            range(self.N),
            key=lambda i: self.tasks[i].w / (self.tasks[i].p * self.tasks[i].s),
            reverse=True)

        # State representation: (current_time, start_times, last_task_index)
        # start_times has one entry per task, -1 while the task has not started.
        # last_task_index is the last task started at current_time.
        # The search only decides WHEN tasks start. Which cpus they use is
        # worked out at the end, by place_tasks().
        self.initial = (0, (-1,) * self.N, -1)

    def waiting_tasks(self, state):
        """Indices of the tasks that have not started."""
        starts = state[1]
        return [i for i in range(self.N) if starts[i] < 0]

    def running_tasks(self, state):
        """(end time, cpus) of the tasks still running, earliest end first."""
        now, starts = state[0], state[1]
        running = []
        for i, start in enumerate(starts):
            if start >= 0 and start + self.tasks[i].p > now:
                running.append((start + self.tasks[i].p, self.tasks[i].s))
        return sorted(running)

    def earliest_starts(self, state, running):
        """For each waiting task, the first time at which it has arrived and
        enough cpus are free."""
        now = state[0]
        starts = {}
        for i in self.waiting_tasks(state):
            task = self.tasks[i]
            time = now
            free = self.S - sum(cpus for end, cpus in running)
            # Wait for running tasks to end until there is room
            for end, cpus in running:
                if free >= task.s:
                    break
                time = end
                free += cpus
            starts[i] = max(task.a, time)
        return starts

    def actions(self, state):
        """Returns the list of actions that can be executed in the given state.
        An action (i, u) starts task i at time u."""
        now, last = state[0], state[2]
        waiting = self.waiting_tasks(state)
        if not waiting:
            return []

        running = self.running_tasks(state)
        earliest = self.earliest_starts(state, running)
        end_times = sorted({end for end, cpus in running})

        # From all_idle on, every cpu is free. This is the first moment at
        # which some waiting task could be finished using that empty cluster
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

                # A whole task fits in the empty cluster before this start,
                # so this can never be part of the best schedule
                if start >= first_end:
                    continue

                acts.append((i, start))

        return acts

    def result(self, state, action):
        """Returns the state that results from executing the given action in the given state."""
        i, start = action
        starts = list(state[1])
        starts[i] = start
        return (start, tuple(starts), i)

    def goal_test(self, state):
        """Returns True if every task has started and the tasks fit on
        neighbouring cpus."""
        starts = state[1]
        return -1 not in starts and self.place_tasks(starts) is not None

    def place_tasks(self, starts):
        """Returns the first cpu of each task, so that no two tasks overlap,
        or None if that is impossible.

        Like stacking blocks: in any valid placement every task can be pushed
        down until it rests on cpu 0 or on a task that runs at the same time.
        So we drop the tasks one by one, from the bottom up, trying every
        order (backtracking)."""
        cores = [None] * self.N

        def overlap(i, j):
            """True if tasks i and j run at the same time."""
            return (starts[i] < starts[j] + self.tasks[j].p
                    and starts[j] < starts[i] + self.tasks[i].p)

        def running(i, time):
            """True if task i is running at that moment."""
            return starts[i] <= time < starts[i] + self.tasks[i].p

        def drop(left, lowest):
            if not left:
                return True

            # Give up early: the tasks left must go above "lowest" and above
            # the placed tasks that run with them. When each one starts, there
            # must be enough cpus up there for all of those running then
            for i in left:
                time = starts[i]
                floor = max([lowest] + [cores[j] + self.tasks[j].s for j in range(self.N)
                                        if cores[j] is not None and running(j, time)])
                needed = sum(self.tasks[j].s for j in left if running(j, time))
                if floor + needed > self.S:
                    return False

            options = []
            for i in left:
                # Task i rests on the highest placed task that runs with it
                v = max((cores[j] + self.tasks[j].s for j in range(self.N)
                         if cores[j] is not None and overlap(i, j)), default=0)
                if v + self.tasks[i].s > self.S:
                    return False  # it can only get higher later
                options.append((v, i))

            for v, i in sorted(options):
                # Bottom up: never go below the previous task
                if v >= lowest:
                    cores[i] = v
                    if drop(left - {i}, v):
                        return True
                    cores[i] = None
            return False

        return cores if drop(set(range(self.N)), 0) else None

    def path_cost(self, c, state1, action, state2):
        """Returns the cost of a solution path that arrives at state2 from
        state1 via action, assuming cost c to get up to state1. Each action adds
        the weighted flow time of its task: weight * (end - arrival)."""
        i, start = action
        task = self.tasks[i]
        return c + task.w * (start + task.p - task.a)

    def solve(self):
        """Calls the informed search algorithm chosen.
        Returns a solution using the specified format."""
        # A* tree search: no two sequences of actions give the same state, so
        # there are no repeated states to look for. Graph search would still
        # scan its whole frontier for them, which is most of its running time.
        # Older versions of search.py do not have the tree version, and then
        # the graph version gives the same answer, only more slowly.
        astar = getattr(search, 'astar_tree_search', search.astar_search)
        # Call the chosen informed search algorithm once and only once
        node = astar(self)
        if node is None:
            return None

        # The solution list of tuples [(u_0, v_0), (u_1, v_1), ...]
        starts = node.state[1]
        return list(zip(starts, self.place_tasks(starts)))

    def h(self, node):
        """Returns the heuristic value for node: a lower bound on the cost of
        starting all the waiting tasks.

        It is the largest of three bounds, each one the exact cost of a relaxed
        (easier) version of the problem:
          - alone_bound: waiting tasks do not get in each other's way;
          - shared_bound: waiting tasks can be cut into small pieces;
          - queue_bound: only tasks too wide to run side by side get in each
            other's way.
        All three are consistent, so their maximum is also consistent."""
        running = self.running_tasks(node.state)
        starts = self.earliest_starts(node.state, running)
        return max(self.alone_bound(starts, starts),
                   self.shared_bound(node.state[0], running, starts),
                   self.queue_bound(starts))

    def alone_bound(self, group, starts):
        """Relaxation 1: each task of the group starts as early as if it was
        the only waiting task."""
        total = 0
        for i in group:
            task = self.tasks[i]
            total += task.w * (starts[i] + task.p - task.a)
        return total

    def shared_bound(self, now, running, starts):
        """Relaxation 2: each waiting task may be cut into p * s pieces (1 cpu
        during 1 time unit). The pieces of a task only exist from its earliest
        start on.

        The free cpus are filled from now on, giving them first to the tasks
        with most weight per piece. A task running without cuts from start to
        end has its average piece at end - p/2, so we estimate
        end = average piece time + p/2.

        The number of free cpus and of available tasks only changes at certain
        times, so each interval between them is filled in one step."""
        changes = {end for end, cpus in running} | set(starts.values())
        changes = sorted(t for t in changes if t > now)
        changes.append(float('inf'))

        left = {i: self.tasks[i].p * self.tasks[i].s
                for i in self.by_priority if i in starts}  # pieces not placed
        sum_of_times = dict.fromkeys(left, 0)

        for next_change in changes:
            free = self.S - sum(cpus for end, cpus in running if end > now)
            if free:
                space = free * (next_change - now)
                filled = 0
                for i in left:
                    if left[i] and starts[i] <= now:
                        used = min(left[i], space - filled)
                        sum_of_times[i] += (self.sum_times(now, free, filled + used)
                                            - self.sum_times(now, free, filled))
                        filled += used
                        left[i] -= used
                        if filled == space:
                            break
            if not any(left.values()):
                break
            now = next_change

        total = 0
        for i in left:
            task = self.tasks[i]
            end = sum_of_times[i] / (task.p * task.s) + task.p / 2
            total += task.w * (end - task.a)
        return total

    def sum_times(self, now, cpus, n):
        """Sum of the times of the first n pieces placed from time now on that
        many cpus. Each piece counts the middle of its time unit."""
        units, rest = divmod(n, cpus)
        return n * (now + 0.5) + cpus * units * (units - 1) / 2 + rest * units

    def queue_bound(self, starts):
        """Relaxation 3: a task is wide if it needs more than half of the cpus,
        so two wide tasks never run at the same time. Narrow tasks are counted
        as in alone_bound. Wide tasks run one after another, ignoring arrival
        times, highest weight / duration first (Smith's rule, the cheapest
        order)."""
        wide = [i for i in starts if 2 * self.tasks[i].s > self.S]
        if len(wide) < 2:
            return 0  # nothing to queue: alone_bound already covers it

        narrow = [i for i in starts if i not in wide]
        wide.sort(key=lambda i: self.tasks[i].w / self.tasks[i].p, reverse=True)
        time = min(starts[i] for i in wide)
        total = 0
        for i in wide:
            task = self.tasks[i]
            time += task.p
            total += task.w * (time - task.a)

        # The wide part can also use alone_bound if that is larger
        wide_cost = max(total, self.alone_bound(wide, starts))
        return self.alone_bound(narrow, starts) + wide_cost
