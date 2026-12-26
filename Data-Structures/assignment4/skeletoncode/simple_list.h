#ifndef SIMPLE_LIST_H
#define SIMPLE_LIST_H

#include <string>

// (Forward Declaration)
// DS_ElementNode is the struct that represents the "element" itself.
// It will be defined in disjoint_set.h.
struct DS_ElementNode; 

/**
 * ListNode: An individual node within a SimpleList.
 * - 'elem_ptr' points back to the "element" (DS_ElementNode)
 * that "owns" this list node. This allows the element
 * to know which list it is in.
 */
struct ListNode {
    std::string name;       // The name of the element this node represents
    ListNode* next;         // Next node in the list
    DS_ElementNode* elem_ptr; // Pointer back to the main element node

    ListNode(const std::string& n, DS_ElementNode* e) 
        : name(n), next(nullptr), elem_ptr(e) {}
};

/**
 * SimpleList: A simple linked list representing a Set (a partition).
 * - This acts as the "header" for a set.
 * - In a union operation, nodes from the smaller list
 * will be appended to the larger list.
 */
class SimpleList {
public:
    ListNode* head; // First node in the list
    ListNode* tail; // Last node in the list
    int size;       // Number of nodes in the list

    SimpleList();
    ~SimpleList();

    // Adds a new node to the end of the list.
    void add_node(ListNode* node);

    // Appends the 'other' list to the end of this list in O(1).
    // Also updates the size of this list.
    void append_list(SimpleList* other);
};

#endif