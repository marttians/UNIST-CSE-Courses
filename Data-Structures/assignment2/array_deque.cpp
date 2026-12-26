/* Write your code here */
#include <iostream>
#include <string>
#include <exception>

#include "array_deque.h"
#include "container_exception.h"

ArrayDeque::ArrayDeque(int n) {
    capacity = n;
    data = new std::string[capacity];
    front_idx = 0;
    rear_idx = capacity - 1;
    count = 0;
}

ArrayDeque::~ArrayDeque() {
    delete[] data;
}
bool ArrayDeque::empty() const {
    return count == 0;
}
int ArrayDeque::size() const {
    return count;
}
const std::string& ArrayDeque::front() const {
    if (empty()) {
        throw ContainerEmpty("Cannot access front of empty deque");
    }
    return data[front_idx];
}
const std::string& ArrayDeque::back() const {
    if (empty()) {
        throw ContainerEmpty("Cannot access back of empty deque");
    }
    return data[rear_idx];
}
void ArrayDeque::push_front(const std::string& e) {
    if (count == capacity) {
        resize();
    }
    front_idx = (front_idx - 1 + capacity) % capacity;
    data[front_idx] = e;
    count++;
}
void ArrayDeque::push_back(const std::string& e) {
    if (count == capacity) {
        resize();
    }
    rear_idx = (rear_idx + 1) % capacity;
    data[rear_idx] = e;
    count++;
}
void ArrayDeque::pop_front() {
    if (empty()) {
        throw ContainerEmpty("Cannot pop front of empty deque");
    }
    front_idx = (front_idx + 1) % capacity;
    count--;
}
void ArrayDeque::pop_back() {
    if (empty()) {
        throw ContainerEmpty("Cannot pop back of empty deque");
    }   
    rear_idx = (rear_idx - 1 + capacity) % capacity;
    count--;
}
void ArrayDeque::resize() {
    int new_capacity = capacity * 2;
    std::string* new_data = new std::string[new_capacity];
    for (int i = 0; i < count; i++) {
        new_data[i] = data[(front_idx + i) % capacity];
    }
    delete[] data;
    data = new_data;
    capacity = new_capacity;
    front_idx = 0;
    rear_idx = count - 1;
}
void ArrayDeque::reverse() {
    LinkedStack stack;
    for (int i = 0; i < count; i++) {
        stack.push(data[(front_idx + i) % capacity]);
    }
    for (int i = 0; i < count; i++) {
        data[(front_idx + i) % capacity] = stack.top();
        stack.pop();
    }
}                   
