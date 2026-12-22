"""Save the hospital to a JSON file and rebuild it from that file."""

import json
import os

from hospital import Hospital
from models import Patient, QueueEntry, Visit

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "hospital.json")


def save(hospital, path=DATA_FILE):
    data = {
        "next_patient_id": hospital.next_patient_id,
        "next_arrival": hospital.next_arrival,
        "patients": [_patient_to_dict(patient) for patient in hospital.patients],
        "waiting": [vars(entry) for entry in hospital.waiting],
    }
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # Write a temporary file first, so a crash cannot leave half a data file.
    temporary = path + ".tmp"
    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
    os.replace(temporary, path)


def load(path=DATA_FILE):
    """Insert every saved record again, which rebuilds all three structures."""
    with open(path, encoding="utf-8") as file:
        data = json.load(file)

    hospital = Hospital()
    for record in data["patients"]:
        visits = record.pop("history")
        next_visit_number = record.pop("next_visit_number")
        patient = Patient(**record)
        patient.next_visit_number = next_visit_number
        for visit in visits:
            patient.history.append(Visit(**visit))
        hospital.patients.insert(patient.patient_id, patient)
    for record in data["waiting"]:
        hospital.waiting.insert(QueueEntry(**record))
    hospital.next_patient_id = data["next_patient_id"]
    hospital.next_arrival = data["next_arrival"]
    return hospital


def _patient_to_dict(patient):
    record = dict(vars(patient))
    record["history"] = [vars(visit) for visit in patient.history]
    return record
