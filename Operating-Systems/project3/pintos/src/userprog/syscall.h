#ifndef USERPROG_SYSCALL_H
#define USERPROG_SYSCALL_H

#include "threads/synch.h"

extern struct lock file_lock;

void syscall_init (void);
void mmap_unmap_all (void);

#endif /* userprog/syscall.h */
