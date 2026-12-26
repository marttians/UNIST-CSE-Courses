/* Write your code here */
#include <iostream>
#include <string>
#include <exception>

#include "linked_stack.h"
#include "container_exception.h"

LinkedStack::LinkedStack() {
    top_ptr = nullptr;
}
LinkedStack::~LinkedStack() {
    while (!empty()) pop();
}
bool LinkedStack::empty() const {
    return top_ptr == nullptr;
}
const std::string& LinkedStack::top() const {
    if (empty())
        throw ContainerEmpty("Cannot access top of empty stack");
    return top_ptr->data;
}
void LinkedStack::push(const std::string& e) {
    StackNode* newNode = new StackNode;
    newNode->data = e;
    newNode->next = top_ptr;
    top_ptr = newNode;
}
void LinkedStack::pop() {
    if (empty())
        throw ContainerEmpty("Cannot pop of empty stack");
    StackNode* tmp = top_ptr;
    top_ptr = tmp->next;
    delete tmp;
}

int LinkedStack::size() const {
    int cnt = 0;
    StackNode* cur = top_ptr;
    while (cur != nullptr) {
        cnt++;
        cur = cur->next;
    }
    return cnt;
}