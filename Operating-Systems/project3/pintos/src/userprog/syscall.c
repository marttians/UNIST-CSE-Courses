#include "userprog/syscall.h"
#include <stdio.h>
#include <string.h>
#include <syscall-nr.h>
#include "threads/interrupt.h"
#include "threads/malloc.h"
#include "threads/palloc.h"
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
#include "vm/frame.h"
#include "vm/page.h"
#include "vm/swap.h"

#define STACK_MAX (8 * 1024 * 1024)
#define STACK_FAULT_MARGIN 32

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
int mmap (int fd, void *addr);
void munmap (int mapid);
void check_string (const char *str);
static void syscall_handler (struct intr_frame *);
static struct mmap_entry *find_mmap_entry (int mapid);
static void munmap_entry (struct mmap_entry *mapping);
struct lock file_lock;

static bool
can_grow_stack (const void *addr)
{
  struct thread *cur = thread_current ();
  uintptr_t fault_addr = (uintptr_t) addr;
  uintptr_t esp = (uintptr_t) cur->user_esp;

  return addr != NULL
         && cur->user_esp != NULL
         && is_user_vaddr (addr)
         && fault_addr < (uintptr_t) PHYS_BASE
         && fault_addr >= (uintptr_t) PHYS_BASE - STACK_MAX
         && fault_addr + STACK_FAULT_MARGIN >= esp;
}

void
syscall_init (void) 
{
  intr_register_int (0x30, 3, INTR_ON, syscall_handler, "syscall");
  lock_init (&file_lock);
}

void check_address(const void* addr) {
   struct thread *cur = thread_current ();

   if (addr == NULL) exit(-1); //check if adress is null
   if (!is_user_vaddr(addr)) exit(-1) ;//check if adress is below PHYS_BASE
   if (pagedir_get_page(cur->pagedir, addr) == NULL
       && spt_lookup (&cur->spt, (void *) addr) == NULL)
     {
       if (can_grow_stack (addr))
         {
           if (!spt_zero (&cur->spt, pg_round_down (addr)))
             exit (-1);
         }
       else
         exit(-1);
     }
}

static void
syscall_handler (struct intr_frame *f) 
{
  thread_current ()->user_esp = f->esp;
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

    case SYS_MMAP:
      check_address (args + 1);
      check_address (args + 2);
      f->eax = mmap ((int) args[1], (void *) args[2]);
      break;

    case SYS_MUNMAP:
      check_address (args + 1);
      munmap ((int) args[1]);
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
  uint8_t *bounce;
  unsigned bytes_written = 0;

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
  if (cur->file_table[fd] == NULL) {
    return -1;
  }

  struct file *f = cur->file_table[fd];

  bounce = malloc (PGSIZE);
  if (bounce == NULL)
    return -1;

  while (bytes_written < size)
    {
      unsigned chunk = size - bytes_written;
      int written;

      if (chunk > PGSIZE)
        chunk = PGSIZE;

      memcpy (bounce, buf + bytes_written, chunk);

      lock_acquire(&file_lock);
      written = file_write(f, bounce, chunk);
      lock_release(&file_lock);

      if (written <= 0)
        break;

      bytes_written += written;
      if ((unsigned) written < chunk)
        break;
    }

  free (bounce);

  return bytes_written;
}

int read (int fd, void *buffer, unsigned size) {
  unsigned i;
  uint8_t *buf = buffer;
  struct thread *cur = thread_current();
  uint8_t *bounce;
  unsigned bytes_read = 0;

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

  if (cur->file_table[fd] == NULL) {
    return -1;
  }
  
  struct file *f = cur->file_table[fd];

  bounce = malloc (PGSIZE);
  if (bounce == NULL)
    return -1;

  while (bytes_read < size)
    {
      unsigned chunk = size - bytes_read;
      int read_cnt;

      if (chunk > PGSIZE)
        chunk = PGSIZE;

      lock_acquire(&file_lock);
      read_cnt = file_read(f, bounce, chunk);
      lock_release(&file_lock);

      if (read_cnt <= 0)
        break;

      memcpy (buf + bytes_read, bounce, read_cnt);

      bytes_read += read_cnt;
      if ((unsigned) read_cnt < chunk)
        break;
    }

  free (bounce);
  return bytes_read;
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
      if (cur->file_table[i] == NULL) //check if slot is empty
        {
          cur->file_table[i] = f;
          return i; 
        }
    }
  lock_acquire(&file_lock);
  file_close(f);
  lock_release(&file_lock);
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

  struct thread *cur = thread_current();
  if (cur->file_table[fd] == NULL) {
    return -1;
  }

  //acquire lock
  lock_acquire(&file_lock);
  int len = file_length(cur->file_table[fd]);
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
  
  struct thread *cur = thread_current();
  if (cur->file_table[fd] == NULL) {
    return;
  }

  lock_acquire(&file_lock);
  file_seek(cur->file_table[fd], position);
  lock_release(&file_lock);
}

unsigned tell(int fd) {
  unsigned pos;

  if (fd < 2 || fd >= 128) {
    return -1;
  }
  
  struct thread *cur = thread_current();
  if (cur->file_table[fd] == NULL) {
    return -1;
  }

  //acquire lock
  lock_acquire(&file_lock);
  pos = file_tell(cur->file_table[fd]);
  lock_release(&file_lock);
  return pos;
}

static struct mmap_entry *
find_mmap_entry (int mapid)
{
  struct thread *cur = thread_current ();
  struct list_elem *e;

  for (e = list_begin (&cur->mmap_list); e != list_end (&cur->mmap_list);
       e = list_next (e))
    {
      struct mmap_entry *mapping = list_entry (e, struct mmap_entry, elem);
      if (mapping->mapid == mapid)
        return mapping;
    }

  return NULL;
}

int
mmap (int fd, void *addr)
{
  struct thread *cur = thread_current ();
  struct file *file;
  struct file *reopened;
  struct mmap_entry *mapping;
  off_t length;
  size_t page_cnt;
  size_t i;
  uint8_t *upage;
  int mapid;

  if (fd < 2 || fd >= 128 || addr == NULL || pg_ofs (addr) != 0)
    return -1;

  file = cur->file_table[fd];
  if (file == NULL)
    return -1;

  lock_acquire (&file_lock);
  length = file_length (file);
  reopened = file_reopen (file);
  lock_release (&file_lock);

  if (length <= 0 || reopened == NULL)
    {
      if (reopened != NULL)
        {
          lock_acquire (&file_lock);
          file_close (reopened);
          lock_release (&file_lock);
        }
      return -1;
    }

  page_cnt = ((size_t) length + PGSIZE - 1) / PGSIZE;

  if ((uintptr_t) addr + page_cnt * PGSIZE < (uintptr_t) addr
      || (uintptr_t) addr + page_cnt * PGSIZE > (uintptr_t) PHYS_BASE)
    {
      lock_acquire (&file_lock);
      file_close (reopened);
      lock_release (&file_lock);
      return -1;
    }

  vm_lock_acquire ();
  for (i = 0; i < page_cnt; i++)
    {
      upage = (uint8_t *) addr + i * PGSIZE;
      if (!is_user_vaddr (upage)
          || spt_lookup (&cur->spt, upage) != NULL
          || pagedir_get_page (cur->pagedir, upage) != NULL)
        {
          vm_lock_release ();
          lock_acquire (&file_lock);
          file_close (reopened);
          lock_release (&file_lock);
          return -1;
        }
    }

  mapping = malloc (sizeof *mapping);
  if (mapping == NULL)
    {
      vm_lock_release ();
      lock_acquire (&file_lock);
      file_close (reopened);
      lock_release (&file_lock);
      return -1;
    }

  mapid = cur->next_mapid++;
  for (i = 0; i < page_cnt; i++)
    {
      size_t page_read_bytes;
      size_t page_zero_bytes;
      struct page_table *entry;

      upage = (uint8_t *) addr + i * PGSIZE;
      page_read_bytes = (size_t) length > i * PGSIZE + PGSIZE
                          ? PGSIZE
                          : (size_t) length - i * PGSIZE;
      page_zero_bytes = PGSIZE - page_read_bytes;

      if (!spt_mmap (&cur->spt, upage, reopened, i * PGSIZE,
                     page_read_bytes, page_zero_bytes, mapid))
        {
          size_t j;
          for (j = 0; j < i; j++)
            {
              entry = spt_delete (&cur->spt, (uint8_t *) addr + j * PGSIZE);
              free (entry);
            }
          free (mapping);
          vm_lock_release ();
          lock_acquire (&file_lock);
          file_close (reopened);
          lock_release (&file_lock);
          return -1;
        }
    }

  mapping->mapid = mapid;
  mapping->file = reopened;
  mapping->addr = addr;
  mapping->length = length;
  mapping->page_cnt = page_cnt;
  list_push_back (&cur->mmap_list, &mapping->elem);
  vm_lock_release ();

  return mapid;
}

static void
munmap_entry (struct mmap_entry *mapping)
{
  struct thread *cur = thread_current ();
  size_t i;

  for (i = 0; i < mapping->page_cnt; i++)
    {
      void *upage = (uint8_t *) mapping->addr + i * PGSIZE;
      struct page_table *entry = spt_lookup (&cur->spt, upage);
      void *kpage;
      bool dirty;

      if (entry == NULL)
        continue;

      kpage = pagedir_get_page (cur->pagedir, upage);
      dirty = entry->dirty;

      if (kpage != NULL)
        {
          dirty = dirty || pagedir_is_dirty (cur->pagedir, upage);
          if (dirty)
            {
              lock_acquire (&file_lock);
              file_write_at (mapping->file, kpage, entry->read_byte,
                             entry->file_offset);
              lock_release (&file_lock);
            }
          pagedir_clear_page (cur->pagedir, upage);
          free_frame (kpage);
        }
      else if (entry->state == PAGE_SWAP && entry->ind_swap != SWAP_SLOT_INVALID)
        {
          if (dirty)
            {
              void *tmp = palloc_get_page (0);
              if (tmp != NULL && swap_in (entry->ind_swap, tmp))
                {
                  lock_acquire (&file_lock);
                  file_write_at (mapping->file, tmp, entry->read_byte,
                                 entry->file_offset);
                  lock_release (&file_lock);
                  entry->ind_swap = SWAP_SLOT_INVALID;
                }
              else
                swap_free (entry->ind_swap);
              if (tmp != NULL)
                palloc_free_page (tmp);
            }
          else
            swap_free (entry->ind_swap);
        }

      entry = spt_delete (&cur->spt, upage);
      free (entry);
    }

  list_remove (&mapping->elem);
  lock_acquire (&file_lock);
  file_close (mapping->file);
  lock_release (&file_lock);
  free (mapping);
}

void
munmap (int mapid)
{
  struct mmap_entry *mapping;

  vm_lock_acquire ();
  mapping = find_mmap_entry (mapid);
  if (mapping != NULL)
    munmap_entry (mapping);
  vm_lock_release ();
}

void
mmap_unmap_all (void)
{
  struct thread *cur = thread_current ();

  vm_lock_acquire ();
  while (!list_empty (&cur->mmap_list))
    {
      struct mmap_entry *mapping;
      mapping = list_entry (list_front (&cur->mmap_list),
                            struct mmap_entry, elem);
      munmap_entry (mapping);
    }
  vm_lock_release ();
}
