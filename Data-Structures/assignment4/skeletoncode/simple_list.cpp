#include "simple_list.h"

SimpleList::SimpleList() : head(nullptr), tail(nullptr), size(0) {}

SimpleList::~SimpleList() {
    // Delete all nodes in this list
    ListNode* current = head;
    while (current != nullptr) {
        ListNode* temp = current;
        current = current->next;
        delete temp;
    }
}

void SimpleList::add_node(ListNode* node) {
    if (head == nullptr) {
        head = node;
        tail = node;
    } else {
        tail->next = node;
        tail = node;
    }
    size++;
}

/**
 * append_list(other):
 * Appends all nodes from 'other' to the end of 'this' list.
 * This operation is O(1) as it only manipulates head/tail pointers.
 * The 'other' list is left empty (its ownership is transferred).
 */
void SimpleList::append_list(SimpleList* other) {
    if (other->head == nullptr) {
        return; // Nothing to append
    }
    if (this->head == nullptr) {
        // 'this' list is empty, so just take 'other's list
        this->head = other->head;
        this->tail = other->tail;
    } else {
        // Append 'other's head to 'this' tail
        this->tail->next = other->head;
        this->tail = other->tail; // Update tail
    }
    
    this->size += other->size;

    // Clear the 'other' list as it's now part of 'this'
    other->head = nullptr;
    other->tail = nullptr;
    other->size = 0;
}