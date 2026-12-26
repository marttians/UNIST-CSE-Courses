#ifndef STUDENT_DATABASE_H
#define STUDENT_DATABASE_H
#include "student_map.h"
#include "student_ordered_map.h"



class StudentDatabase {// do not change this line
private:
    StudentMap student_map; 
    StudentOrderedMap student_ordered_map;
public:
        
    void add_student(int student_id, int score);

    void update_score(int student_id, int new_score);

    int get_score(int student_id) const;

    int get_student(int score) const;

    void remove_student(int student_id);

    // this returns a 2D integer array = an array of k [student_id, score] pairs.
    int** get_top_k_students(int k);

    int get_rank(int score) const;
    /* add whatever you want*/
};

#endif