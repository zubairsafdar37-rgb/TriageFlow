"""Hospital: the class that makes the three data structures work together.

    AVL tree        patient ID -> Patient
    Priority queue  waiting patients, stored as patient IDs
    Linked list     one per patient, inside the Patient object

Both the desktop app and the console app call only this class.
"""

from datetime import date

from models import BLOOD_GROUPS, GENDERS, LEVELS, Patient, QueueEntry, Visit
from structures import AVLTree, PriorityQueue


class HospitalError(Exception):
    """A problem the user can fix; its message is shown to them."""


class Hospital:
    def __init__(self):
        self.patients = AVLTree()
        self.waiting = PriorityQueue()
        self.next_patient_id = 1001
        self.next_arrival = 1
        self.trace = []   # what each structure did in the latest operation

    # ----- patients: AVL tree -----

    def register_patient(self, name, age, gender, phone, blood_group):
        details = self._check_patient(name, age, gender, phone, blood_group)
        patient = Patient(self.next_patient_id, *details)
        self.patients.insert(patient.patient_id, patient)
        self.next_patient_id += 1

        self.trace = [f"TREE  insert {patient.patient_id} ({patient.name})"]
        self._trace_rotations()
        self.trace.append("LIST  new empty medical history created for this patient")
        return patient

    def get_patient(self, patient_id):
        """Find a patient by ID in the tree, or raise HospitalError."""
        patient = self.patients.search(patient_id)
        if patient is None:
            raise HospitalError(f"No patient has the ID {patient_id}.")
        return patient

    def find_by_id(self, patient_id):
        """Like get_patient, but also records the path taken through the tree."""
        path = self.patients.search_path(patient_id)
        steps = " -> ".join(str(key) for key in path) or "(empty tree)"
        found = path and path[-1] == patient_id
        self.trace = [f"TREE  search {patient_id}: {steps}",
                      f"TREE  {'found' if found else 'not found'} after "
                      f"{len(path)} comparison(s), {len(self.patients)} patient(s) stored"]
        return self.get_patient(patient_id)

    def find_by_name(self, text):
        """Names are not the tree's key, so every node must be visited. O(n)"""
        text = text.strip().lower()
        results = [p for p in self.patients if text in p.name.lower()]
        self.trace = [f"TREE  in-order traversal of {len(self.patients)} patient(s): "
                      f"{len(results)} name(s) contain '{text}'"]
        return results

    def update_patient(self, patient_id, name, age, gender, phone, blood_group):
        patient = self.get_patient(patient_id)
        details = self._check_patient(name, age, gender, phone, blood_group)
        (patient.name, patient.age, patient.gender,
         patient.phone, patient.blood_group) = details
        self.trace = [f"TREE  search {patient_id}, then update the Patient in place",
                      "TREE  shape unchanged, because the key (ID) did not change"]
        return patient

    def delete_patient(self, patient_id):
        """Remove a patient from the tree and, if waiting, from the queue."""
        patient = self.get_patient(patient_id)
        self.trace = []
        if self.waiting.remove(lambda entry: entry.patient_id == patient_id):
            self.trace.append(f"HEAP  remove {patient_id} from the waiting queue")
        self.patients.delete(patient_id)
        self.trace.append(f"TREE  delete {patient_id} ({patient.name})")
        self._trace_rotations()
        self.trace.append(f"LIST  history with {len(patient.history)} visit(s) "
                          "removed together with the patient")
        return patient

    # ----- waiting queue: heap -----

    def add_to_queue(self, patient_id, level, reason):
        patient = self.get_patient(patient_id)
        self._check_level(level)
        reason = self._required(reason, "Reason")
        if self.queue_entry(patient_id):
            raise HospitalError(f"{patient.name} is already waiting.")

        entry = QueueEntry(patient_id, level, reason, self.next_arrival)
        self.waiting.insert(entry)
        self.next_arrival += 1
        self.trace = [f"TREE  search {patient_id}: patient exists",
                      f"HEAP  insert {patient_id} at level {level} ({LEVELS[level]})"]
        self._trace_front()
        return entry

    def queue_entry(self, patient_id):
        """Return the patient's queue entry, or None if they are not waiting."""
        return self.waiting.find(lambda entry: entry.patient_id == patient_id)

    def change_level(self, patient_id, level):
        """Remove the entry and insert it again with its new level.

        The arrival number is kept, so the patient does not lose their turn.
        """
        self._check_level(level)
        entry = self.leave_queue(patient_id)
        old_level = entry.level
        entry.level = level
        self.waiting.insert(entry)
        self.trace = [f"HEAP  remove {patient_id} (level {old_level})",
                      f"HEAP  insert {patient_id} (level {level}), same arrival number"]
        self._trace_front()
        return entry

    def leave_queue(self, patient_id):
        entry = self.waiting.remove(lambda entry: entry.patient_id == patient_id)
        if entry is None:
            raise HospitalError(f"Patient {patient_id} is not in the waiting queue.")
        self.trace = [f"HEAP  remove {patient_id} from the waiting queue"]
        self._trace_front()
        return entry

    def next_in_queue(self):
        """The patient who will be treated next, or None. Removes nobody."""
        entry = self.waiting.peek()
        return self.get_patient(entry.patient_id) if entry else None

    def treat_next(self, doctor, diagnosis, treatment):
        """The main workflow. It uses all three structures in one operation:

        heap gives the most urgent ID -> tree finds the patient -> list stores
        the visit.
        """
        if len(self.waiting) == 0:
            raise HospitalError("The waiting queue is empty.")
        details = self._check_visit(doctor, diagnosis, treatment)

        entry = self.waiting.extract_min()
        patient = self.get_patient(entry.patient_id)
        path = " -> ".join(str(k) for k in self.patients.search_path(entry.patient_id))
        visit = self._append_visit(patient, details)

        self.trace = [f"HEAP  extract_min: {entry.patient_id} "
                      f"(level {entry.level}, {LEVELS[entry.level]})",
                      f"TREE  search {entry.patient_id}: {path}",
                      f"LIST  append visit {visit.number} to {patient.name}'s history "
                      f"(now {len(patient.history)})"]
        self._trace_front()
        return patient, visit

    # ----- medical history: linked list -----

    def add_visit(self, patient_id, doctor, diagnosis, treatment):
        patient = self.get_patient(patient_id)
        visit = self._append_visit(patient, self._check_visit(doctor, diagnosis, treatment))
        self.trace = [f"TREE  search {patient_id}: found",
                      f"LIST  append visit {visit.number} at the tail"]
        return visit

    def update_visit(self, patient_id, number, doctor, diagnosis, treatment):
        visit = self.get_visit(patient_id, number)
        visit.doctor, visit.diagnosis, visit.treatment = self._check_visit(
            doctor, diagnosis, treatment)
        self.trace = [f"TREE  search {patient_id}: found",
                      f"LIST  walk from the head to visit {number}, update it in place"]
        return visit

    def delete_visit(self, patient_id, number):
        patient = self.get_patient(patient_id)
        visit = patient.history.remove(lambda visit: visit.number == number)
        if visit is None:
            raise HospitalError(f"Visit {number} was not found.")
        self.trace = [f"TREE  search {patient_id}: found",
                      f"LIST  unlink visit {number}; {len(patient.history)} visit(s) left"]
        return visit

    def get_visit(self, patient_id, number):
        history = self.get_patient(patient_id).history
        visit = history.find(lambda visit: visit.number == number)
        if visit is None:
            raise HospitalError(f"Visit {number} was not found.")
        return visit

    def _append_visit(self, patient, details):
        visit = Visit(patient.next_visit_number, date.today().isoformat(), *details)
        patient.history.append(visit)
        patient.next_visit_number += 1
        return visit

    # ----- input checks -----

    def _check_patient(self, name, age, gender, phone, blood_group):
        name = self._required(name, "Name")
        if not all(ch.isalpha() or ch in " .'-" for ch in name):
            raise HospitalError("Name may contain only letters, spaces, . ' and -")
        try:
            age = int(age)
        except (TypeError, ValueError):
            raise HospitalError("Age must be a whole number.") from None
        if not 0 <= age <= 130:
            raise HospitalError("Age must be between 0 and 130.")
        if gender not in GENDERS:
            raise HospitalError("Gender must be one of: " + ", ".join(GENDERS))
        phone = self._required(phone, "Phone")
        digits = phone.replace("-", "").replace(" ", "")
        if digits.startswith("+"):
            digits = digits[1:]
        if not (digits.isdigit() and 7 <= len(digits) <= 15):
            raise HospitalError("Phone must have 7 to 15 digits.")
        if blood_group not in BLOOD_GROUPS:
            raise HospitalError("Blood group must be one of: " + ", ".join(BLOOD_GROUPS))
        return name, age, gender, phone, blood_group

    def _check_visit(self, doctor, diagnosis, treatment):
        return (self._required(doctor, "Doctor"),
                self._required(diagnosis, "Diagnosis"),
                self._required(treatment, "Treatment"))

    def _check_level(self, level):
        if level not in LEVELS:
            raise HospitalError("Priority level must be from 1 to 5.")

    def _required(self, text, field):
        text = str(text).strip()
        if not text:
            raise HospitalError(f"{field} is required.")
        return text

    # ----- trace helpers -----

    def _trace_rotations(self):
        for rotation in self.patients.rotations:
            self.trace.append(f"TREE  rebalance: {rotation}")
        if not self.patients.rotations:
            self.trace.append("TREE  still balanced, no rotation needed")

    def _trace_front(self):
        entry = self.waiting.peek()
        self.trace.append(f"HEAP  next to be treated: {entry.patient_id} (level {entry.level})"
                          if entry else "HEAP  the queue is now empty")
