/* Write your code here */
#include "disjoint_set.h"
#include <iostream>



DisjointSet::DisjointSet() {
    capacity = 10;
    num_elements = 0;
    elements = new DS_ElementNode*[capacity];
}

DisjointSet::~DisjointSet() {
    for (int i = 0; i < num_elements; ++i) {
        SimpleList* list_ptr = elements[i]->set_ptr;
        bool already_deleted = false;

        for (int j = 0; j < i; ++j) {
            if (elements[j]->set_ptr == list_ptr) {
                already_deleted = true;
                break;
            }
        }
        if (!already_deleted) {
            delete list_ptr;
        }
    }

    for (int i = 0; i < num_elements; ++i) {
        delete elements[i];
    }

    delete[] elements;
}


void DisjointSet::make_set(const std::string& name) {
    if (contains(name)) {
        return; // Element already exists
    }
    if (num_elements == capacity) {
        resize();
    }
    SimpleList* new_list = new SimpleList();
    new_list->add_node(new ListNode(name, nullptr));
    DS_ElementNode* new_element = new DS_ElementNode(name, new_list);
    elements[num_elements++] = new_element;
}

SimpleList* DisjointSet::find(const std::string& name) {
    DS_ElementNode* elem_node = find_element_node(name);
    if (elem_node == nullptr) {
        throw DisjointException("Element not found: " + name);
    }
    return elem_node->set_ptr;
}

void DisjointSet::union_sets(const std::string& v1, const std::string& v2) {
    DS_ElementNode* elem1 = find_element_node(v1);
    DS_ElementNode* elem2 = find_element_node(v2);
    if (elem1 == nullptr || elem2 == nullptr) {
        throw DisjointException("One or both elements not found: " + v1 + ", " + v2);
    }
    SimpleList* set1 = elem1->set_ptr;
    SimpleList* set2 = elem2->set_ptr;
    if (set1 == set2) {
        return; // Already in the same set
    }
    SimpleList* smaller_set;
    SimpleList* larger_set;
    if (set1->size < set2->size) {
        smaller_set = set1;
        larger_set = set2;
    } else {
        smaller_set = set2;
        larger_set = set1;
    }
    ListNode* current = smaller_set->head;

    while (current != nullptr) {
        DS_ElementNode* elem_node = find_element_node(current->name);

        
        elem_node->set_ptr = larger_set; // Update the set pointer
        current = current->next;
    }
    larger_set->append_list(smaller_set);
}

bool DisjointSet::contains(const std::string& name) const {
    return find_element_node(name) != nullptr;
}

DS_ElementNode* DisjointSet::find_element_node(const std::string& name) const {
    for (int i = 0; i < num_elements; ++i) {
        if (elements[i]->name == name) {
            return elements[i];
        }
    }
    return nullptr; // Not found
}

void DisjointSet::resize() {
    capacity *= 2;
    DS_ElementNode** new_elements = new DS_ElementNode*[capacity];
    for (int i = 0; i < num_elements; ++i) {
        new_elements[i] = elements[i];
    }
    delete[] elements;
    elements = new_elements;
}

