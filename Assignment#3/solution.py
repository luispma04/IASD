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

        self.S = None    # Total number of CPU cores in the cluster
        self.N = None    # Total number of tasks to schedule
        self.tasks = []  # List of Task objects

    def load(self, fh):
        """loads a CRS problem from the file object fh.
        You may initialize self.initial here."""
        # Reset attributes in case load is called multiple times on the same object
        self.S = None
        self.N = None
        self.tasks = []

        for line in fh:
            line = line.strip()
            # Skip empty lines or comment lines starting with '#'
            if not line or line.startswith('#'):
                continue

            data = line.split()

            # The first data line contains S (number of CPUs) and N (number of tasks)
            if self.S is None:
                self.S = int(data[0])
                self.N = int(data[1])
            else:
                # Following lines define each task: arrival, duration, cpus, weight
                a, p, s, w = map(int, data[:4])
                self.tasks.append(Task(a, p, s, w))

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

            last_core = self.S - self.tasks[i].s
            # An upside down schedule has the same cost, so the very first
            # task only needs to be tried on the lower half of the cluster
            if state == self.initial:
                last_core = last_core // 2

            for v in range(last_core + 1):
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
        now, free = state[0], state[1]
        task = self.tasks[i]
        return max(now, task.a, max(free[v:v + task.s]))

    def earliest_start(self, state, i):
        """Earliest time at which task i can start, over all positions."""
        positions = range(self.S - self.tasks[i].s + 1)
        return min(self.start_time(state, i, v) for v in positions)

    def result(self, state, action):
        """Returns the state that results from executing the given action in the given state."""
        i, v = action
        task = self.tasks[i]
        start = self.start_time(state, i, v)

        # 1. The cpus used by the task are busy until it ends
        free = list(state[1])
        free[v:v + task.s] = [start + task.p] * task.s

        # 2. The task is no longer waiting
        waiting = tuple(j for j in state[2] if j != i)

        now = start
        last = i

        # 3. If no waiting task can start now, move the time forward
        if waiting:
            new_state = (now, free, waiting, last)
            next_start = min(self.earliest_start(new_state, j) for j in waiting)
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
        for step in node.path()[1:]:
            task_id, first_core = step.action
            start_time = self.start_time(step.parent.state, task_id, first_core)
            solution[task_id] = (start_time, first_core)

        return solution

    def h(self, node):
        """Returns the heuristic value for node: a lower bound on the cost of
        the tasks that are still waiting.

        A task is "wide" if it needs more than half of the cpus, so two wide
        tasks can never run at the same time. The waiting tasks are split in:
          - narrow tasks: each one is assumed to start as early as if no other
            task was waiting;
          - wide tasks: the largest of that same estimate and the cost of
            running them one after another (a queue).
        Both estimates are exact costs of an easier (relaxed) problem, so h
        never overestimates. It is also consistent, so A* graph search finds
        an optimal solution."""
        state = node.state
        waiting = state[2]
        wide = [i for i in waiting if 2 * self.tasks[i].s > self.S]
        narrow = [i for i in waiting if i not in wide]

        wide_cost = max(self.alone_cost(state, wide), self.queue_cost(state, wide))
        return self.alone_cost(state, narrow) + wide_cost

    def alone_cost(self, state, group):
        """Cost of the group if each task could start as early as if it was the
        only waiting task."""
        total = 0
        for i in group:
            task = self.tasks[i]
            end = self.earliest_start(state, i) + task.p
            total += task.w * (end - task.a)
        return total

    def queue_cost(self, state, wide):
        """Cost of the wide tasks if they run one after another, ignoring their
        arrival times. The cheapest order is the highest weight / duration
        first (Smith's rule)."""
        if not wide:
            return 0

        order = sorted(wide, key=lambda i: self.tasks[i].w / self.tasks[i].p, reverse=True)
        time = min(self.earliest_start(state, i) for i in wide)
        total = 0
        for i in order:
            task = self.tasks[i]
            time += task.p
            total += task.w * (time - task.a)
        return total
