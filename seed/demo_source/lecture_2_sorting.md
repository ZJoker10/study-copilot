# Lecture 2: Sorting and Quicksort

## Insertion Sort

Insertion sort builds a sorted prefix of the array one element at a time. At the start of each iteration, the subarray from index 0 through i-1 is already sorted. We take the element at index i, called the key, and shift larger elements of the sorted prefix one position to the right until we find the position where the key belongs, then insert it.

The algorithm is in-place, requiring only O(1) extra memory, and it is stable: equal elements keep their relative order because we only shift elements strictly greater than the key. On an already sorted array, each key is compared once with its predecessor and never shifted, so the best-case running time is Theta(n). On a reverse-sorted array, every key must travel to the front of the prefix, giving Theta(n^2) comparisons and shifts. The average case is also Theta(n^2) for random permutations.

Despite its quadratic worst case, insertion sort is practical for very small arrays and for nearly sorted data. Many production sorting implementations switch to insertion sort once a recursive algorithm reduces a subarray below a small threshold, because its low constant factor and cache-friendly sequential access outperform more complex methods on tiny inputs.

<!-- page -->
## Merge Sort and Divide-and-Conquer

Merge sort applies divide-and-conquer in a straightforward way. To sort an array segment, split it into two halves of nearly equal size, recursively sort each half, and then merge the two sorted halves into one sorted segment. The base case is a segment of length zero or one, which is already sorted.

The merge step uses two pointers, one at the start of each sorted half. At each step it compares the two pointed-to elements, copies the smaller one into an auxiliary buffer, and advances that pointer. When one half is exhausted, the remaining elements of the other half are copied verbatim. The merge is linear in the total length of the two halves and is stable if ties are resolved by taking from the left half first.

The recurrence for merge sort is T(n) = 2T(n/2) + Theta(n), because two subproblems of half size are solved and the merge costs Theta(n). By the Master Theorem this is Theta(n log n) in the best, average, and worst cases. The cost is a predictable O(n) auxiliary array, which is the main trade-off compared with in-place algorithms. Merge sort is also well suited to external sorting of data that does not fit in main memory, because sequential reads and writes are efficient on disk.

<!-- page -->
## Quicksort Partition and Complexity

Quicksort is another divide-and-conquer algorithm that avoids the auxiliary array of merge sort. It chooses a pivot element, partitions the array so that every element less than or equal to the pivot comes before it and every element greater than the pivot comes after it, and then recursively sorts the two sides.

A common partition scheme scans the segment with two pointers. Using the last element as pivot, one pointer tracks the boundary of elements known to be less than the pivot, and another pointer scans forward, swapping smaller elements into the left region. After the scan, the pivot is swapped into its final position. Partitioning a segment of length m takes Theta(m) time and O(1) extra space.

Quicksort's running time depends on how balanced the partitions are. If the pivot is always near the median, the recurrence is T(n) = 2T(n/2) + Theta(n), giving Theta(n log n). If the pivot is always the smallest or largest element, one side has size zero and the other has size n-1, giving T(n) = T(n-1) + Theta(n) and Theta(n^2). With random pivot selection, the expected running time is Theta(n log n), and the probability of a badly unbalanced sequence of pivots is small. Standard quicksort is not stable because swapping can reorder equal elements.

<!-- page -->
## Comparison, Stability, and the Lower Bound

The three algorithms illustrate classic trade-offs. Insertion sort is simple, in-place, stable, and fast on small or nearly sorted inputs, but quadratic in general. Merge sort guarantees Theta(n log n) in every case and is stable, but uses O(n) extra space. Quicksort is typically the fastest in practice on random data because it sorts in place with excellent cache locality, but its worst case is quadratic unless pivots are chosen carefully, and it is not stable. Stability matters when sorting records by one key while preserving their previous order on ties, such as sorting exam submissions by score after sorting by student name.

A fundamental result says that any comparison-based sorting algorithm needs Omega(n log n) comparisons in the worst case. The argument uses a decision tree: each comparison is a binary question, so a tree of depth d has at most 2^d leaves, but sorting n distinct elements must distinguish all n! permutations. Since 2^d >= n! and n! grows roughly like (n/e)^n, the depth d must be at least Omega(n log n). Merge sort and heapsort match this bound, so they are asymptotically optimal among comparison-based algorithms. Non-comparison methods such as counting sort can beat the bound when keys are integers from a small range.
