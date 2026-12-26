#ifndef VM_FRAME_H
#define VM_FRAME_H

#include <stdbool.h>
#include "threads/thread.h"
#include "threads/palloc.h"  
#include "threads/thread.h"

struct frame_entry {
    void *phys_page; 
    struct thread *own;
    void *user_page; //user virtual address
    bool pinned;
};

void frame_init(void);
void *get_frame(enum palloc_flags flags, void *user_page);
void free_frame(void *kpage);
void frame_unpin(void *kpage);
void vm_lock_acquire(void);
void vm_lock_release(void);


#endif
