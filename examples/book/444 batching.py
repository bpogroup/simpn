from random import expovariate as exp
from simpn.simulator import SimProblem, SimToken
from simpn.visualisation import Visualisation
from simpn.prototypes import BPMNFlow, BPMNStartEvent, BPMNTask, BPMNEndEvent, BPMNLane


model = SimProblem()

doctor = BPMNLane(model, "Doctor")
doctor.put("D1")

batch_size = 5
batch = model.add_var("batch")

wait_diagnosis = BPMNFlow(model, "wait diagnosis")
wait_end = BPMNFlow(model, "wait end")

def create_batch(id):
    return [SimToken((id, batch_size))]
BPMNStartEvent(model, [], [batch], "patients arrive", lambda: exp(1/50), behavior=create_batch)

def create_batch_element(batch):
    id, size = batch
    element_id = id + "_e_" + str(batch_size - size + 1)
    if size > 1:
        return [SimToken((id, size-1)), SimToken(element_id)]
    else:
        return [None, SimToken(element_id)]
model.add_event([batch], [batch, wait_diagnosis], create_batch_element, "create batch element")

BPMNTask(model, [wait_diagnosis, doctor], [wait_end, doctor], "diagnose patient", lambda p, r: [SimToken((p, r), delay=exp(1/9))])
BPMNEndEvent(model, [wait_end], [], name="patient left")

visualisation = Visualisation(model)
visualisation.show()