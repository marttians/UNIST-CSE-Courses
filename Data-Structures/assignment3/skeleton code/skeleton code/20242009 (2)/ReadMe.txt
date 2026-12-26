student_map.cpp
----------------
This file implements the hash table using separate chaining. The constructor
initializes all TABLE_SIZE buckets to nullptr. The hash_function returns the
bucket index for a given student_id.

add_student scans the linked list in the correct bucket. If the ID already
exists, its score is updated directly. Otherwise, a new node is created and
inserted at the head of the chain.

update_score and get_score both search the bucket for the given ID. If it
does not exist, they throw std::runtime_error to signal an invalid lookup.

remove_student walks the linked list with a (prev, cur) pointer pair. When the
matching student_id is found, the node is removed from the chain and deleted.
If no match is found, the function throws std::runtime_error.

The destructor iterates through all buckets and deletes every node to prevent
memory leaks.


student_ordered_map.cpp
------------------------
This file implements an ordered binary search tree sorted by (score, student_id).
A helper named create_node is used to allocate a new node with initialized fields.

add_student inserts a new node according to the custom BST ordering. If a node
with the same student_id already exists anywhere in the tree, the function throws
std::runtime_error to avoid duplicate IDs.

update_score removes the old node and reinserts it with the new score so that
the BST ordering remains correct.

get_top_student walks to the rightmost node, which represents the highest score.
If multiple students share the same score, the smallest student_id appears on the
rightmost of that score group.

get_student searches for all nodes with the given score and returns the smallest
student_id among them. If none are found, std::runtime_error is thrown.

find_min is a helper that returns the smallest node in a subtree (leftmost node).

remove_rec is a recursive helper that searches the entire tree for a matching
student_id, since the BST is not ordered by ID. When found, it deletes the node
using standard BST deletion rules. The public remove_student calls this helper
and throws if no node was removed.

delete_nodes deletes the entire tree recursively and is used by the destructor.


student_database.cpp
--------------------
StudentDatabase coordinates StudentMap and StudentOrderedMap to keep data
consistent between both structures.

add_student inserts into the ordered map first. If it succeeds, the student is
also added to the hash map. This keeps both data structures in sync even if an
exception is thrown.

update_score and remove_student call the matching functions in both underlying
structures so that ID-based and score-based data remain consistent.

get_score uses StudentMap for fast lookup by ID. get_student uses
StudentOrderedMap to find a student by score.

get_top_k_students allocates a k×2 array and fills it using a reverse in-order
traversal. This traversal (right, node, left) naturally returns students in
descending score order. Entries beyond the number of available students are
left as {-1, -1}.

get_rank uses a reverse in-order traversal to count distinct score levels.
The highest score has rank 1, the next distinct score has rank 2, and so on.
If the target score is not found, the function throws std::runtime_error.
