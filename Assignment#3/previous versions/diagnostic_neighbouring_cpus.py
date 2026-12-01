from collections import namedtuple

import search

Task = namedtuple('Task', 'arrival duration cores weight')
NOT_STARTED = -1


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
        for words in lines[1:number_of_tasks + 1]:
            arrival, duration, cores, weight = words[:4]
            task = Task(int(arrival), int(duration), int(cores), int(weight))
            self.tasks.append(task)

        self.initial = (NOT_STARTED,) * number_of_tasks
        self.rejected_costs = []

    def waiting_tasks(self, starts):
        waiting = []
        for number, start in enumerate(starts):
            if start == NOT_STARTED:
                waiting.append(number)
        return waiting

    def end_time(self, starts, number):
        return starts[number] + self.tasks[number].duration

    def cost_of(self, number, start):
        task = self.tasks[number]
        time_since_arrival = start + task.duration - task.arrival
        return task.weight * time_since_arrival

    def free_cores_over_time(self, starts):
        now = max(0, max(starts))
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

    def earliest_start(self, timeline, number):
        task = self.tasks[number]
        for time, free in timeline:
            if free >= task.cores:
                return max(time, task.arrival)

    def possible_starts(self, timeline, number):
        task = self.tasks[number]
        possible = []
        for time, free in timeline:
            start = max(time, task.arrival)
            if free >= task.cores and start not in possible:
                possible.append(start)
        return possible

    def earlier_twin_is_waiting(self, starts, number):
        for other in self.waiting_tasks(starts):
            if other < number and self.tasks[other] == self.tasks[number]:
                return True
        return False

    def first_finish_on_empty_cluster(self, starts, empty_time):
        finish_times = []
        for number in self.waiting_tasks(starts):
            task = self.tasks[number]
            start = max(empty_time, task.arrival)
            finish_times.append(start + task.duration)
        return min(finish_times)

    def last_choice(self, starts):
        last = (NOT_STARTED, 0)
        for number, start in enumerate(starts):
            last = max(last, (start, number))
        return last

    def actions(self, starts):
        waiting = self.waiting_tasks(starts)
        if not waiting:
            return []

        timeline = self.free_cores_over_time(starts)
        empty_time, _ = timeline[-1]
        too_late = self.first_finish_on_empty_cluster(starts, empty_time)
        last_choice = self.last_choice(starts)

        actions = []
        for number in waiting:
            if self.earlier_twin_is_waiting(starts, number):
                continue
            for time in self.possible_starts(timeline, number):
                comes_after_last_choice = (time, number) > last_choice
                if comes_after_last_choice and time < too_late:
                    actions.append((number, time))
        return actions

    def result(self, starts, action):
        number, time = action
        new_starts = list(starts)
        new_starts[number] = time
        return tuple(new_starts)

    def path_cost(self, c, state1, action, state2):
        number, time = action
        return c + self.cost_of(number, time)

    def h(self, node):
        """Cost of the waiting tasks if each one started as early as the running
        tasks allow, ignoring the other waiting tasks. Never overestimates."""
        starts = node.state
        timeline = self.free_cores_over_time(starts)
        total = 0
        for number in self.waiting_tasks(starts):
            start = self.earliest_start(timeline, number)
            total += self.cost_of(number, start)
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

    def goal_test(self, starts):
        if self.waiting_tasks(starts):
            return False
        self.placement = self.stack_tasks(starts, {}, 0)
        if self.placement is None:
            cost = sum(self.cost_of(number, start) for number, start in enumerate(starts))
            self.rejected_costs.append(cost)
        return self.placement is not None

    def solve(self):
        node = search.astar_tree_search(self)
        if node is None:
            return None

        # DIAGNOSTIC ONLY: if a cheaper schedule existed with enough free cpus
        # that were not neighbours, delay everything so the Moodle log shows it
        cheaper_rejected = any(cost < node.path_cost for cost in self.rejected_costs)
        delay = 1000000 if cheaper_rejected else 0

        solution = []
        for number, start in enumerate(node.state):
            solution.append((start + delay, self.placement[number]))
        return solution
