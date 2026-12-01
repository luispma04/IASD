from collections import namedtuple

import search

Task = namedtuple('Task', 'arrival duration cores weight')
NOT_STARTED = -1
ADVANCE_TIME = 'advance time'


class CRSproblem(search.Problem):
    def __init__(self):
        super().__init__(initial=None)

    def load(self, fh):
        lines = []
        for line in fh:
            words = line.split()
            if words and not words[0].startswith('#'):
                lines.append(words)

        self.total_cores = int(lines[0][0])
        number_of_tasks = int(lines[0][1])

        self.tasks = []
        self.base_cost = 0
        arrivals = []
        for words in lines[1:number_of_tasks + 1]:
            arrival, duration, cores, weight = words[:4]
            task = Task(int(arrival), int(duration), int(cores), int(weight))
            self.tasks.append(task)
            self.base_cost += task.weight * task.duration
            arrivals.append(task.arrival)

        starts = (NOT_STARTED,) * number_of_tasks
        first_allowed_task = 0
        self.initial = (min(arrivals), starts, first_allowed_task)

    def waiting_tasks(self, starts):
        waiting = []
        for number, start in enumerate(starts):
            if start == NOT_STARTED:
                waiting.append(number)
        return waiting

    def end_time(self, starts, number):
        return starts[number] + self.tasks[number].duration

    def free_cores_over_time(self, state):
        now, starts, _ = state
        free = self.total_cores
        releases = []
        for number, start in enumerate(starts):
            if start != NOT_STARTED and self.end_time(starts, number) > now:
                cores = self.tasks[number].cores
                free -= cores
                releases.append((self.end_time(starts, number), cores))

        timeline = [(now, free)]
        for time, cores in sorted(releases):
            free += cores
            timeline.append((time, free))
        return timeline

    def next_time(self, state):
        now, starts, _ = state
        coming = []
        for number, start in enumerate(starts):
            if start == NOT_STARTED:
                time = self.tasks[number].arrival
            else:
                time = self.end_time(starts, number)
            if time > now:
                coming.append(time)
        return min(coming, default=None)

    def a_task_ends_at(self, starts, time):
        for number, start in enumerate(starts):
            if start != NOT_STARTED and self.end_time(starts, number) == time:
                return True
        return False

    def earlier_twin_is_waiting(self, starts, number):
        for other in self.waiting_tasks(starts):
            if other < number and self.tasks[other] == self.tasks[number]:
                return True
        return False

    def can_start_now(self, state, number, free_cores, a_task_just_ended):
        now, starts, first_allowed_task = state
        task = self.tasks[number]
        if number < first_allowed_task or task.cores > free_cores:
            return False

        arrives_now = task.arrival == now
        was_waiting_for_room = a_task_just_ended and task.arrival < now
        if not (arrives_now or was_waiting_for_room):
            return False

        return not self.earlier_twin_is_waiting(starts, number)

    def first_finish_on_empty_cluster(self, starts, empty_time):
        finish_times = []
        for number in self.waiting_tasks(starts):
            task = self.tasks[number]
            start = max(empty_time, task.arrival)
            finish_times.append(start + task.duration)
        return min(finish_times)

    def actions(self, state):
        now, starts, _ = state
        waiting = self.waiting_tasks(starts)
        if not waiting:
            return []

        timeline = self.free_cores_over_time(state)
        _, free_now = timeline[0]
        a_task_just_ended = self.a_task_ends_at(starts, now)

        actions = []
        for number in waiting:
            if self.can_start_now(state, number, free_now, a_task_just_ended):
                actions.append(number)

        next_time = self.next_time(state)
        if next_time is not None:
            empty_time, _ = timeline[-1]
            too_late = self.first_finish_on_empty_cluster(starts, empty_time)
            if next_time < too_late:
                actions.append(ADVANCE_TIME)
        return actions

    def result(self, state, action):
        now, starts, _ = state
        if action == ADVANCE_TIME:
            return (self.next_time(state), starts, 0)

        new_starts = list(starts)
        new_starts[action] = now
        return (now, tuple(new_starts), action + 1)

    def path_cost(self, c, state1, action, state2):
        now, starts, _ = state1
        if state1 == self.initial:
            c += self.base_cost

        if action == ADVANCE_TIME:
            time_passed = state2[0] - now
            for number in self.waiting_tasks(starts):
                task = self.tasks[number]
                if task.arrival <= now:
                    c += task.weight * time_passed
        return c

    def earliest_start(self, timeline, number):
        task = self.tasks[number]
        for time, free in timeline:
            if free >= task.cores:
                return max(time, task.arrival)

    def h(self, node):
        """Waiting cost still to come if each waiting task started as early as
        the running tasks allow, ignoring the other waiting tasks. Never
        overestimates."""
        now, starts, _ = node.state
        timeline = self.free_cores_over_time(node.state)
        total = 0
        for number in self.waiting_tasks(starts):
            task = self.tasks[number]
            waits_from = max(now, task.arrival)
            waits_until = self.earliest_start(timeline, number)
            total += task.weight * (waits_until - waits_from)
        return total

    def overlap(self, starts, first, second):
        return (starts[first] < self.end_time(starts, second)
                and starts[second] < self.end_time(starts, first))

    def lowest_core(self, starts, placed, number):
        lowest = 0
        for other, core in placed.items():
            if self.overlap(starts, number, other):
                top_of_other = core + self.tasks[other].cores
                lowest = max(lowest, top_of_other)
        return lowest

    def out_of_room(self, starts, placed, floor):
        for time in starts:
            height = floor
            needed = 0
            for number, start in enumerate(starts):
                if start <= time < self.end_time(starts, number):
                    if number in placed:
                        top = placed[number] + self.tasks[number].cores
                        height = max(height, top)
                    else:
                        needed += self.tasks[number].cores
            if height + needed > self.total_cores:
                return True
        return False

    def stack_tasks(self, starts, placed, floor):
        if len(placed) == len(starts):
            return placed
        if self.out_of_room(starts, placed, floor):
            return None

        options = []
        for number, task in enumerate(self.tasks):
            if number not in placed:
                core = self.lowest_core(starts, placed, number)
                if core + task.cores > self.total_cores:
                    return None
                options.append((core, number))

        for core, number in sorted(options):
            if core >= floor:
                new_placed = dict(placed)
                new_placed[number] = core
                solution = self.stack_tasks(starts, new_placed, core)
                if solution:
                    return solution
        return None

    def goal_test(self, state):
        starts = state[1]
        if self.waiting_tasks(starts):
            return False
        self.placement = self.stack_tasks(starts, {}, 0)
        return self.placement is not None

    def solve(self):
        node = search.astar_tree_search(self)
        if node is None:
            return None

        starts = node.state[1]
        solution = []
        for number, start in enumerate(starts):
            solution.append((start, self.placement[number]))
        return solution
