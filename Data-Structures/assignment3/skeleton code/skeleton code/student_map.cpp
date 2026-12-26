/* add whatever you want*/
#include "student_map.h"
#include <stdexcept>

StudentMap::StudentMap() {
    for(int i=0; i<TABLE_SIZE; i++) {
        hash_map[i] = nullptr;
    }
}

int StudentMap::hash_function(int student_id) const {
    return student_id % TABLE_SIZE;
}

void StudentMap::add_student(int student_id, int score) {
    int val = hash_function(student_id);
    Node* cur = hash_map[val];
    while(cur != nullptr) {
        if(cur->student_id == student_id) {
            cur->score = score;
            return;
        }
        cur = cur->next;
    }
    Node* new_node = new Node();
    new_node->student_id = student_id;
    new_node->score = score;
    new_node->next = hash_map[val];
    hash_map[val] = new_node;
}


void StudentMap::update_score(int student_id, int new_score) {
    int val = hash_function(student_id);
    Node* cur = hash_map[val];
    while(cur != nullptr) {
        if(cur->student_id == student_id) {
            cur->score = new_score;
            return;
        }    
        cur = cur->next;
    }
    throw std::runtime_error("Student ID not found");
}
int StudentMap::get_score(int student_id) const {
    int val = hash_function(student_id);
    Node* cur = hash_map[val];
    while(cur != nullptr) {
        if(cur->student_id == student_id) {
            return cur->score;
        }
        cur = cur->next;
    }
    throw std::runtime_error("Student ID not found");
}

void StudentMap::remove_student(int student_id) {
    int val = hash_function(student_id);
    Node* cur = hash_map[val];
    Node* prev = nullptr;

    while (cur != nullptr) {
        if (cur->student_id == student_id) {
            if (prev == nullptr) {
                hash_map[val] = cur->next;
            } else {
                prev->next = cur->next;
            }
            delete cur;
            return;
        }
        prev = cur;
        cur = cur->next;
    }

    throw std::runtime_error("Student ID not found");
}


StudentMap::~StudentMap() {
    for(int i=0; i<TABLE_SIZE; i++) {
        Node* current = hash_map[i];
        while(current != nullptr) {
            Node* to_delete = current;
            current = current->next;
            delete to_delete;
        }
    }
}
