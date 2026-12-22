"""Fictional records, so the app is not empty the first time it is opened."""

from hospital import Hospital

PATIENTS = [
    ("Ayesha Khan", 34, "Female", "0300-1112201", "B+"),
    ("Bilal Ahmed", 52, "Male", "0301-1112202", "O+"),
    ("Hina Raza", 27, "Female", "0302-1112203", "A-"),
    ("Usman Tariq", 61, "Male", "0303-1112204", "AB+"),
    ("Sana Malik", 8, "Female", "0304-1112205", "O-"),
    ("Hamza Iqbal", 19, "Male", "0305-1112206", "A+"),
    ("Zainab Noor", 45, "Female", "0306-1112207", "B-"),
    ("Omar Farooq", 70, "Male", "0307-1112208", "O+"),
    ("Maryam Shah", 30, "Female", "0308-1112209", "Unknown"),
]

VISITS = [
    (1002, "Dr. Nadia", "High blood pressure", "Medication reviewed"),
    (1002, "Dr. Nadia", "Follow-up check", "No change to medication"),
    (1002, "Dr. Imran", "Seasonal flu", "Rest and fluids"),
    (1004, "Dr. Imran", "Chest infection", "Antibiotics prescribed"),
    (1005, "Dr. Sara", "Routine vaccination", "Vaccine given"),
]

WAITING = [
    (1003, 5, "Yearly check-up"),
    (1006, 3, "Suspected wrist fracture"),
    (1002, 4, "Mild headache"),
    (1008, 1, "Severe chest pain"),
    (1005, 3, "High fever"),
]


def build_sample_hospital():
    hospital = Hospital()
    for details in PATIENTS:
        hospital.register_patient(*details)
    for details in VISITS:
        hospital.add_visit(*details)
    for details in WAITING:
        hospital.add_to_queue(*details)
    hospital.trace = ["Sample data loaded. Do any operation to see its steps here."]
    return hospital
