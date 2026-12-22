from simpn.simulator import SimProblem
from simpn.simulator import SimToken
from random import random, expovariate as exp
from simpn.prototypes import BPMNStartEvent, BPMNTask, BPMNEndEvent, BPMNFlow, BPMNLane, BPMNExclusiveSplitGateway
from simpn.visualisation import Visualisation


# Instantiate a simulation problem.
model = SimProblem()

# Define queues and other 'places' in the process.
to_choice = BPMNFlow(model, "to choice")
queue1 = BPMNFlow(model, "queue1")
queue2 = BPMNFlow(model, "queue2")
to_done_1 = BPMNFlow(model, "to done 1")
to_done_2 = BPMNFlow(model, "to done 2")

# Define resources.
doctor_1 = BPMNLane(model, "Doctor 1")
doctor_1.put("D1")
doctor_2 = BPMNLane(model, "Doctor 2")
doctor_2.put("D2")

BPMNStartEvent(model, [], [to_choice], "start", lambda: exp(1/3))

BPMNExclusiveSplitGateway(model, [to_choice], [queue1, queue2], "choose doctor", lambda c: [SimToken(c), None] if random() < 0.5 else [None, SimToken(c)])

BPMNTask(model, [queue1, doctor_1], [to_done_1, doctor_1], "diagnose patient 1", lambda c, r: [SimToken((c, r), delay=exp(1/9))])
BPMNTask(model, [queue2, doctor_2], [to_done_2, doctor_2], "diagnose patient 2", lambda c, r: [SimToken((c, r), delay=exp(1/9))])

BPMNEndEvent(model, [to_done_1], [], "completed 1")
BPMNEndEvent(model, [to_done_2], [], "completed 2")

def switch_condition(state):
    return abs(len(state.queue1) - len(state.queue2)) >= 2

def switch_queues(state):
    if len(state.queue1) > len(state.queue2):
        # Move a token from queue1 to queue2
        token = state.queue1.pop()
        state.queue2.add(token)
    else:
        # Move a token from queue2 to queue1
        token = state.queue2.pop()
        state.queue1.add(token)
    return []

model.add_global_event(switch_queues, switch_condition, "switch queues")

# Run the simulation.
m = Visualisation(model)
m.show()

