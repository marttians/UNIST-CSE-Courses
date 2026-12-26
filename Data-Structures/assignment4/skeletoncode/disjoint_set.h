#ifndef DISJOINT_SET_H
#define DISJOINT_SET_H

#include "simple_list.h" // Provided list implementation
#include "exception.h"
#include <string>

/**
 * DS_ElementNode: Represents an "element" (e.g., a Vertex).
 * (This struct is provided and used by SimpleList).
 */
struct DS_ElementNode {
    std::string name;    // The element's unique name
    SimpleList* set_ptr; // Pointer to the Set (list header) it belongs to

    DS_ElementNode() : name(""), set_ptr(nullptr) {}
    DS_ElementNode(const std::string& n, SimpleList* s) : name(n), set_ptr(s) {}
};

/**
 * DisjointSet: Union–Find (List-based Partition)
 * ---------------------------------------------------
 * Implements the List-based Partition.
 * Your job is to implement these methods in disjoint_set.cpp.
 */
class DisjointSet {
public:
    DisjointSet();
    ~DisjointSet();

    // Creates a new singleton set (a new SimpleList) containing 'name'.
    // (If 'name' already exists, do nothing).
    void make_set(const std::string& name);

    // Returns the representative (SimpleList*) of the set containing 'name'.
    // (Throws DisjointException if 'name' is not found).
    SimpleList* find(const std::string& name);

    // Merges the two sets containing v1 and v2 using 'Union by Size'.
    // (If v1 and v2 are already in the same set, do nothing).
    // (This must update all element pointers in the smaller list).
    void union_sets(const std::string& v1, const std::string& v2);

    // Returns true if an element 'name' exists in the structure.
    bool contains(const std::string& name) const;

private:
    // A dynamic array storing pointers to all "elements".
    DS_ElementNode** elements; 
    int num_elements;
    int capacity; // Initial capacity should be 10

    // Finds the DS_ElementNode* for a given 'name' (O(N) linear search).
    // Returns nullptr if not found.
    DS_ElementNode* find_element_node(const std::string& name) const;
    
    // Doubles the capacity of the 'elements' array.
    void resize();
};

#endif