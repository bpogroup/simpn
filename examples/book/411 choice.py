from random import expovariate as exp, uniform
from simpn.simulator import SimProblem, SimToken
from simpn.visualisation import Visualisation
from simpn.prototypes import BPMNFlow, BPMNStartEvent, BPMNTask, BPMNEndEvent, BPMNLane, BPMNExclusiveSplitGateway, BPMNExclusiveJoinGateway


model = SimProblem()

doctor = BPMNLane(model, "Doctor")
doctor.put("D1")
specialist = BPMNLane(model, "Specialist")
specialist.put("S1")

wait_diagnosis = BPMNFlow(model, "wait diagnosis")
wait_choice = BPMNFlow(model, "wait choice")
wait_general = BPMNFlow(model, "wait general")
wait_specialist = BPMNFlow(model, "wait specialist")
join_choice_1 = BPMNFlow(model, "merge choice 1")
join_choice_2 = BPMNFlow(model, "merge choice 2")
wait_end = BPMNFlow(model, "wait end")

def choose_treatment(p):
    percentage = uniform(1, 100)
    if percentage <= 75:
        return [SimToken(p), None]
    else:
        return [None, SimToken(p)]

BPMNStartEvent(model, [], [wait_diagnosis], "patient arrives", lambda: exp(1/10))
BPMNTask(model, [wait_diagnosis, doctor], [wait_choice, doctor], 
         "diagnose patient", lambda p, r: [SimToken((p, r), delay=exp(1/9))])
BPMNExclusiveSplitGateway(model, [wait_choice], [wait_general, wait_specialist], 
                          "choose treatment", choose_treatment)
BPMNTask(model, [wait_general, doctor], [join_choice_1, doctor], 
         "general treatment", lambda p, r: [SimToken((p, r), delay=exp(1/9))])
BPMNTask(model, [wait_specialist, specialist], [join_choice_2, specialist], 
         "specialist treatment", lambda p, r: [SimToken((p, r), delay=exp(1/9))])
BPMNExclusiveJoinGateway(model, [join_choice_1, join_choice_2], [wait_end], "join treatment")
BPMNEndEvent(model, [wait_end], [], name="patient left")

visualisation = Visualisation(model)
visualisation.show()