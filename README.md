# TriageFlow

**Smart Healthcare and Patient Management System** for the Data Structures Lab, written in Python.

Hospital staff register patients, put them in a waiting queue by urgency, treat the most urgent patient first and keep every visit in the patient's medical history.

![TriageFlow after treating a patient](docs/treat_next.png)

## Data structures

All three are written by hand in [`structures/`](structures). No `heapq`, no `deque`, no external packages.

| Structure | File | Role |
|---|---|---|
| AVL tree | `avl_tree.py` | Patient register: finds a patient by ID in O(log n) |
| Priority queue (binary min-heap) | `priority_queue.py` | Waiting queue: the most urgent patient is always first |
| Singly linked list | `linked_list.py` | Medical history: one list for each patient, one node for each visit |

**Treat next patient** uses all three: the heap gives the most urgent ID, the tree finds that patient, and the linked list stores the new visit.

## Run

Python 3.8 or newer. There is nothing to install on Windows; on Ubuntu, the desktop app needs `sudo apt install python3-tk`.

```
python main.py                          desktop app
python main.py --cli                    console app
python -m unittest discover -s tests    tests
python benchmark.py                     AVL tree compared with a plain BST
```

Changes are saved to `data/hospital.json`. Delete that file to start again with the sample data. All sample patients are fictional.

## Files

```
main.py             starts the app
hospital.py         connects the three data structures (start reading here)
models.py           Patient, Visit, QueueEntry
structures/         the three data structures
gui.py              desktop app
structure_view.py   live drawing of the structures
cli.py              console app
storage.py          save and load
sample_data.py      fictional records
benchmark.py        search cost measurement
tests/              unit tests
docs/               project report and screenshots
```
