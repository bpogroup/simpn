from simpn.simulator import SimProblem
from simpn.simulator import SimToken
from random import expovariate as exp
from simpn.prototypes import BPMNStartEvent, BPMNTask, BPMNEndEvent, BPMNFlow, BPMNLane, BPMNIntermediateEvent
from simpn.visualisation import Visualisation


# Instantiate a simulation problem.
model = SimProblem()

# Define queues and other 'places' in the process.
queue = BPMNFlow(model, "queue")
waiting_triage = BPMNFlow(model, "waiting triage")
to_done = BPMNFlow(model, "to done")
to_leave = BPMNFlow(model, "to leave")
timeouts = model.add_var("timeouts")

# Define resources.
er_staff = BPMNLane( model, "ER staff")
er_staff.put("R1")

BPMNStartEvent(model, [], [waiting_triage], "start", lambda: exp(1/10))

BPMNTask(model, [waiting_triage, er_staff], [queue, er_staff, timeouts], 
         "do triage", 
         lambda c, r: [SimToken((c, r), delay=exp(1/9))],
         outgoing_behavior = lambda t: [SimToken(t[0]), SimToken(t[1]), SimToken(t[0], delay=10)]
         )

BPMNTask(model, [queue, er_staff], [to_done, er_staff], "diagnose patient", lambda c, r: [SimToken((c, r), delay=exp(1/9))])

BPMNIntermediateEvent(model, [queue, timeouts], [to_leave], "leave", lambda c, t: [SimToken(c)], guard=lambda c, t: c==t)

BPMNEndEvent(model, [to_done], [], "completed")
BPMNEndEvent(model, [to_leave], [], "left")


# Run the simulation.
m = Visualisation(model)
m.show()

