"""Measure why the patient register is an AVL tree.

Inserts increasing IDs, as the app does, and counts how many nodes a search has
to visit in the AVL tree and in the same tree without balancing.
"""

from structures import AVLTree


class PlainBST(AVLTree):
    """The same tree with balancing switched off."""

    def _rebalance(self, node):
        self._update_height(node)
        return node


def average_visits(tree, keys):
    return sum(len(tree.search_path(key)) for key in keys) / len(keys)


def main():
    print(f"{'Patients':>8} | {'AVL height':>10} | {'AVL avg':>8} | "
          f"{'BST height':>10} | {'BST avg':>8}")
    for count in (10, 50, 100, 500):
        keys = range(1001, 1001 + count)
        avl, bst = AVLTree(), PlainBST()
        for key in keys:
            avl.insert(key, key)
            bst.insert(key, key)
        print(f"{count:>8} | {avl.height():>10} | {average_visits(avl, keys):>8.1f} | "
              f"{bst.height():>10} | {average_visits(bst, keys):>8.1f}")


if __name__ == "__main__":
    main()
