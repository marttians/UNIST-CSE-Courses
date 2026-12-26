/* Write your code here */
#include <iostream>
#include <string>
#include <exception>

#include "circular_doubly_linked_list.h"
#include "container_exception.h"

CircularDoublyLinkedList::CircularDoublyLinkedList() {
    sentinel = new Node;
    sentinel->next = sentinel;
    sentinel->prev = sentinel;
}
CircularDoublyLinkedList::~CircularDoublyLinkedList() {
    while (!empty()) {
        remove_front();
    }
    delete sentinel;
}
bool CircularDoublyLinkedList::empty() const {
    return sentinel->next == sentinel && sentinel->prev == sentinel;
}
const std::string& CircularDoublyLinkedList::front() const {
    if (empty()) {
        throw ContainerEmpty("Cannot access front of empty circular deque");
    }
    return sentinel->next->ele;
}

const std::string& CircularDoublyLinkedList::back() const {
    if (empty()) {
        throw ContainerEmpty("Cannot access back of empty circular deque");
    }
    return sentinel->prev->ele;
}

void CircularDoublyLinkedList::add_front(const std::string& e) {
    if (empty()) {
        Node* newNode = new Node;
        newNode->ele = e;
        newNode->next = sentinel;
        newNode->prev = sentinel;
        sentinel->next = newNode;
        sentinel->prev = newNode;
    }
    else {
        Node* newNode = new Node;
        newNode->ele = e;
        newNode->next = sentinel->next;
        newNode->prev = sentinel;
        sentinel->next->prev = newNode;
        sentinel->next = newNode;
    }
}

void CircularDoublyLinkedList::add_back(const std::string& e) {
    if (empty()) {
        Node* newNode = new Node;
        newNode->ele = e;
        newNode->next = sentinel;
        newNode->prev = sentinel;
        sentinel->next = newNode;
        sentinel->prev = newNode;
    }
    else {
        Node* newNode = new Node;
        newNode->ele = e;
        newNode->prev = sentinel->prev;
        newNode->next = sentinel;
        sentinel->prev->next = newNode;
        sentinel->prev = newNode;
    }
}

void CircularDoublyLinkedList::remove_front() {
    if (empty()) {
        throw ContainerEmpty("Cannot remove front of empty circular deque");
    }
    Node* tmp = sentinel->next;
    tmp->next->prev = sentinel;
    sentinel->next = tmp->next;
    delete tmp;
}

void CircularDoublyLinkedList::remove_back() {
    if (empty()) {
        throw ContainerEmpty("Cannot remove back of empty circular deque");
    }
    Node* tmp = sentinel->prev;    
    tmp->prev->next = sentinel;    
    sentinel->prev = tmp->prev;    
    delete tmp;
}

int CircularDoublyLinkedList::size() const {
    if(empty()) return 0;
    int cnt = 0;
    Node* cur = sentinel->next;
    do
    {
        cnt++;
        cur = cur->next;
    } 
    while (cur != sentinel);
    return cnt;
}
