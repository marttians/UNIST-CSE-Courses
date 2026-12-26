#ifndef MST_H
#define MST_H

#include "graph.h"
#include "disjoint_set.h"



/**
 * KEdge: A simple struct to store edge data for sorting.
 * (This is provided, no implementation needed).
 */
struct KEdge {
    std::string source;       // Source vertex name
    std::string destination;  // Destination vertex name
    int weight;               // Edge weight
    
    KEdge() : source(""), destination(""), weight(0) {}
    KEdge(const std::string& s, const std::string& d, int w) 
        : source(s), destination(d), weight(w) {}
};

/**
 * MST: Minimum Spanning Tree algorithms
 * -------------------------------------
 * Implements Kruskal's algorithm using the Graph and DisjointSet.
 * Your job is to implement the methods in mst.cpp.
 */
class MST {
public:

    /**
     * kruskal_mst:
     * -----------------
     * Implements Kruskal's algorithm:
     * 1. Create an MST graph and a DisjointSet. Add all vertices
     * from 'g' to both.
     * 2. Collect all unique edges from 'g' (use collect_all_edges).
     * 3. Sort the collected edges by weight (use sort_edges).
     * 4. Iterate the sorted edges.
     * 5. Return the MST graph.
     */
    static Graph* kruskal_mst(const Graph& g);

    /**
     * get_total_weight:
     * -----------------
     * Sum the weights of all edges in the 'mst' graph.
     */
    static int get_total_weight(const Graph& mst);

    // Collect all unique, undirected edges from 'g' into the 'edges' array.
    static void collect_all_edges(const Graph& g, KEdge* edges, int& count);

    // Sorts the 'edges' array (of size 'count') by weight.
    static void sort_edges(KEdge* edges, int count);

    // Standard recursive quicksort implementation.
    static void quick_sort(KEdge* edges, int low, int high);

    // Standard partition function for quicksort.
    static int partition(KEdge* edges, int low, int high);
};

#endif