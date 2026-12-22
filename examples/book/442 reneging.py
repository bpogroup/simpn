from simpn.simulator import SimProblem
from simpn.simulator import SimToken
from random import expovariate as exp
from simpn.prototypes import BPMNStartEvent, BPMNTask, BPMNEndEvent, BPMNFlow, BPMNLane, BPMNIntermediateEvent
from simpn.visualisation import Visualisation


# Instantiate a simulation problem.
model = SimProblem()

# Define queues and other 'places' in the process.
queue = BPMNFlow(model, "queue")
to_done = BPMNFlow(model, "to done")
to_leave = BPMNFlow(model, "to leave")
timeouts = model.add_var("timeouts")

# Define resources.
doctor = BPMNLane( model, "Doctor")
doctor.put("D1")

def arrival_behavior(id):
    return [SimToken(id), SimToken(id, delay=10)]
BPMNStartEvent(model, [], [queue, timeouts], "start", lambda: exp(1/10), behavior=arrival_behavior)

BPMNTask(model, [queue, doctor], [to_done, doctor], "diagnose patient", lambda c, r: [SimToken((c, r), delay=exp(1/10))])

BPMNIntermediateEvent(model, [queue, timeouts], [to_leave], "leave", lambda c, t: [SimToken(c)], guard=lambda c, t: c==t)

BPMNEndEvent(model, [to_done], [], "completed")
BPMNEndEvent(model, [to_leave], [], "left")


# Run the simulation.
m = Visualisation(model)
m.show()

