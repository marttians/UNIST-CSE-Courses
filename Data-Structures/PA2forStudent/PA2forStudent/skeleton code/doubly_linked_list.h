/* You cannot modify this file */
#ifndef CIRCULAR_DOUBLY_LINKED_LIST_H
#define CIRCULAR_DOUBLY_LINKED_LIST_H

#include <string>

class Node {
    std::string ele;
    Node* prev;
    Node* next;
    friend class CircularDoublyLinkedList;
};

class CircularDoublyLinkedList {
private:
    Node* sentinel; // Single sentinel node for circular structure

public:
    CircularDoublyLinkedList();
    ~CircularDoublyLinkedList();
    bool empty() const;
    const std::string& front() const;
    const std::string& back() const;
    void add_front(const std::string& e);
    void add_back(const std::string& e);
    void remove_front();
    void remove_back();
    int size() const;
};

#endif // CIRCULAR_DOUBLY_LINKED_LIST_Hㅊ
