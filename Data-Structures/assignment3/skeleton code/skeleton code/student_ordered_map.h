#ifndef STUDENT_ORDERED_MAP_H
#define STUDENT_ORDERED_MAP_H

class StudentOrderedMap { // do not change this line
public:
    struct Node { // do not change this line
        int student_id; // do not change this line
        int score; // do not change this line
        Node* left; // do not change this line
        Node* right; // do not change this line
        bool operator < (const Node& other) const {
            return (this->score < other.score || (this->score == other.score && this->student_id > other.student_id));
        }
        /* add whatever you want */
    };
    
public:
    Node* root;
    StudentOrderedMap();

    void add_student(int student_id, int score);

    void update_score(int student_id, int new_score);

    int get_student(int score) const;

    int get_top_student() const;

    void remove_student(int student_id);

    void delete_nodes(Node* node);

    ~StudentOrderedMap();
};

#endif