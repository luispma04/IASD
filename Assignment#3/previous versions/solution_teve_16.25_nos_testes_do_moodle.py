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

        # State representation:
        # (current_time, tuple_of_cpu_free_times, tuple_of_waiting_task_indices, last_task_index)
        # Initially all CPUs are free and all tasks are waiting.
        # last_task_index is the last task started at current_time (-1 if none).
        self.initial = (0, (0,) * self.S, tuple(range(self.N)), -1)

    def actions(self, state):
        """Returns the list of actions that can be executed in the given state.
        An action (i, v) starts task i on cpus v..v+s-1, as early as possible."""
        now, free, waiting, last = state
        if not waiting:
            return []

        # The first moment at which some waiting task could already be finished
        starts = self.earliest_starts(state)
        first_end = min(starts[i] + self.tasks[i].p for i in waiting)

        changes = self.change_points(free)

        acts = []
        for i in waiting:
            # Identical tasks are interchangeable: start them in index order
            if any(j < i and self.tasks[j] == self.tasks[i] for j in waiting):
                continue

            for v in self.positions(changes, self.tasks[i].s):
                start = self.start_time(state, i, v)

                # Tasks starting at the same time are added in index order,
                # so the same schedule is not built in many different orders
                if start == now and i < last:
                    continue

                # Starting this late leaves a gap where a whole task fits,
                # so this can never be part of the best schedule
                if start >= first_end:
                    continue

                acts.append((i, v))

        return acts

    def start_time(self, state, i, v):
        """Time at which task i starts if placed on cpus v..v+s-1: as soon as
        it has arrived and all those cpus are free."""
        now, free = state[:2]
        task = self.tasks[i]
        return max(now, task.a, max(free[v:v + task.s]))

    def change_points(self, free):
        """Cpu numbers c where cpu c-1 and cpu c become free at different times."""
        return [c for c in range(1, self.S) if free[c - 1] != free[c]]

    def positions(self, changes, s):
        """Positions worth trying for a task that needs s cpus: touching an end
        of the cluster, or with one side on a change point.

        The earliest possible start is always found at one of these. Trying
        only these in actions() is a shortcut: much faster on large clusters,
        but in rare cases it misses the cheapest schedule."""
        last = self.S - s
        positions = {0, last}
        for c in changes:
            if c <= last:
                positions.add(c)      # left side on the change point
            if c >= s:
                positions.add(c - s)  # right side on the change point
        return sorted(positions)

    def earliest_starts(self, state):
        """Earliest time at which each waiting task can start, over all
        positions. Tasks with the same size share the work."""
        now, free, waiting = state[0], state[1], state[2]
        changes = self.change_points(free)
        window = {}  # cpus needed -> first time such a block of cpus is free
        starts = {}
        for i in waiting:
            task = self.tasks[i]
            if task.s not in window:
                window[task.s] = min(max(free[v:v + task.s])
                                     for v in self.positions(changes, task.s))
            starts[i] = max(now, task.a, window[task.s])
        return starts

    def result(self, state, action):
        """Returns the state that results from executing the given action in the given state."""
        now, free, waiting, last = self.place(state, action)

        # Mirror symmetry: reading the cpus from top to bottom or from bottom to
        # top gives the same costs, so we always keep the smaller of the two
        free = min(free, free[::-1])

        return (now, free, waiting, last)

    def place(self, state, action):
        """Returns the state after the action, with the cpus not yet mirrored."""
        i, v = action
        task = self.tasks[i]
        start = self.start_time(state, i, v)

        # 1. The cpus used by the task are busy until it ends
        free = list(state[1])
        free[v:v + task.s] = [start + task.p] * task.s

        # 2. The task is no longer waiting
        waiting = tuple(j for j in state[2] if j != i)

        now, last = start, i

        # 3. If no waiting task can start now, move the time forward
        if waiting:
            next_start = min(self.earliest_starts((now, free, waiting)).values())
            if next_start > now:
                now = next_start
                last = -1

        # 4. A cpu freed in the past is the same as a cpu freed right now,
        # so equal situations give equal states
        free = tuple(max(f, now) for f in free)

        return (now, free, waiting, last)

    def goal_test(self, state):
        """Returns True if every task has started."""
        waiting = state[2]
        return not waiting

    def path_cost(self, c, state1, action, state2):
        """Returns the cost of a solution path that arrives at state2 from
        state1 via action, assuming cost c to get up to state1. Each action adds
        the weighted flow time of its task: weight * (end - arrival)."""
        i, v = action
        task = self.tasks[i]
        end = self.start_time(state1, i, v) + task.p
        return c + task.w * (end - task.a)

    def solve(self):
        """Calls the informed search algorithm chosen.
        Returns a solution using the specified format."""
        # Call the chosen informed search algorithm from search.py once and only once
        node = search.astar_search(self)
        if node is None:
            return None

        # Reconstruct the solution list of tuples [(u_0, v_0), (u_1, v_1), ...]
        solution = [None] * self.N

        # result() may mirror the cpus. "mirrored" says whether the states are
        # currently upside down compared with the real cluster
        mirrored = False
        for step in node.path()[1:]:
            i, v = step.action
            before = step.parent.state
            start_time = self.start_time(before, i, v)

            # Translate the cpu number back to the real cluster
            if mirrored:
                first_core = self.S - v - self.tasks[i].s
            else:
                first_core = v
            solution[i] = (start_time, first_core)

            # Did this step mirror the cpus? Then the orientation changes
            if step.state[1] != self.place(before, step.action)[1]:
                mirrored = not mirrored

        return solution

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
        state = node.state
        starts = self.earliest_starts(state)
        return max(self.alone_bound(state[2], starts),
                   self.shared_bound(state),
                   self.queue_bound(state[2], starts))

    def alone_bound(self, group, starts):
        """Relaxation 1: each task of the group starts as early as if it was
        the only waiting task."""
        total = 0
        for i in group:
            task = self.tasks[i]
            total += task.w * (starts[i] + task.p - task.a)
        return total

    def queue_bound(self, waiting, starts):
        """Relaxation 3: a task is wide if it needs more than half of the cpus,
        so two wide tasks never run at the same time. Narrow tasks are counted
        as in alone_bound. Wide tasks run one after another, ignoring arrival
        times, highest weight / duration first (Smith's rule, the cheapest
        order)."""
        wide = [i for i in waiting if 2 * self.tasks[i].s > self.S]
        if len(wide) < 2:
            return 0  # nothing to queue: alone_bound already covers it

        narrow = [i for i in waiting if i not in wide]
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

    def shared_bound(self, state):
        """Relaxation 2: waiting tasks share the cpus, but each one may be cut
        into p * s pieces (1 cpu during 1 time unit) placed anywhere. Arrival
        times are ignored.

        The pieces fill the free cpus from now on, taking first the tasks with
        most weight per piece. A task running without cuts from start to end
        has its average piece at end - p/2, so we estimate
        end = average piece time + p/2.

        Between two moments at which cpus become free, the number of free cpus
        does not change, so each such interval is filled in one step."""
        now, free, waiting = state[0], state[1], state[2]
        times = sorted(free)
        room = 0  # number of cpus free during the current interval
        while room < self.S and times[room] <= now:
            room += 1
        filled = 0  # pieces already placed in the current interval
        total = 0

        for i in self.by_priority:
            if i not in waiting:
                continue
            task = self.tasks[i]
            pieces = task.p * task.s
            pieces_left = pieces
            sum_of_times = 0

            while pieces_left > 0:
                if room < self.S:
                    space = room * (times[room] - now) - filled
                else:
                    space = pieces_left  # last interval: it never ends

                if space == 0:
                    # This interval is full, go to the next one
                    now = times[room]
                    filled = 0
                    while room < self.S and times[room] <= now:
                        room += 1
                else:
                    used = min(space, pieces_left)
                    sum_of_times += (self.sum_times(now, room, filled + used)
                                     - self.sum_times(now, room, filled))
                    filled += used
                    pieces_left -= used

            end = sum_of_times / pieces + task.p / 2
            total += task.w * (end - task.a)

        return total

    def sum_times(self, now, room, n):
        """Sum of the times of the first n pieces placed from time now on room
        cpus. Each piece counts the middle of its time unit."""
        if n == 0:
            return 0
        units, rest = divmod(n, room)
        return n * (now + 0.5) + room * units * (units - 1) / 2 + rest * units
