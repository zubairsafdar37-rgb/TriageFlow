"""Run from the project folder with: python -m unittest discover -s tests"""

import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import storage
from hospital import Hospital, HospitalError
from sample_data import build_sample_hospital
from structures import AVLTree, LinkedList, PriorityQueue


def check_avl(test, node, low=float("-inf"), high=float("inf")):
    """Check key order, stored heights and balance of every node."""
    if node is None:
        return 0
    test.assertTrue(low < node.key < high)
    left = check_avl(test, node.left, low, node.key)
    right = check_avl(test, node.right, node.key, high)
    test.assertLessEqual(abs(left - right), 1)
    test.assertEqual(node.height, 1 + max(left, right))
    return node.height


class AVLTreeTests(unittest.TestCase):
    def test_increasing_keys_stay_balanced(self):
        tree = AVLTree()
        for key in range(1, 1001):
            tree.insert(key, key)
        check_avl(self, tree.root)
        self.assertEqual(tree.height(), 10)

    def test_random_inserts_and_deletes(self):
        rng = random.Random(7)
        tree, expected = AVLTree(), set()
        for _ in range(3000):
            key = rng.randint(1, 200)
            if key in expected:
                self.assertEqual(tree.delete(key), key)
                expected.remove(key)
            else:
                tree.insert(key, key)
                expected.add(key)
            check_avl(self, tree.root)
            self.assertEqual(list(tree), sorted(expected))
            self.assertEqual(len(tree), len(expected))

    def test_all_four_rotation_cases(self):
        for keys in ([3, 2, 1], [1, 2, 3], [3, 1, 2], [1, 3, 2]):
            tree = AVLTree()
            for key in keys:
                tree.insert(key, key)
            self.assertEqual(tree.root.key, 2)

    def test_duplicate_and_missing_keys(self):
        tree = AVLTree()
        tree.insert(1, "a")
        with self.assertRaises(KeyError):
            tree.insert(1, "b")
        with self.assertRaises(KeyError):
            tree.delete(2)
        self.assertEqual(len(tree), 1)


class PriorityQueueTests(unittest.TestCase):
    def test_random_operations_match_sorted_order(self):
        rng = random.Random(11)
        queue, expected = PriorityQueue(), []
        for number in range(3000):
            action = rng.random()
            if action < 0.55 or not expected:
                item = (rng.randint(1, 5), number)
                queue.insert(item)
                expected.append(item)
            elif action < 0.8:
                self.assertEqual(queue.extract_min(), min(expected))
                expected.remove(min(expected))
            else:
                target = rng.choice(expected)
                self.assertEqual(queue.remove(lambda item: item == target), target)
                expected.remove(target)
            self.assertEqual(queue.peek(), min(expected, default=None))
        self.assertEqual(list(queue.in_order()), sorted(expected))
        self.assertEqual(len(queue), len(expected))

    def test_empty_queue(self):
        queue = PriorityQueue()
        self.assertIsNone(queue.peek())
        with self.assertRaises(IndexError):
            queue.extract_min()


class LinkedListTests(unittest.TestCase):
    def make(self, count):
        items = LinkedList()
        for number in range(1, count + 1):
            items.append(number)
        return items

    def test_remove_head_middle_and_tail_then_append(self):
        for target in (1, 2, 3):
            items = self.make(3)
            self.assertEqual(items.remove(lambda n: n == target), target)
            items.append(4)
            self.assertEqual(list(items), [n for n in (1, 2, 3, 4) if n != target])
            self.assertEqual(items.tail.data, 4)

    def test_remove_only_node_and_missing_node(self):
        items = self.make(1)
        self.assertIsNone(items.remove(lambda n: n == 9))
        items.remove(lambda n: n == 1)
        self.assertIsNone(items.head)
        self.assertIsNone(items.tail)
        self.assertEqual(len(items), 0)


class HospitalTests(unittest.TestCase):
    def setUp(self):
        self.hospital = build_sample_hospital()

    def test_treat_next_moves_data_through_all_three_structures(self):
        patient, visit = self.hospital.treat_next("Dr. A", "Angina", "Admitted")
        self.assertEqual(patient.patient_id, 1008)               # from the heap
        self.assertIs(self.hospital.get_patient(1008), patient)  # from the tree
        self.assertIs(patient.history.tail.data, visit)          # in the list
        self.assertIsNone(self.hospital.queue_entry(1008))

    def test_order_is_by_level_then_arrival(self):
        order = [entry.patient_id for entry in self.hospital.waiting.in_order()]
        self.assertEqual(order, [1008, 1006, 1005, 1002, 1003])

    def test_change_level_keeps_arrival_number(self):
        self.hospital.change_level(1003, 3)   # arrived before 1006 and 1005
        order = [entry.patient_id for entry in self.hospital.waiting.in_order()]
        self.assertEqual(order, [1008, 1003, 1006, 1005, 1002])

    def test_invalid_level_does_not_remove_patient(self):
        with self.assertRaises(HospitalError):
            self.hospital.change_level(1003, 9)
        self.assertIsNotNone(self.hospital.queue_entry(1003))

    def test_invalid_visit_does_not_remove_patient_from_queue(self):
        with self.assertRaises(HospitalError):
            self.hospital.treat_next("", "x", "y")
        self.assertEqual(len(self.hospital.waiting), 5)

    def test_deleting_a_patient_also_removes_queue_entry(self):
        self.hospital.delete_patient(1008)
        self.assertIsNone(self.hospital.queue_entry(1008))
        with self.assertRaises(HospitalError):
            self.hospital.get_patient(1008)

    def test_cannot_queue_twice_or_queue_unknown_patient(self):
        with self.assertRaises(HospitalError):
            self.hospital.add_to_queue(1008, 1, "again")
        with self.assertRaises(HospitalError):
            self.hospital.add_to_queue(5555, 1, "unknown")

    def test_patient_validation(self):
        good = ["Ali Raza", "30", "Male", "0300 1234567", "O+"]
        for index, bad in ((0, " "), (0, "R2D2"), (1, "abc"), (1, "-1"),
                           (2, "X"), (3, "12ab"), (3, "+"), (4, "C+")):
            details = good[:]
            details[index] = bad
            with self.assertRaises(HospitalError):
                self.hospital.register_patient(*details)
        self.assertEqual(self.hospital.register_patient(*good).age, 30)

    def test_visit_update_and_delete(self):
        self.hospital.update_visit(1002, 2, "Dr. B", "New", "New")
        self.assertEqual(self.hospital.get_visit(1002, 2).diagnosis, "New")
        self.hospital.delete_visit(1002, 2)
        history = self.hospital.get_patient(1002).history
        self.assertEqual([visit.number for visit in history], [1, 3])
        self.assertEqual(self.hospital.add_visit(1002, "D", "D", "T").number, 4)

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "data", "hospital.json")
            storage.save(self.hospital, path)
            loaded = storage.load(path)
            again = os.path.join(folder, "again.json")
            storage.save(loaded, again)
            with open(path, encoding="utf-8") as a, open(again, encoding="utf-8") as b:
                self.assertEqual(a.read(), b.read())
        self.assertEqual([e.patient_id for e in loaded.waiting.in_order()],
                         [e.patient_id for e in self.hospital.waiting.in_order()])
        self.assertEqual(loaded.next_patient_id, 1010)

    def test_empty_hospital(self):
        hospital = Hospital()
        self.assertIsNone(hospital.next_in_queue())
        with self.assertRaises(HospitalError):
            hospital.treat_next("a", "b", "c")


if __name__ == "__main__":
    unittest.main()
