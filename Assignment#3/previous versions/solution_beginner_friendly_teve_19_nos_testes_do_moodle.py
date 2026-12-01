from collections import namedtuple

import search

Task = namedtuple('Task', 'arrival duration cores weight')
State = namedtuple('State', 'time start_times first_allowed_task')

NOT_STARTED = -1
ADVANCE_TIME = 'advance time'


class CRSproblem(search.Problem):
    def __init__(self):
        super().__init__(initial=None)

    def load(self, file):
        lines = []
        for line in file:
            words = line.split()
            if words and not words[0].startswith('#'):
                lines.append(words)

        self.total_cores = int(lines[0][0])
        number_of_tasks = int(lines[0][1])

        self.tasks = []
        arrival_times = []
        for words in lines[1:number_of_tasks + 1]:
            arrival = int(words[0])
            duration = int(words[1])
            cores = int(words[2])
            weight = int(words[3])
            self.tasks.append(Task(arrival, duration, cores, weight))
            arrival_times.append(arrival)

        nothing_started = (NOT_STARTED,) * number_of_tasks
        self.initial = State(min(arrival_times), nothing_started, 0)

    def solve(self):
        goal = search.astar_tree_search(self)
        if goal is None:
            return None

        solution = []
        for task_number, start_time in enumerate(goal.state.start_times):
            first_core = self.first_cores[task_number]
            solution.append((start_time, first_core))
        return solution

    def waiting_tasks(self, state):
        waiting = []
        for task_number, start_time in enumerate(state.start_times):
            if start_time == NOT_STARTED:
                waiting.append(task_number)
        return waiting

    def end_time(self, state, task_number):
        start_time = state.start_times[task_number]
        return start_time + self.tasks[task_number].duration

    def running_tasks(self, state):
        running = []
        for task_number, start_time in enumerate(state.start_times):
            if start_time != NOT_STARTED:
                end_time = self.end_time(state, task_number)
                if end_time > state.time:
                    cores = self.tasks[task_number].cores
                    running.append((end_time, cores))
        return sorted(running)

    def free_cores(self, running):
        free = self.total_cores
        for end_time, cores in running:
            free = free - cores
        return free

    def actions(self, state):
        waiting = self.waiting_tasks(state)
        if not waiting:
            return []

        running = self.running_tasks(state)
        possible_actions = []
        for task_number in waiting:
            if self.can_start_now(state, task_number, running):
                possible_actions.append(task_number)

        if self.can_advance_time(state, running):
            possible_actions.append(ADVANCE_TIME)
        return possible_actions

    def can_start_now(self, state, task_number, running):
        task = self.tasks[task_number]
        has_arrived = task.arrival <= state.time
        has_room = task.cores <= self.free_cores(running)
        just_arrived = task.arrival == state.time
        could_not_start_earlier = just_arrived or self.some_task_ends_now(state)
        is_in_order = task_number >= state.first_allowed_task
        twin_goes_first = self.identical_task_is_waiting_before(state, task_number)
        return (has_arrived and has_room and could_not_start_earlier
                and is_in_order and not twin_goes_first)

    def some_task_ends_now(self, state):
        for task_number, start_time in enumerate(state.start_times):
            if start_time != NOT_STARTED:
                if self.end_time(state, task_number) == state.time:
                    return True
        return False

    def identical_task_is_waiting_before(self, state, task_number):
        for other_number in self.waiting_tasks(state):
            is_before = other_number < task_number
            if is_before and self.tasks[other_number] == self.tasks[task_number]:
                return True
        return False

    def can_advance_time(self, state, running):
        next_time = self.next_time(state, running)
        if next_time is None:
            return False

        empty_time = state.time
        for end_time, cores in running:
            empty_time = max(empty_time, end_time)

        for task_number in self.waiting_tasks(state):
            task = self.tasks[task_number]
            finish_time = max(empty_time, task.arrival) + task.duration
            if finish_time <= next_time:
                return False
        return True

    def next_time(self, state, running):
        later_times = []
        for end_time, cores in running:
            later_times.append(end_time)
        for task_number in self.waiting_tasks(state):
            arrival = self.tasks[task_number].arrival
            if arrival > state.time:
                later_times.append(arrival)
        return min(later_times, default=None)

    def result(self, state, action):
        if action == ADVANCE_TIME:
            running = self.running_tasks(state)
            return State(self.next_time(state, running), state.start_times, 0)

        task_number = action
        start_times = list(state.start_times)
        start_times[task_number] = state.time
        return State(state.time, tuple(start_times), task_number + 1)

    def path_cost(self, cost, state, action, new_state):
        if action == ADVANCE_TIME:
            time_passed = new_state.time - state.time
            for task_number in self.waiting_tasks(state):
                task = self.tasks[task_number]
                if task.arrival <= state.time:
                    cost = cost + task.weight * time_passed
        else:
            task = self.tasks[action]
            cost = cost + task.weight * task.duration
        return cost

    def h(self, node):
        """The least cost still to come: each waiting task waits only until
        enough cores are free, then runs, ignoring the other waiting tasks."""
        state = node.state
        running = self.running_tasks(state)
        estimate = 0
        for task_number in self.waiting_tasks(state):
            task = self.tasks[task_number]
            waiting_already_paid_until = max(state.time, task.arrival)
            earliest_start = self.earliest_start(state, task, running)
            waiting_still_to_pay = earliest_start - waiting_already_paid_until
            estimate = estimate + task.weight * (waiting_still_to_pay + task.duration)
        return estimate

    def earliest_start(self, state, task, running):
        time = state.time
        free = self.free_cores(running)
        for end_time, cores in running:
            if free >= task.cores:
                break
            time = end_time
            free = free + cores
        return max(time, task.arrival)

    def goal_test(self, state):
        if self.waiting_tasks(state):
            return False
        self.first_cores = self.stack_tasks(state, {}, 0)
        return self.first_cores is not None

    def stack_tasks(self, state, first_cores, lowest_core):
        if len(first_cores) == len(self.tasks):
            return first_cores
        if self.not_enough_room_above(state, first_cores, lowest_core):
            return None

        choices = []
        for task_number, task in enumerate(self.tasks):
            if task_number not in first_cores:
                core = self.landing_core(state, first_cores, task_number)
                if core + task.cores > self.total_cores:
                    return None
                choices.append((core, task_number))

        for core, task_number in sorted(choices):
            if core >= lowest_core:
                new_first_cores = dict(first_cores)
                new_first_cores[task_number] = core
                solution = self.stack_tasks(state, new_first_cores, core)
                if solution is not None:
                    return solution
        return None

    def landing_core(self, state, first_cores, task_number):
        landing = 0
        for other_number in first_cores:
            if self.run_at_the_same_time(state, task_number, other_number):
                landing = max(landing, self.core_above(first_cores, other_number))
        return landing

    def core_above(self, first_cores, task_number):
        return first_cores[task_number] + self.tasks[task_number].cores

    def run_at_the_same_time(self, state, first, second):
        first_starts_in_time = state.start_times[first] < self.end_time(state, second)
        second_starts_in_time = state.start_times[second] < self.end_time(state, first)
        return first_starts_in_time and second_starts_in_time

    def not_enough_room_above(self, state, first_cores, lowest_core):
        for moment in state.start_times:
            used_up_to = lowest_core
            cores_still_needed = 0
            for task_number, start_time in enumerate(state.start_times):
                if start_time <= moment < self.end_time(state, task_number):
                    task = self.tasks[task_number]
                    if task_number in first_cores:
                        top = self.core_above(first_cores, task_number)
                        used_up_to = max(used_up_to, top)
                    else:
                        cores_still_needed = cores_still_needed + task.cores
            if used_up_to + cores_still_needed > self.total_cores:
                return True
        return False
