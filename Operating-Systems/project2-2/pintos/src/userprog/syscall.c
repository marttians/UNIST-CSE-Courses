#include "userprog/syscall.h"
#include <stdio.h>
#include <syscall-nr.h>
#include "threads/interrupt.h"
#include "threads/thread.h"
#include "threads/vaddr.h"
#include "userprog/pagedir.h"
#include "lib/kernel/console.h"
#include "devices/input.h"
#include "filesys/filesys.h"
#include "filesys/file.h"
#include "threads/synch.h"
#include "userprog/exception.h"
#include "userprog/process.h"
int write (int fd, const void *buffer, unsigned size);
int read (int fd, void *buffer, unsigned size);
void exit (int status);
int open (const char *file_name);
void close (int fd);
int filesize (int fd);
void seek (int fd, unsigned position);
unsigned tell (int fd);
bool create (const char *file, unsigned initial_size);
bool remove(const char *file);
void check_string (const char *str);
static void syscall_handler (struct intr_frame *);
struct lock file_lock;

struct file_openclose {
  struct file *file;
  tid_t own_by;
};

struct file_openclose file_table[128];
void
syscall_init (void) 
{
  intr_register_int (0x30, 3, INTR_ON, syscall_handler, "syscall");
  lock_init (&file_lock);
}

void check_address(const void* addr) {
   if (addr == NULL) exit(-1); //check if adress is null
   if (!is_user_vaddr(addr)) exit(-1) ;//check if adress is below PHYS_BASE
   if (pagedir_get_page(thread_current()->pagedir, addr) == NULL)  //check if the page exists
     exit(-1);
}

static void
syscall_handler (struct intr_frame *f) 
{
  check_address (f->esp);

  uint32_t *args = (uint32_t *) f->esp;

  switch (args[0])
    {
    case SYS_WRITE:
      check_address (args + 1);
      check_address (args + 2);
      check_address (args + 3);
      f->eax = write (args[1], (const void *) args[2], args[3]);
      break;

    case SYS_EXIT:
      check_address (args + 1);
      exit ((int) args[1]);
      break;

    case SYS_EXEC:
      check_address (args + 1);
      check_string ((const char *) args[1]);
      f->eax = process_execute ((const char *) args[1]);
      break;

    case SYS_WAIT:
      check_address (args + 1);
      f->eax = process_wait ((tid_t) args[1]);
      break;

    case SYS_CREATE:
      check_address (args + 1);
      check_address (args + 2);
      check_string ((const char *) args[1]);
      f->eax = create ((const char *) args[1], (unsigned) args[2]);
      break;

    case SYS_OPEN:
      check_address (args + 1);
      f->eax = open ((const char *) args[1]);
      break;

    case SYS_CLOSE:
      check_address (args + 1);
      close((int)args[1]);
      break;

    case SYS_READ:
      check_address (args + 1);
      check_address (args + 2);
      check_address (args + 3);
      f->eax = read ((int) args[1], (void *) args[2], (unsigned) args[3]);
      break;

    case SYS_FILESIZE:
      check_address (args + 1);
      f->eax = filesize ((int) args[1]);
      break;

    case SYS_REMOVE:
      check_address (args + 1);
      f->eax = remove ((const char *) args[1]);
      break;

    case SYS_SEEK:
      check_address (args + 1);
      check_address (args + 2);
      seek ((int) args[1], (unsigned) args[2]);
      break;

    case SYS_TELL:
      check_address (args + 1);
      f->eax = tell ((int) args[1]);
      break;

    default:
      exit (-1);
    }
}
int
write (int fd, const void *buffer, unsigned size)
{
  unsigned i;
  const uint8_t *buf = buffer;

  if (size == 0)
    return 0;

  for (i = 0; i < size; i++)
    check_address (buf + i);

  if (fd == 1)
    {
      putbuf (buffer, size);
      return size;
    }

  //this part is same as in open()
  if (fd == 0) {
    return -1;
  }

  if (fd < 0 || fd >= 128) {
    return -1;
  }
  struct thread *cur = thread_current();
  if (file_table[fd].file == NULL) {
    return -1;
  }

  struct file *f = file_table[fd].file;


  lock_acquire(&file_lock);
  int bytes_written = file_write(f, buffer, size);
  lock_release(&file_lock);

  return bytes_written;
}

int read (int fd, void *buffer, unsigned size) {
  unsigned i;
  uint8_t *buf = buffer;
  struct thread *cur = thread_current();

  if (size==0)
    return 0;
  
  for (i = 0; i < size; i++)
    check_address (buf + i);
  
  if (fd == 0) {
    for (i = 0; i < size; i++) {
      buf[i] = input_getc();
    }
    return size;
  }

  if (fd == 1)  return -1;

  //acquire lock
  if (fd < 0 || fd >= 128)
    return -1;

  if (file_table[fd].file == NULL) {
    return -1;
  }
  
  struct file *f = file_table[fd].file;
  
  lock_acquire(&file_lock);
  int num_bytes_read = file_read(f, buffer, size);
  lock_release(&file_lock);

  return num_bytes_read;
}

void exit (int status)  {
  struct thread *cur = thread_current();
  cur->exit_status = status;
  printf("%s: exit(%d)\n", cur->name, status);
  thread_exit();
}

void
check_string (const char *str)
{
  if (str == NULL)
    exit (-1);

  while (true)
    {
      check_address (str);
      if (*str == '\0')
        break;
      str++;
    }
}


bool
create (const char *file, unsigned initial_size)
{
  check_string (file);

  if (file[0] == '\0' || file == NULL)
    return false;

  lock_acquire(&file_lock);
  bool success = filesys_create(file, initial_size);
  lock_release(&file_lock);

  return success;
}

int open(const char *file_name) {
  check_string(file_name);

  lock_acquire(&file_lock);
  struct file *f = filesys_open(file_name);
  lock_release(&file_lock);

  if (f==NULL)
    return -1;
  size_t i;
  struct thread *cur = thread_current();
  for ( i = 2; i < 128; i++) 
    {
      if (file_table[i].file == NULL) //check if slot is empty
        {
          file_table[i].file = f;
          file_table[i].own_by = thread_current()->tid;
          return i; 
        }
    }
  file_close(f);
  return -1;

  
}

void close(int fd) {
  if (fd <2 || fd >= 128)
    return;
  struct thread *cur = thread_current();
  if (cur->file_table[fd] != NULL) { //still opened file
    lock_acquire(&file_lock);
    file_close(cur->file_table[fd]);
    lock_release(&file_lock);
    cur->file_table[fd] = NULL;
  }
}

int filesize(int fd) {
  if (fd < 2 || fd >= 128) {
    return -1;
  }

  if (file_table[fd].file == NULL) {
    return -1;
  }

  //acquire lock
  lock_acquire(&file_lock);
  int len = file_length(file_table[fd].file);
  lock_release(&file_lock);
  return len;
}

bool remove (const char *file) {
  check_string(file);

  //acquire lock
  lock_acquire(&file_lock);
  bool rem = filesys_remove(file);
  lock_release(&file_lock);

  return rem;
}

void seek (int fd, unsigned position) {
  if (fd < 2 || fd >= 128) {
    return; 
  }
  
  if (file_table[fd].file == NULL) {
    return;
  }

  lock_acquire(&file_lock);
  file_seek(file_table[fd].file, position);
  lock_release(&file_lock);
}

unsigned tell(int fd) {
  unsigned pos;

  if (fd < 2 || fd >= 128) {
    return -1;
  }
  
  if (file_table[fd].file == NULL) {
    return -1;
  }

  //acquire lock
  lock_acquire(&file_lock);
  pos = file_tell(file_table[fd].file);
  lock_release(&file_lock);
  return pos;
}
