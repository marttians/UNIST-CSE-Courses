/* You cannot modify this file */
#ifndef LINKED_STACK_H
#define LINKED_STACK_H

#include <string>

class StackNode {
    std::string data;
    StackNode* next;
    friend class LinkedStack;
};

class LinkedStack {
private:
    StackNode* top_ptr; // Pointer to the top element

public:
    LinkedStack();
    ~LinkedStack();
    bool empty() const;
    const std::string& top() const;
    void push(const std::string& e);
    void pop();
    int size() const;
};

#endif // LINKED_STACK_H
