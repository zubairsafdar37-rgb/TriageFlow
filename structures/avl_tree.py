"""AVL tree: a binary search tree that keeps itself balanced.

Role in the app: the patient register. The key is the patient ID and the value
is the Patient object.

Why not a plain binary search tree? IDs are handed out in increasing order
(1001, 1002, 1003, ...). In a plain BST every new patient would go to the right
of the previous one, giving a chain with O(n) search. Rotations prevent that.
"""


class TreeNode:
    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.left = None
        self.right = None
        self.height = 1


class AVLTree:
    def __init__(self):
        self.root = None
        self._size = 0
        self.rotations = []   # rotations made by the latest insert or delete

    def __len__(self):
        return self._size

    def __iter__(self):
        """In-order traversal: values in increasing key order. O(n)"""
        yield from self._in_order(self.root)

    def height(self):
        return self._height(self.root)

    # ----- search -----

    def search(self, key):
        """Return the value stored under key, or None. O(log n)"""
        current = self.root
        while current is not None:
            if key == current.key:
                return current.value
            current = current.left if key < current.key else current.right
        return None

    def search_path(self, key):
        """Return the keys visited while searching, to show how search works."""
        path = []
        current = self.root
        while current is not None:
            path.append(current.key)
            if key == current.key:
                break
            current = current.left if key < current.key else current.right
        return path

    # ----- insert -----

    def insert(self, key, value):
        """Insert as in a normal BST, then rebalance on the way up. O(log n)"""
        self.rotations = []
        self.root = self._insert(self.root, key, value)
        self._size += 1

    def _insert(self, node, key, value):
        if node is None:
            return TreeNode(key, value)
        if key < node.key:
            node.left = self._insert(node.left, key, value)
        elif key > node.key:
            node.right = self._insert(node.right, key, value)
        else:
            raise KeyError(f"Key {key} already exists.")
        return self._rebalance(node)

    # ----- delete -----

    def delete(self, key):
        """Remove a key and return its value. O(log n)"""
        value = self.search(key)
        if value is None:
            raise KeyError(f"Key {key} was not found.")
        self.rotations = []
        self.root = self._delete(self.root, key)
        self._size -= 1
        return value

    def _delete(self, node, key):
        if key < node.key:
            node.left = self._delete(node.left, key)
        elif key > node.key:
            node.right = self._delete(node.right, key)
        else:
            # Cases 1 and 2: no child or one child. The child takes its place.
            if node.left is None:
                return node.right
            if node.right is None:
                return node.left
            # Case 3: two children. Copy the in-order successor (the smallest
            # key on the right) into this node, then delete the successor.
            successor = self._smallest(node.right)
            node.key = successor.key
            node.value = successor.value
            node.right = self._delete(node.right, successor.key)
        return self._rebalance(node)

    # ----- balancing -----

    def _rebalance(self, node):
        """Restore the AVL rule: subtree heights may differ by at most 1."""
        self._update_height(node)
        balance = self._balance(node)

        if balance > 1:                               # left side too tall
            if self._balance(node.left) < 0:          # left-right case
                node.left = self._rotate_left(node.left)
            return self._rotate_right(node)

        if balance < -1:                              # right side too tall
            if self._balance(node.right) > 0:         # right-left case
                node.right = self._rotate_right(node.right)
            return self._rotate_left(node)

        return node

    def _rotate_left(self, node):
        """The right child moves up and 'node' becomes its left child."""
        new_top = node.right
        node.right = new_top.left
        new_top.left = node
        self._update_height(node)
        self._update_height(new_top)
        self.rotations.append(f"left rotation at {node.key}")
        return new_top

    def _rotate_right(self, node):
        """The left child moves up and 'node' becomes its right child."""
        new_top = node.left
        node.left = new_top.right
        new_top.right = node
        self._update_height(node)
        self._update_height(new_top)
        self.rotations.append(f"right rotation at {node.key}")
        return new_top

    # ----- internal helpers -----

    def _height(self, node):
        return node.height if node is not None else 0

    def _update_height(self, node):
        node.height = 1 + max(self._height(node.left), self._height(node.right))

    def _balance(self, node):
        return self._height(node.left) - self._height(node.right)

    def _smallest(self, node):
        while node.left is not None:
            node = node.left
        return node

    def _in_order(self, node):
        if node is not None:
            yield from self._in_order(node.left)
            yield node.value
            yield from self._in_order(node.right)
