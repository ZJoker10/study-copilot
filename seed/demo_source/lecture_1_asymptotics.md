# Lecture 1: Asymptotic Analysis

## Why Growth Rates Matter

When two algorithms solve the same problem, we need a way to compare their efficiency that does not depend on the machine, the programming language, or the compiler. Asymptotic analysis focuses on how the running time or memory usage behaves as the input size n grows without bound. Rather than counting exact seconds, we count how the number of elementary operations scales with n.

Three notations describe this scaling. Big-O notation, written O(g(n)), gives an asymptotic upper bound: the algorithm never takes much more than g(n) operations for large inputs. Big-Omega notation, Omega(g(n)), gives an asymptotic lower bound: the algorithm takes at least on the order of g(n) operations. Big-Theta notation, Theta(g(n)), is a tight bound, meaning the running time is both O(g(n)) and Omega(g(n)). Formally, f(n) is O(g(n)) when there exist positive constants c and n0 such that 0 <= f(n) <= c*g(n) for every n >= n0.

We also distinguish worst-case, average-case, and best-case analysis. Worst-case gives a guarantee for every input of size n. Average-case assumes a probability distribution over inputs. Best-case describes the most favorable input, which is rarely a useful guarantee. An algorithm with a poor worst case can still be fast on typical data, so the context of the application matters.

<!-- page -->
## Common Growth Classes

Algorithms are commonly grouped into a hierarchy of growth rates. Constant time O(1) does not depend on the input size; indexing an array element is the standard example. Logarithmic time O(log n) grows very slowly, as in binary search on a sorted array where each comparison halves the remaining search interval. Linear time O(n) grows in proportion to the input, as in a single pass over an array to find a maximum.

Linearithmic time O(n log n) is the hallmark of efficient comparison-based sorting such as merge sort and heapsort. Quadratic time O(n^2) arises from two nested loops over the whole input, or from comparing every pair of elements. Cubic time O(n^3) appears in naive matrix multiplication. Exponential time O(2^n) appears in brute-force subset enumeration and becomes infeasible even for modest n. Factorial time O(n!) arises when enumerating all permutations.

For large n the hierarchy is strict: O(1) is faster than O(log n), which is faster than O(n), O(n log n), O(n^2), O(n^3), O(2^n), and O(n!). Constants and lower-order terms do not change the asymptotic class. An algorithm taking 1000n + 50 operations is still Theta(n), and for large enough n it will beat an algorithm taking 2n^2 operations. Asymptotic analysis describes the long-run trend, not the crossover point where one implementation overtakes another.

<!-- page -->
## Rules for Analysing Loops and Sums

Loop analysis relies on a few reliable rules. A single loop whose iteration count is proportional to n contributes Theta(n) work when the loop body is O(1). Sequential loops add their costs, so a Theta(n) loop followed by a Theta(n log n) loop costs Theta(n + n log n), which simplifies to Theta(n log n). Nested loops multiply their iteration counts when the inner loop always runs the same number of times: two nested loops over n items cost Theta(n^2).

Not every nested loop is quadratic. If the outer loop runs n times but the inner loop runs i times on iteration i, the total work is the sum of i from 1 to n, which is n(n+1)/2, hence Theta(n^2). If the inner loop doubles a variable each time, the inner cost is Theta(log i), and summing log i from 1 to n yields Theta(n log n). When a loop variable is multiplied or divided by a constant on each iteration, the number of iterations is logarithmic in n rather than linear.

For recurrences that split work into subproblems, we combine the cost of the recursive calls with the cost of dividing and merging. The next page introduces a shortcut for a common family of such recurrences.

<!-- page -->
## Recurrences and the Master Theorem Intuition

Divide-and-conquer algorithms solve a problem of size n by recursively solving a subproblems, each of size roughly n/b, and then combining the results with f(n) additional work. This gives a recurrence T(n) = a*T(n/b) + f(n). The work at each level of the recursion tree can be summed to find the total.

The Master Theorem classifies three common cases by comparing f(n) with n^(log_b a), the work done at the leaves of the recursion tree. If f(n) grows strictly slower than n^(log_b a), the leaves dominate and T(n) is Theta(n^(log_b a)). If f(n) is of the same order as n^(log_b a), every level contributes comparable work and an extra logarithmic factor appears: T(n) is Theta(n^(log_b a) log n). If f(n) grows strictly faster and satisfies a regularity condition, the root dominates and T(n) is Theta(f(n)).

For merge sort, a = 2, b = 2, and f(n) is Theta(n). Since n^(log_2 2) = n, we are in the second case and T(n) is Theta(n log n). For binary search, a = 1, b = 2, and f(n) is Theta(1), so the first case gives Theta(log n). The Master Theorem does not apply to every recurrence, but it covers many practical algorithms and builds intuition about where the work is spent.
