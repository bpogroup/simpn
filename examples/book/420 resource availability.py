from simpn.simulator import SimProblem, SimToken
from simpn.reporters import SimpleReporter
import simpn.prototypes as prototype
from random import expovariate as exp
from simpn.simulator import SimProblem, SimToken
from simpn.visualisation import Visualisation
from simpn.prototypes import BPMNFlow, BPMNStartEvent, BPMNTask, BPMNEndEvent, BPMNLane


model = SimProblem()

doctor = BPMNLane(model, "Doctor")
doctor.put("D1")
next_break_scheduled = model.add_var("next_break_scheduled") # the variable that contains the time at which the doctor is next scheduled to take a break
next_break_scheduled.put(("D1", 20, 10), 20) # the doctor is scheduled to take a break every 20 time units for 10 time units

wait_diagnosis = BPMNFlow(model, "wait diagnosis")
wait_end = BPMNFlow(model, "wait end")

BPMNStartEvent(model, [], [wait_diagnosis], "patient arrives", lambda: 10)
BPMNTask(model, [wait_diagnosis, doctor], [wait_end, doctor], "diagnose patient", lambda p, r: [SimToken((p, r), delay=9)])
BPMNEndEvent(model, [wait_end], [], name="patient left")

model.add_event([doctor, next_break_scheduled], [doctor, next_break_scheduled], 
    lambda r, b: [SimToken(r, delay=b[2]), SimToken(b, delay=b[1])], 
    "doctor takes break",
    guard = lambda r, b: r == b[0])

# Run the simulation.
visualisation = Visualisation(model)
visualisation.show()