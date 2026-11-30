from random import expovariate as exp
from simpn.simulator import SimProblem, SimToken
from simpn.visualisation import Visualisation
from simpn.prototypes import BPMNFlow, BPMNStartEvent, BPMNTask, BPMNEndEvent, BPMNLane


model = SimProblem()

lab_staff = BPMNLane(model, "Lab Staff")
lab_staff.put("L1")
lab_staff.put("L2")

doctor = BPMNLane(model, "Doctor")
doctor.put("D1")

wait_bloodwork = BPMNFlow(model, "wait bloodwork")
wait_diagnosis = BPMNFlow(model, "wait diagnosis")
wait_end = BPMNFlow(model, "wait end")

BPMNStartEvent(model, [], [wait_bloodwork], "patient arrives", lambda: exp(1/10))
BPMNTask(model, [wait_bloodwork, lab_staff], [wait_diagnosis, lab_staff], "do bloodwork", lambda p, r: [SimToken((p, r), delay=exp(1/9))])
BPMNTask(model, [wait_diagnosis, doctor], [wait_end, doctor], "diagnose patient", lambda p, r: [SimToken((p, r), delay=exp(1/9))])
BPMNEndEvent(model, [wait_end], [], name="patient left")

visualisation = Visualisation(model)
visualisation.show()