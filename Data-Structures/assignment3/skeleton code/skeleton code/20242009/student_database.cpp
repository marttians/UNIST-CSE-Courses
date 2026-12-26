#include "student_database.h"
#include <stdexcept>

static void traverse_top_k(StudentOrderedMap::Node* node, int k, int** result, int& count) {
    if (!node || count >= k) return;
    traverse_top_k(node->right, k, result, count);
    if (count < k) {
        result[count][0] = node->student_id;
        result[count][1] = node->score;
        ++count;
    }
    traverse_top_k(node->left, k, result, count);
}

static void rank_dfs(StudentOrderedMap::Node* node, int target,
                     int& rank, int& last_score,
                     bool& has_last, bool& found) {
    if (!node || found) return;
    rank_dfs(node->right, target, rank, last_score, has_last, found);
    if (found) return;
    if (!has_last || node->score != last_score) {
        ++rank;
        last_score = node->score;
        has_last = true;
    }
    if (node->score == target) {
        found = true;
        return;
    }
    rank_dfs(node->left, target, rank, last_score, has_last, found);
}


void StudentDatabase::add_student(int student_id, int score) {
    student_ordered_map.add_student(student_id, score);
    student_map.add_student(student_id, score);
}

void StudentDatabase::update_score(int student_id, int new_score) {
    student_map.update_score(student_id, new_score);
    student_ordered_map.update_score(student_id, new_score);
}

int StudentDatabase::get_score(int student_id) const {
    return student_map.get_score(student_id);
}

int StudentDatabase::get_student(int score) const {
    return student_ordered_map.get_student(score);
}

void StudentDatabase::remove_student(int student_id) {
    student_map.remove_student(student_id);
    student_ordered_map.remove_student(student_id);
}

int** StudentDatabase::get_top_k_students(int k) {
    int** result = new int*[k];
    for (int i = 0; i < k; ++i) {
        result[i] = new int[2];
        result[i][0] = -1;
        result[i][1] = -1;
    }
    int count = 0;
    traverse_top_k(student_ordered_map.root, k, result, count);
    return result;
}

int StudentDatabase::get_rank(int score) const {
    int rank = 0;
    int last_score = 0;
    bool has_last = false;
    bool found = false;
    rank_dfs(student_ordered_map.root, score, rank, last_score, has_last, found);
    if (!found) {
        throw std::runtime_error("Score not found");
    }
    return rank;
}
