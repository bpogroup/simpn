from random import expovariate as exp, uniform
from simpn.simulator import SimProblem, SimToken
from simpn.visualisation import Visualisation
from simpn.prototypes import BPMNFlow, BPMNStartEvent, BPMNTask, BPMNEndEvent, BPMNLane, BPMNEventBasedGateway, BPMNIntermediateEvent, BPMNExclusiveJoinGateway


model = SimProblem()

er_staff = BPMNLane(model, "ER Staff")
er_staff.put("E1")

wait_triage = BPMNFlow(model, "wait triage")
wait_gateway = BPMNFlow(model, "wait gateway")
choose_consult = BPMNFlow(model, "choose consult")
choose_alternative = BPMNFlow(model, "choose alternative")
wait_treatment = BPMNFlow(model, "wait treatment")
wait_attending = BPMNFlow(model, "wait attending")
wait_end_1 = BPMNFlow(model, "wait end 1")
wait_end_2 = BPMNFlow(model, "wait end 2")

BPMNStartEvent(model, [], [wait_triage], "patient arrives", lambda: exp(1/10))
BPMNTask(model, [wait_triage, er_staff], [wait_gateway, er_staff], 
         "do triage", lambda p, r: [SimToken((p, r), delay=exp(1/9))])

def choose(p):
  waiting_time = exp(1/30)
  max_waiting_time = 45
  if waiting_time < max_waiting_time:
    return [SimToken(p, delay=waiting_time), None]
  else:
    return [None, SimToken(p, delay=max_waiting_time)]

BPMNEventBasedGateway(model, [wait_gateway], [choose_consult, choose_alternative], "choose", choose)
BPMNIntermediateEvent(model, [choose_consult], [wait_treatment], "wait for consult", lambda p: [SimToken(p)])
BPMNIntermediateEvent(model, [choose_alternative], [wait_attending], "after 45 min.", lambda p: [SimToken(p)])

BPMNTask(model, [wait_treatment, er_staff], [wait_end_1, er_staff], 
         "treatment", lambda p, r: [SimToken((p, r), delay=exp(1/9))])
BPMNTask(model, [wait_attending, er_staff], [wait_end_2, er_staff], 
         "get attending physician", lambda p, r: [SimToken((p, r), delay=exp(1/9))])

BPMNEndEvent(model, [wait_end_1], [], name="patient left 1")
BPMNEndEvent(model, [wait_end_2], [], name="patient left 2")

visualisation = Visualisation(model)
visualisation.show()