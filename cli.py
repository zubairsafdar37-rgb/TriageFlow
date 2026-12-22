"""Console version of TriageFlow. It uses the same Hospital class as the GUI."""

import storage
from hospital import HospitalError
from models import BLOOD_GROUPS, GENDERS, LEVELS


def ask_number(prompt):
    try:
        return int(input(prompt))
    except ValueError:
        raise HospitalError("Please enter a whole number.") from None


def ask_patient_details():
    return (input("Name: "),
            input("Age: "),
            input(f"Gender ({'/'.join(GENDERS)}): ").strip().capitalize(),
            input("Phone: "),
            input(f"Blood group ({', '.join(BLOOD_GROUPS)}): ").strip() or "Unknown")


def ask_visit_details():
    return input("Doctor: "), input("Diagnosis: "), input("Treatment: ")


def ask_level():
    for level, name in LEVELS.items():
        print(f"  {level} = {name}")
    return ask_number("Level: ")


def print_patient(patient):
    print(f"  {patient.patient_id}  {patient.name}, {patient.age}, {patient.gender}, "
          f"{patient.phone}, {patient.blood_group}, {len(patient.history)} visit(s)")


# ----- one function for each menu option -----

def register(hospital):
    print_patient(hospital.register_patient(*ask_patient_details()))


def search(hospital):
    text = input("Patient ID or part of a name: ").strip()
    if text.isdigit():
        print_patient(hospital.find_by_id(int(text)))
        return
    results = hospital.find_by_name(text)
    for patient in results:
        print_patient(patient)
    if not results:
        print("  No matching patient.")


def update(hospital):
    patient_id = ask_number("Patient ID: ")
    print_patient(hospital.get_patient(patient_id))
    print_patient(hospital.update_patient(patient_id, *ask_patient_details()))


def delete(hospital):
    patient = hospital.get_patient(ask_number("Patient ID: "))
    print_patient(patient)
    if input("Delete this patient and their history? (y/n): ").strip().lower() == "y":
        hospital.delete_patient(patient.patient_id)
    else:
        hospital.trace = ["Nothing was deleted."]


def list_patients(hospital):
    for patient in hospital.patients:
        print_patient(patient)
    hospital.trace = ["TREE  in-order traversal gives the patients sorted by ID"]


def add_to_queue(hospital):
    patient_id = ask_number("Patient ID: ")
    hospital.add_to_queue(patient_id, ask_level(), input("Reason: "))


def change_level(hospital):
    hospital.change_level(ask_number("Patient ID: "), ask_level())


def leave_queue(hospital):
    hospital.leave_queue(ask_number("Patient ID: "))


def treat_next(hospital):
    patient = hospital.next_in_queue()
    if patient is None:
        raise HospitalError("The waiting queue is empty.")
    print_patient(patient)
    hospital.treat_next(*ask_visit_details())


def show_queue(hospital):
    for position, entry in enumerate(hospital.waiting.in_order(), start=1):
        patient = hospital.get_patient(entry.patient_id)
        print(f"  {position}. {patient.name} ({entry.patient_id}) - "
              f"{LEVELS[entry.level]}: {entry.reason}")
    hospital.trace = ["HEAP  extract_min repeated on a copy gives the sorted order"]


def show_history(hospital):
    patient = hospital.get_patient(ask_number("Patient ID: "))
    for visit in patient.history:
        print(f"  Visit {visit.number}, {visit.date}, {visit.doctor}: "
              f"{visit.diagnosis} / {visit.treatment}")
    hospital.trace = [f"LIST  walked {len(patient.history)} node(s) from head to tail"]


def add_visit(hospital):
    hospital.add_visit(ask_number("Patient ID: "), *ask_visit_details())


def update_visit(hospital):
    hospital.update_visit(ask_number("Patient ID: "), ask_number("Visit number: "),
                          *ask_visit_details())


def delete_visit(hospital):
    hospital.delete_visit(ask_number("Patient ID: "), ask_number("Visit number: "))


def show_structures(hospital):
    print("\nAVL TREE (root at the left edge, larger IDs higher up)")
    print_tree(hospital.patients.root)
    print("\nHEAP ARRAY  index:ID(level)")
    print("  " + "  ".join(f"{i}:{entry.patient_id}(L{entry.level})"
                           for i, entry in enumerate(hospital.waiting)))
    print("\nLINKED LISTS")
    for patient in hospital.patients:
        nodes = "".join(f"[{visit.number}: {visit.diagnosis}] -> " for visit in patient.history)
        print(f"  {patient.patient_id}: {nodes}None")
    hospital.trace = []


def print_tree(node, depth=0):
    if node is not None:
        print_tree(node.right, depth + 1)
        print("  " + "        " * depth + str(node.key))
        print_tree(node.left, depth + 1)


MENU = [
    ("Register patient", register),
    ("Search patient", search),
    ("Update patient", update),
    ("Delete patient", delete),
    ("List all patients", list_patients),
    ("Add patient to waiting queue", add_to_queue),
    ("Change priority level", change_level),
    ("Remove patient from queue", leave_queue),
    ("Treat next patient", treat_next),
    ("Show waiting queue", show_queue),
    ("Show medical history", show_history),
    ("Add visit", add_visit),
    ("Update visit", update_visit),
    ("Delete visit", delete_visit),
    ("Show the data structures", show_structures),
]


def run(hospital):
    print("TriageFlow - Smart Healthcare and Patient Management System")
    while True:
        print()
        for number, (label, _) in enumerate(MENU, start=1):
            print(f"{number:>2}. {label}")
        print(" 0. Exit")
        try:
            choice = ask_number("Choose: ")
            if choice == 0:
                return
            if not 1 <= choice <= len(MENU):
                raise HospitalError(f"Choose a number from 0 to {len(MENU)}.")
            action = MENU[choice - 1][1]
            action(hospital)
            storage.save(hospital)
            for line in hospital.trace:
                print("  > " + line)
        except HospitalError as error:
            print(f"  Error: {error}")
        except OSError as error:
            print(f"  Error: the change could not be saved to disk ({error}).")
        except (EOFError, KeyboardInterrupt):
            print()
            return
