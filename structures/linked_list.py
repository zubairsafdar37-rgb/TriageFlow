"""Singly linked list with a tail pointer.

Role in the app: every patient owns one linked list, their medical history.
Each visit is one node, and the oldest visit is at the head.
"""


class ListNode:
    """One link in the chain: some data and a reference to the next node."""

    def __init__(self, data):
        self.data = data
        self.next = None


class LinkedList:
    def __init__(self):
        self.head = None
        self.tail = None
        self._size = 0

    def __len__(self):
        return self._size

    def __iter__(self):
        """Traverse from head to tail, one node at a time. O(n)"""
        current = self.head
        while current is not None:
            yield current.data
            current = current.next

    def append(self, data):
        """Insert at the end. O(1) because the tail is remembered."""
        node = ListNode(data)
        if self.head is None:
            self.head = node
        else:
            self.tail.next = node
        self.tail = node
        self._size += 1

    def find(self, matches):
        """Return the first item for which matches(item) is True. O(n)"""
        current = self.head
        while current is not None:
            if matches(current.data):
                return current.data
            current = current.next
        return None

    def remove(self, matches):
        """Unlink the first matching node and return its data. O(n)

        'previous' trails one step behind 'current', so that the node before
        the removed one can be linked to the node after it.
        """
        previous = None
        current = self.head
        while current is not None:
            if matches(current.data):
                if previous is None:
                    self.head = current.next
                else:
                    previous.next = current.next
                if current is self.tail:
                    self.tail = previous
                self._size -= 1
                return current.data
            previous = current
            current = current.next
        return None
