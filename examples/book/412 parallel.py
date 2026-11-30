from random import expovariate as exp, uniform
from simpn.simulator import SimProblem, SimToken
from simpn.visualisation import Visualisation
from simpn.prototypes import BPMNFlow, BPMNStartEvent, BPMNTask, BPMNEndEvent, BPMNLane, BPMNParallelSplitGateway, BPMNParallelJoinGateway


model = SimProblem()

doctor = BPMNLane(model, "Doctor")
doctor.put("D1")
pharmacist = BPMNLane(model, "Pharmacist")
pharmacist.put("P1")

wait_diagnosis = BPMNFlow(model, "wait diagnosis")
wait_parallel = BPMNFlow(model, "wait parallel")
wait_general = BPMNFlow(model, "wait general")
wait_medication = BPMNFlow(model, "wait medication")
join_parallel_1 = BPMNFlow(model, "join parallel 1")
join_parallel_2 = BPMNFlow(model, "join parallel 2")
wait_end = BPMNFlow(model, "wait end")

BPMNStartEvent(model, [], [wait_diagnosis], "patient arrives", lambda: exp(1/10))
BPMNTask(model, [wait_diagnosis, doctor], [wait_parallel, doctor], 
         "diagnose patient", lambda p, r: [SimToken((p, r), delay=exp(1/9))])
# BPMNParallelSplitGateway(model, [wait_parallel], [wait_general, wait_medication], "split treatment")
model.add_event([wait_parallel], [wait_general, wait_medication], lambda p: [SimToken(p), SimToken(p)], "split treatment")
BPMNTask(model, [wait_general, doctor], [join_parallel_1, doctor], 
         "general treatment", lambda p, r: [SimToken((p, r), delay=exp(1/9))])
BPMNTask(model, [wait_medication, pharmacist], [join_parallel_2, pharmacist], 
         "medication", lambda p, r: [SimToken((p, r), delay=exp(1/9))])
# BPMNParallelJoinGateway(model, [join_parallel_1, join_parallel_2], [wait_end], "join treatment")
model.add_event([join_parallel_1, join_parallel_2], [wait_end], lambda p1, p2: [SimToken(p1)], "join treatment", guard=lambda p1, p2: p1 == p2)
BPMNEndEvent(model, [wait_end], [], name="patient left")

visualisation = Visualisation(model)
visualisation.show()