from random import expovariate as exp, choice
from simpn.simulator import SimProblem, SimToken
from simpn.visualisation import Visualisation
from simpn.prototypes import BPMNFlow, BPMNStartEvent, BPMNTask, BPMNEndEvent, BPMNLane, BPMNExclusiveSplitGateway, BPMNExclusiveJoinGateway, DataStore


model = SimProblem()

doctor = BPMNLane(model, "Doctor")
doctor.put("D1")
specialist = BPMNLane(model, "Specialist")
specialist.put("S1")

doctor_data = DataStore(model, "doctor data", str)
doctor_data.update_data("D1", "Dr. Smith")

patient_data = DataStore(model, "patient data", complaint=str, diagnosis=str)

wait_diagnosis = BPMNFlow(model, "wait diagnosis")
wait_choice = BPMNFlow(model, "wait choice")
wait_general = BPMNFlow(model, "wait general")
wait_specialist = BPMNFlow(model, "wait specialist")
join_choice_1 = BPMNFlow(model, "merge choice 1")
join_choice_2 = BPMNFlow(model, "merge choice 2")
wait_end = BPMNFlow(model, "wait end")

def generate_patient(id):
    complaints = ["stomach ache", "fever"]
    complaint = choice(complaints)
    patient_data.update_data(id, complaint=complaint, diagnosis="")
    return [SimToken(id)]

def diagnose_patient(id, doctor_id):
    complaint = patient_data.read_data(id).complaint
    if complaint == "stomach ache":
        diagnosis = "general"
    elif complaint == "fever":
        diagnosis = "specialist"
    patient_data.update_data(id, diagnosis=diagnosis)
    return [SimToken((id, doctor_id), delay=exp(1/9))]

def choose_treatment(id):
    diagnosis = patient_data.read_data(id).diagnosis
    if diagnosis == "general":
        return [SimToken(id), None]
    elif diagnosis == "specialist":
        return [None, SimToken((id))]

BPMNStartEvent(model, [], [wait_diagnosis], "patient arrives", lambda: exp(1/10), behavior=generate_patient)
BPMNTask(model, [wait_diagnosis, doctor], [wait_choice, doctor], 
         "diagnose patient", diagnose_patient)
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