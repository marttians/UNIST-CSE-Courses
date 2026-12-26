/* add whatever you want*/
#include "student_ordered_map.h"
#include <stdexcept>

StudentOrderedMap::StudentOrderedMap() {
    root = nullptr;
}

static StudentOrderedMap::Node* create_node(int student_id, int score) {
    StudentOrderedMap::Node* node = new StudentOrderedMap::Node;
    node->student_id = student_id;
    node->score = score;
    node->left = nullptr;
    node->right = nullptr;
    return node;
}

void StudentOrderedMap::add_student(int student_id, int score) {
    if (root == nullptr) {
        root = create_node(student_id, score);
        return;
    }
    StudentOrderedMap::Node* cur = root;
    while (cur != nullptr) {
        if (cur->student_id == student_id) {
            throw std::runtime_error("Student already exists");
        }
        if (create_node(student_id, score)->operator<(*cur)) {
            if (cur->left == nullptr) {
                cur->left = create_node(student_id, score);
                return;
            }
            cur = cur->left;
        } else {
            if (cur->right == nullptr) {
                cur->right = create_node(student_id, score);
                return;
            }
            cur = cur->right;
        }
    }
}

void StudentOrderedMap::update_score(int student_id, int new_score) {
    remove_student(student_id);
    add_student(student_id, new_score);
}

int StudentOrderedMap::get_top_student() const {
    if (root == nullptr) {
        throw std::runtime_error("Empty map");
    }
    Node* cur = root;
    while (cur->right != nullptr) {
        cur = cur->right;
    }
    return cur->student_id;
}

int StudentOrderedMap::get_student(int score) const {
    Node* cur = root;
    Node* best = nullptr;
    while (cur != nullptr) {
        if (score < cur->score) {
            cur = cur->left;
        } else if (score > cur->score) {
            cur = cur->right;
        } else {
            if (best == nullptr || cur->student_id < best->student_id) {
                best = cur;
            }
            cur = cur->right;
        }
    }
    if (best == nullptr) {
        throw std::runtime_error("Score not found");
    }
    return best->student_id;
}

static StudentOrderedMap::Node* find_min(StudentOrderedMap::Node* node) {
    StudentOrderedMap::Node* cur = node;
    while (cur->left != nullptr) {
        cur = cur->left;
    }
    return cur;
}

static StudentOrderedMap::Node* remove_rec(StudentOrderedMap::Node* node, int student_id, bool& found) {
    if (node == nullptr) return nullptr;
    if (node->student_id == student_id) {
        found = true;
        if (node->left == nullptr) {
            StudentOrderedMap::Node* r = node->right;
            delete node;
            return r;
        } else if (node->right == nullptr) {
            StudentOrderedMap::Node* l = node->left;
            delete node;
            return l;
        } else {
            StudentOrderedMap::Node* succ = find_min(node->right);
            node->student_id = succ->student_id;
            node->score = succ->score;
            bool dummy = false;
            node->right = remove_rec(node->right, succ->student_id, dummy);
            return node;
        }
    }
    node->left = remove_rec(node->left, student_id, found);
    if (!found) {
        node->right = remove_rec(node->right, student_id, found);
    }
    return node;
}

void StudentOrderedMap::remove_student(int student_id) {
    bool found = false;
    root = remove_rec(root, student_id, found);
    if (!found) {
        throw std::runtime_error("Student not found");
    }
}

void StudentOrderedMap::delete_nodes(Node* node) {
    if (node != nullptr) {
        delete_nodes(node->left);
        delete_nodes(node->right);
        delete node;
    }
}

StudentOrderedMap::~StudentOrderedMap() {
    delete_nodes(root);
}
