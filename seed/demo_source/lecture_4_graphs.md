# Lecture 4: Graph Algorithms and Shortest Paths

## Graph Representations and Terminology

A graph G consists of a set of vertices V and a set of edges E connecting pairs of vertices. In an undirected graph edges have no orientation; in a directed graph, or digraph, each edge is an ordered pair from one vertex to another. A weighted graph attaches a numerical weight to every edge, which might represent distance, travel time, or cost. A path is a sequence of vertices linked by consecutive edges, and its length is the number of edges, or the sum of weights in a weighted graph.

Two standard representations store graphs in memory. An adjacency list keeps, for each vertex, a list of its neighbors (and edge weights when present). It uses O(V + E) space and is efficient for sparse graphs where E is much smaller than V squared. An adjacency matrix is a V by V array where entry i,j records whether an edge from i to j exists, plus its weight if any. It uses O(V^2) space, so it is preferable only for dense graphs or when constant-time edge lookup is needed.

The degree of a vertex is the number of incident edges; in a directed graph we distinguish in-degree and out-degree. A graph is connected if there is a path between every pair of vertices in the undirected case. A directed graph is strongly connected if every vertex can reach every other vertex.

<!-- page -->
## Breadth-First and Depth-First Search

Breadth-first search, or BFS, explores a graph layer by layer from a chosen source vertex. It uses a FIFO queue: enqueue the source, then repeatedly dequeue a vertex and enqueue all of its previously undiscovered neighbors. A visited set or color mark prevents revisiting vertices and guarantees that every vertex and edge is examined at most once, giving Theta(V + E) time.

BFS discovers vertices in nondecreasing order of the number of edges from the source. In an unweighted graph, the first time a vertex is discovered gives a shortest path from the source in terms of edge count, and recording a parent pointer for each discovery lets us reconstruct that path. BFS is therefore the standard algorithm for shortest paths on unweighted graphs and for finding all vertices within a fixed hop distance.

Depth-first search, or DFS, explores as far as possible along one branch before backtracking. It can be implemented recursively or with a LIFO stack, and also runs in Theta(V + E) time. DFS records discovery and finish times for each vertex, which supports classifying edges, detecting cycles, and computing topological order. In a directed acyclic graph, finishing time decreases along edges of a DFS forest, so sorting vertices by decreasing finish time yields a topological ordering.

<!-- page -->
## Topological Sort and Shortest Paths Overview

A topological ordering of a directed acyclic graph, or DAG, lists every vertex before all vertices it points to. Such an order exists exactly when the graph has no directed cycle. It is useful for scheduling tasks with prerequisites, resolving compilation dependencies, and evaluating expressions. One algorithm repeatedly removes a vertex with in-degree zero and appends it to the order, decrementing in-degrees of its neighbors; another uses the decreasing finish times of DFS. Both run in Theta(V + E) time.

Shortest-path problems ask for the minimum-weight path between vertices in a weighted graph. The choice of algorithm depends on the properties of the edge weights. When all edges have unit weight, BFS solves single-source shortest paths in Theta(V + E). When all edge weights are non-negative, Dijkstra's algorithm solves the single-source problem efficiently using a priority queue. When negative edge weights are allowed, Dijkstra's algorithm can fail, and Bellman-Ford is needed instead.

Bellman-Ford relaxes every edge V-1 times, giving O(V*E) running time, and can additionally detect a negative-weight cycle reachable from the source by checking whether any edge can still be relaxed on the V-th pass. Its slower runtime is the price paid for handling negative weights safely.

<!-- page -->
## Dijkstra's Algorithm and Negative Weights

Dijkstra's algorithm maintains a set of unsettled vertices with tentative distance estimates from the source and repeatedly extracts the vertex with the smallest tentative distance. It then relaxes every outgoing edge from that vertex, lowering a neighbor's estimate when a shorter route is found. With a binary min-heap the running time is O((V + E) log V). The correctness argument relies on the extracted vertex already having its final shortest distance, which holds only when every edge weight is non-negative.

Dijkstra's algorithm requires all edge weights to be non-negative. If a graph contains a negative edge, a vertex that has already been settled may later become reachable through a cheaper path that passes through the negative edge, but Dijkstra never revisits settled vertices. For example, consider edges from source S to A of weight 4, S to B of weight 5, and B to A of weight -3. Dijkstra settles A at distance 4 before settling B, then computes a better route S to B to A with total distance 2, yet A is never updated because it is already settled.

When negative weights are present, Bellman-Ford is the appropriate alternative, provided there is no reachable negative-weight cycle. If a negative-weight cycle exists, no finite shortest path is defined because looping around the cycle reduces the total weight without bound. In practice, many routing problems have strictly non-negative weights such as distances or travel times, where Dijkstra's algorithm is both correct and fast.
