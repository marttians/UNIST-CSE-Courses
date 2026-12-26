#ifndef STUDENT_MAP_H
#define STUDENT_MAP_H

class StudentMap { // do not change this line
public:
    struct Node { // do not change this line
        int student_id; // do not change this line
        int score; // do not change this line
        Node* next; 
        /* add whatever you want */
    };

    static const int TABLE_SIZE = 1000; // do not change this line
    Node* hash_map[TABLE_SIZE]; 
    StudentMap();
    int hash_function(int student_id) const;
    
    void add_student(int student_id, int score);
    void update_score(int student_id, int new_score);

    int get_score(int student_id) const;
    void remove_student(int student_id);
    
    ~StudentMap();

    /* add whatever you want */
};

#endif