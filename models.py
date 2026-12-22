"""Plain data classes: what the three data structures store."""

from structures import LinkedList

GENDERS = ("Female", "Male", "Other")
BLOOD_GROUPS = ("Unknown", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")

# A lower number is more urgent. Level 5 is used for ordinary appointments.
LEVELS = {
    1: "Critical",
    2: "Emergency",
    3: "Urgent",
    4: "Minor",
    5: "Appointment",
}


class Visit:
    """One entry in a patient's medical history (data of a linked list node)."""

    def __init__(self, number, date, doctor, diagnosis, treatment):
        self.number = number
        self.date = date
        self.doctor = doctor
        self.diagnosis = diagnosis
        self.treatment = treatment


class Patient:
    """One registered patient (value of a tree node)."""

    def __init__(self, patient_id, name, age, gender, phone, blood_group):
        self.patient_id = patient_id
        self.name = name
        self.age = age
        self.gender = gender
        self.phone = phone
        self.blood_group = blood_group
        self.history = LinkedList()
        self.next_visit_number = 1


class QueueEntry:
    """One waiting patient (item in the heap).

    It holds the patient's ID, not the Patient object. The ID is the link that
    leads from the priority queue back to the tree.
    """

    def __init__(self, patient_id, level, reason, arrival):
        self.patient_id = patient_id
        self.level = level
        self.reason = reason
        self.arrival = arrival   # 1, 2, 3, ... in order of arrival

    def __lt__(self, other):
        """Lower level first. Equal levels are served first come, first served."""
        if self.level != other.level:
            return self.level < other.level
        return self.arrival < other.arrival
