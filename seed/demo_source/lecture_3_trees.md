# Lecture 3: Binary Search Trees and AVL Trees

## BST Definition, Search, and Insertion

A binary search tree is a binary tree in which every node stores a key, and for each node all keys in its left subtree are smaller than the node's key while all keys in its right subtree are larger. This ordering property turns the tree into a dynamic dictionary that supports search, insertion, and deletion.

To search for a key, start at the root and compare. If the target equals the current key, return the node. If it is smaller, go to the left child; if larger, go to the right child. Each step discards an entire subtree, so the number of visited nodes equals the depth of the target plus one. Insertion follows the same path until it reaches a missing child, where a new leaf is created with the inserted key.

The cost of both operations depends on the height h of the tree: O(h) time. In a balanced tree with n nodes, h is Theta(log n) and operations are fast. In the worst case, inserting keys in sorted order produces a chain of n nodes with height n-1, where search degrades to Theta(n). This is why balance is central to tree performance.

<!-- page -->
## Deletion and Traversals

Deleting a node from a binary search tree must preserve the ordering property and has three cases. If the node is a leaf, remove it directly. If it has one child, replace the node with that child. If it has two children, find either the smallest key in the right subtree, called the in-order successor, or the largest key in the left subtree, copy that key into the node, and recursively delete the successor leaf. Copying a key rather than rewiring two subtrees keeps the implementation simple, and the cost is still O(h).

Tree traversals visit every node in a systematic order, costing Theta(n) time. Pre-order visits the node, then the left subtree, then the right subtree, which is useful for serializing a tree structure. In-order visits the left subtree, then the node, then the right subtree; for a binary search tree this yields the keys in sorted order. Post-order visits both subtrees before the node, which is useful when freeing nodes or computing aggregate values that depend on children.

Breadth-first traversal uses a queue to visit nodes level by level. Depth-first traversal uses recursion or an explicit stack. Both visit all n nodes and take Theta(n) time, with O(w) auxiliary space for breadth-first where w is the maximum width, and O(h) stack space for depth-first.

<!-- page -->
## Why Balance Matters

Height is the single most important parameter for binary search tree performance. A tree with n nodes has minimum possible height floor(log2 n) when it is as full as possible, and maximum height n-1 when it degenerates into a linked list. Because search, insertion, and deletion all take O(h) time, an unbalanced tree built from sorted input can be dramatically slower than a balanced tree built from the same keys.

Consider a course of n = 1000 exam topics inserted in alphabetical order into an ordinary binary search tree. Its height is 999, so a lookup may require up to 1000 comparisons. A balanced tree over the same keys has height about 10, so the same lookup needs at most about 10 comparisons. The difference grows with n: doubling n adds only one comparison to a balanced search but doubles the worst-case chain length of an unbalanced tree.

Balanced search trees enforce a structural invariant after every update so that height stays Theta(log n). The AVL tree was the first such structure; red-black trees and B-trees are other common choices. Each maintains a different balance condition and performs local rotations to restore it, trading a small amount of extra bookkeeping or pointer adjustment for a logarithmic height guarantee.

<!-- page -->
## AVL Trees and Rotations

An AVL tree requires that at every node the heights of the left and right subtrees differ by at most one. This balance factor is defined as height(left) minus height(right) and must be in the set {-1, 0, +1}. After an insertion or deletion, only nodes on the path from the modified node to the root can become unbalanced, and we walk back up that path updating heights and repairing the first violation.

A violation is repaired by rotations, which rearrange local pointers while preserving in-order key order. When the imbalance is outside, meaning a node's left subtree is too tall because of an insertion into the left child's left subtree, a single right rotation lifts the left child above the node. The mirror case uses a single left rotation. When the imbalance is inside, meaning insertion occurred into the left child's right subtree, a left rotation on the child followed by a right rotation on the node restores balance; the mirror uses a right rotation followed by a left rotation.

Each rotation takes O(1) time. An insertion needs at most one single or double rotation, while a deletion may require rotations at several ancestors, though still at most O(log n) in total. Because an AVL tree keeps height bounded by approximately 1.44 log2 n, all dictionary operations run in O(log n) worst-case time.
