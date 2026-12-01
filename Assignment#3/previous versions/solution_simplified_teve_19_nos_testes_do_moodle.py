from collections import namedtuple

import search

Task = namedtuple('Task', 'arrival duration cores weight')
NOT_STARTED = -1


class CRSproblem(search.Problem):
    def __init__(self):
        super().__init__(initial=None)

    def load(self, fh):
        lines = [line.split() for line in fh]
        lines = [line for line in lines if line and not line[0].startswith('#')]
        self.total_cores, task_count = map(int, lines[0][:2])
        self.tasks = [Task(*map(int, line[:4])) for line in lines[1:task_count + 1]]
        self.initial = (NOT_STARTED,) * task_count

    def waiting(self, starts):
        return [i for i, start in enumerate(starts) if start == NOT_STARTED]

    def end(self, starts, i):
        return starts[i] + self.tasks[i].duration

    def flow_cost(self, task, start):
        return task.weight * (start + task.duration - task.arrival)

    def free_cores_over_time(self, starts):
        now = max(0, *starts)
        running = sorted((self.end(starts, i), self.tasks[i].cores)
                         for i, start in enumerate(starts)
                         if start != NOT_STARTED and self.end(starts, i) > now)
        free = self.total_cores - sum(cores for _, cores in running)
        timeline = [(now, free)]
        for end, cores in running:
            free += cores
            timeline.append((end, free))
        return timeline

    def possible_starts(self, timeline, task):
        for time, free in timeline:
            if free >= task.cores:
                yield max(time, task.arrival)

    def twin_goes_first(self, starts, i):
        return any(self.tasks[j] == self.tasks[i] for j in self.waiting(starts) if j < i)

    def first_finish_on_empty_cluster(self, starts, empty_time):
        return min((max(empty_time, self.tasks[i].arrival) + self.tasks[i].duration
                    for i in self.waiting(starts)), default=0)

    def actions(self, starts):
        latest = max((start, i) for i, start in enumerate(starts))
        timeline = self.free_cores_over_time(starts)
        empty_time = timeline[-1][0]
        too_late = self.first_finish_on_empty_cluster(starts, empty_time)
        return [(i, time)
                for i in self.waiting(starts) if not self.twin_goes_first(starts, i)
                for time in set(self.possible_starts(timeline, self.tasks[i]))
                if (time, i) > latest and time < too_late]

    def result(self, starts, action):
        i, time = action
        return starts[:i] + (time,) + starts[i + 1:]

    def path_cost(self, c, state1, action, state2):
        i, time = action
        return c + self.flow_cost(self.tasks[i], time)

    def h(self, node):
        """Cost of the waiting tasks if each one started as early as the running
        tasks allow, ignoring the other waiting tasks. Never overestimates."""
        timeline = self.free_cores_over_time(node.state)
        return sum(self.flow_cost(task, next(self.possible_starts(timeline, task)))
                   for task, start in zip(self.tasks, node.state)
                   if start == NOT_STARTED)

    def overlap(self, starts, i, j):
        return starts[i] < self.end(starts, j) and starts[j] < self.end(starts, i)

    def lowest_core(self, starts, placed, i):
        return max((core + self.tasks[j].cores for j, core in placed.items()
                    if self.overlap(starts, i, j)), default=0)

    def out_of_room(self, starts, placed, floor):
        for time in starts:
            running = [i for i, start in enumerate(starts)
                       if start <= time < self.end(starts, i)]
            used = max([floor] + [placed[i] + self.tasks[i].cores
                                  for i in running if i in placed])
            needed = sum(self.tasks[i].cores for i in running if i not in placed)
            if used + needed > self.total_cores:
                return True
        return False

    def stack_tasks(self, starts, placed, floor):
        if len(placed) == len(starts):
            return placed
        if self.out_of_room(starts, placed, floor):
            return None
        options = sorted((self.lowest_core(starts, placed, i), i)
                         for i in range(len(starts)) if i not in placed)
        if any(core + self.tasks[i].cores > self.total_cores for core, i in options):
            return None
        for core, i in options:
            if core >= floor:
                solution = self.stack_tasks(starts, {**placed, i: core}, core)
                if solution:
                    return solution
        return None

    def goal_test(self, starts):
        if self.waiting(starts):
            return False
        self.placement = self.stack_tasks(starts, {}, 0)
        return self.placement is not None

    def solve(self):
        node = search.astar_tree_search(self)
        if node is None:
            return None
        return [(start, self.placement[i]) for i, start in enumerate(node.state)]
