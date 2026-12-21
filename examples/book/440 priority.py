from random import expovariate as exp, choice
from simpn.simulator import SimProblem, SimToken
from simpn.visualisation import Visualisation
from simpn.prototypes import BPMNFlow, BPMNStartEvent, BPMNTask, BPMNEndEvent, BPMNLane, DataStore


model = SimProblem()

doctor = BPMNLane(model, "Doctor")
doctor.put("D1")

patient_data = DataStore(model, "patient data", triage_level=int)

# def prio(patient):
#     return patient.time # Use the arrival time of the patient as priority (lower is higher priority)

# def prio(patient):
#     return patient.value[1]  # Use the expected time as priority (lower is higher priority)
def prio(patient):
    return patient_data.read_data(patient.value[0]).triage_level  # Use the triage level as priority (lower is higher priority)

wait_diagnosis = BPMNFlow(model, "wait diagnosis", prio)
wait_end = BPMNFlow(model, "wait end")

def generate_patient(id):
    level = choice([1, 2, 3])
    patient_data.update_data(id, triage_level=level)
    expected_time = {1: 5, 2: 10, 3: 15}[level]
    return [SimToken((id, expected_time))]

def diagnose_patient(patient, doctor_id):
    return [SimToken((patient, doctor_id), delay=exp(1/9))]

BPMNStartEvent(model, [], [wait_diagnosis], "patient arrives", lambda: exp(1/10), behavior=generate_patient)
BPMNTask(model, [wait_diagnosis, doctor], [wait_end, doctor], "diagnose patient", behavior=diagnose_patient)
BPMNEndEvent(model, [wait_end], [], name="patient left")

visualisation = Visualisation(model)
visualisation.show()