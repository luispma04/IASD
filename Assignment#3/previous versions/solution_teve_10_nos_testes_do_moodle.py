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
        first_end = min(self.earliest_start(state, i) + self.tasks[i].p for i in waiting)

        acts = []
        for i in waiting:
            # Identical tasks are interchangeable: start them in index order
            if any(j < i and self.tasks[j] == self.tasks[i] for j in waiting):
                continue

            for v in range(self.S - self.tasks[i].s + 1):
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

    def earliest_start(self, state, i):
        """Earliest time at which task i can start, over all positions."""
        positions = range(self.S - self.tasks[i].s + 1)
        return min(self.start_time(state, i, v) for v in positions)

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
            next_start = min(self.earliest_start((now, free), j) for j in waiting)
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

        It is the largest of two bounds, each one the exact cost of a relaxed
        (easier) version of the problem:
          - alone_bound: waiting tasks do not get in each other's way;
          - shared_bound: waiting tasks can be cut into small pieces.
        Both are consistent, so their maximum is also consistent and A* graph
        search finds an optimal solution."""
        return max(self.alone_bound(node.state), self.shared_bound(node.state))

    def alone_bound(self, state):
        """Relaxation 1: each waiting task starts as early as if it were the
        only waiting task."""
        total = 0
        for i in state[2]:
            task = self.tasks[i]
            end = self.earliest_start(state, i) + task.p
            total += task.w * (end - task.a)
        return total

    def shared_bound(self, state):
        """Relaxation 2: waiting tasks share the cpus, but each one may be cut
        into p * s pieces (1 cpu during 1 time unit) placed anywhere. Arrival
        times are ignored.

        The pieces fill the free cpus time unit by time unit, taking first the
        tasks with most weight per piece. A task running without cuts from
        start to end has its average piece at end - p/2, so we estimate
        end = average piece time + p/2."""
        now, free, waiting = state[0], state[1], state[2]
        room = sum(f <= now for f in free)  # cpus still empty in time unit "now"
        total = 0

        for i in self.by_priority:
            if i not in waiting:
                continue
            task = self.tasks[i]
            pieces = task.p * task.s
            pieces_left = pieces
            sum_of_times = 0

            while pieces_left > 0:
                if room == 0:
                    # This time unit is full, go to the next one
                    now += 1
                    room = sum(f <= now for f in free)
                else:
                    used = min(room, pieces_left)
                    sum_of_times += used * (now + 0.5)  # middle of the time unit
                    pieces_left -= used
                    room -= used

            end = sum_of_times / pieces + task.p / 2
            total += task.w * (end - task.a)

        return total
