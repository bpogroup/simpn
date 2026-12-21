from simpn.simulator import SimProblem
from simpn.simulator import SimToken
from random import expovariate as exp, uniform
from simpn.reporters import SimpleReporter
from simpn.prototypes import BPMNStartEvent, BPMNTask, BPMNEndEvent, BPMNExclusiveSplitGateway, BPMNFlow, BPMNLane
from simpn.visualisation import Visualisation


# Instantiate a simulation problem.
model = SimProblem()

# Define queues and other 'places' in the process.
to_check_queue = BPMNFlow(model, "to check queue")
queue = BPMNFlow(model, "queue")
done = BPMNFlow(model, "done")
to_leave = BPMNFlow(model, "to leave")

# Define resources.
doctor = BPMNLane( model, "Doctor")
doctor.put("D1")

BPMNStartEvent(model, [], [to_check_queue], "start", lambda: exp(1/10))

# Check the queue length
def check_queue_length(state, patient):
    complete_queue = state.queue
    if len(complete_queue) < 4: # If it is less than 4 patients in the queue, the patient goes into the queue
        # we add the patient to the queue by actually manipulating the queue variable
        return [SimToken(patient), None]
    else: # If it is more than 4 patients in the queue, the patient leaves
        # note that this means that the queue is not changed, but we need to put it back.
        return [None, SimToken(patient)]

BPMNExclusiveSplitGateway(model, [to_check_queue], [queue, to_leave], "check_queue", check_queue_length, state_access=True)
BPMNTask(model, [queue, doctor], [done, doctor], "diagnose patient", lambda c, r: [SimToken((c, r), delay=exp(1/10))])

BPMNEndEvent(model, [done], [], "complete")
BPMNEndEvent(model, [to_leave], [], "leave")


# Run the simulation.
m = Visualisation(model)
m.show()

