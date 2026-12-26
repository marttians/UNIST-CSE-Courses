/* You cannot modify this file */
#ifndef ARRAY_DEQUE_H
#define ARRAY_DEQUE_H

#include <string>
#include "linked_stack.h"

class ArrayDeque {
private:
    std::string* data; 
    int capacity; 
    int front_idx; 
    int rear_idx; 
    int count; 

    void resize(); 

public:
    ArrayDeque(int initial_capacity = 10);
    ~ArrayDeque();
    bool empty() const;
    int size() const;
    const std::string& front() const;
    const std::string& back() const;
    void push_front(const std::string& e);
    void push_back(const std::string& e);
    void pop_front();
    void pop_back();
    void reverse(); // Uses LinkedStack for reversal
};

#endif // ARRAY_DEQUE_H