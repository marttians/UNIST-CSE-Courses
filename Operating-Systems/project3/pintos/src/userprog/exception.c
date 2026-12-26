#include "userprog/exception.h"
#include <inttypes.h>
#include <stdio.h>
#include "userprog/gdt.h"
#include "threads/interrupt.h"
#include "threads/thread.h"

#include "vm/page.h"
#include "vm/frame.h"
#include "threads/palloc.h"
#include "filesys/file.h"
#include <string.h>
#include <userprog/pagedir.h>
#include "userprog/syscall.h"
#include "vm/swap.h"
/* Number of page faults processed. */
static long long page_fault_cnt;

static void kill (struct intr_frame *);
static void page_fault (struct intr_frame *);

#define STACK_MAX (8 * 1024 * 1024)
#define STACK_FAULT_MARGIN 32

static bool
is_stack_growth (void *fault_addr, void *esp)
{
  uintptr_t addr = (uintptr_t) fault_addr;
  uintptr_t stack_pointer = (uintptr_t) esp;

  return fault_addr != NULL
         && esp != NULL
         && is_user_vaddr (fault_addr)
         && addr < (uintptr_t) PHYS_BASE
         && addr >= (uintptr_t) PHYS_BASE - STACK_MAX
         && addr + STACK_FAULT_MARGIN >= stack_pointer;
}

/* Registers handlers for interrupts that can be caused by user
   programs.

   In a real Unix-like OS, most of these interrupts would be
   passed along to the user process in the form of signals, as
   described in [SV-386] 3-24 and 3-25, but we don't implement
   signals.  Instead, we'll make them simply kill the user
   process.

   Page faults are an exception.  Here they are treated the same
   way as other exceptions, but this will need to change to
   implement virtual memory.

   Refer to [IA32-v3a] section 5.15 "Exception and Interrupt
   Reference" for a description of each of these exceptions. */
void
exception_init (void) 
{
  /* These exceptions can be raised explicitly by a user program,
     e.g. via the INT, INT3, INTO, and BOUND instructions.  Thus,
     we set DPL==3, meaning that user programs are allowed to
     invoke them via these instructions. */
  intr_register_int (3, 3, INTR_ON, kill, "#BP Breakpoint Exception");
  intr_register_int (4, 3, INTR_ON, kill, "#OF Overflow Exception");
  intr_register_int (5, 3, INTR_ON, kill,
                     "#BR BOUND Range Exceeded Exception");

  /* These exceptions have DPL==0, preventing user processes from
     invoking them via the INT instruction.  They can still be
     caused indirectly, e.g. #DE can be caused by dividing by
     0.  */
  intr_register_int (0, 0, INTR_ON, kill, "#DE Divide Error");
  intr_register_int (1, 0, INTR_ON, kill, "#DB Debug Exception");
  intr_register_int (6, 0, INTR_ON, kill, "#UD Invalid Opcode Exception");
  intr_register_int (7, 0, INTR_ON, kill,
                     "#NM Device Not Available Exception");
  intr_register_int (11, 0, INTR_ON, kill, "#NP Segment Not Present");
  intr_register_int (12, 0, INTR_ON, kill, "#SS Stack Fault Exception");
  intr_register_int (13, 0, INTR_ON, kill, "#GP General Protection Exception");
  intr_register_int (16, 0, INTR_ON, kill, "#MF x87 FPU Floating-Point Error");
  intr_register_int (19, 0, INTR_ON, kill,
                     "#XF SIMD Floating-Point Exception");

  /* Most exceptions can be handled with interrupts turned on.
     We need to disable interrupts for page faults because the
     fault address is stored in CR2 and needs to be preserved. */
  intr_register_int (14, 0, INTR_OFF, page_fault, "#PF Page-Fault Exception");
}

/* Prints exception statistics. */
void
exception_print_stats (void) 
{
  printf ("Exception: %lld page faults\n", page_fault_cnt);
}

/* Handler for an exception (probably) caused by a user process. */
static void
kill (struct intr_frame *f) 
{
  /* This interrupt is one (probably) caused by a user process.
     For example, the process might have tried to access unmapped
     virtual memory (a page fault).  For now, we simply kill the
     user process.  Later, we'll want to handle page faults in
     the kernel.  Real Unix-like operating systems pass most
     exceptions back to the process via signals, but we don't
     implement them. */
     
  /* The interrupt frame's code segment value tells us where the
     exception originated. */
  switch (f->cs)
    {
    case SEL_UCSEG:
      /* User's code segment, so it's a user exception, as we
         expected.  Kill the user process.  */
      printf ("%s: dying due to interrupt %#04x (%s).\n",
              thread_name (), f->vec_no, intr_name (f->vec_no));
      intr_dump_frame (f);
      thread_exit (); 

    case SEL_KCSEG:
      /* Kernel's code segment, which indicates a kernel bug.
         Kernel code shouldn't throw exceptions.  (Page faults
         may cause kernel exceptions--but they shouldn't arrive
         here.)  Panic the kernel to make the point.  */
      intr_dump_frame (f);
      PANIC ("Kernel bug - unexpected interrupt in kernel"); 

    default:
      /* Some other code segment?  Shouldn't happen.  Panic the
         kernel. */
      printf ("Interrupt %#04x (%s) in unknown segment %04x\n",
             f->vec_no, intr_name (f->vec_no), f->cs);
      thread_exit ();
    }
}

/* Page fault handler.  This is a skeleton that must be filled in
   to implement virtual memory.  Some solutions to project 2 may
   also require modifying this code.

   At entry, the address that faulted is in CR2 (Control Register
   2) and information about the fault, formatted as described in
   the PF_* macros in exception.h, is in F's error_code member.  The
   example code here shows how to parse that information.  You
   can find more information about both of these in the
   description of "Interrupt 14--Page Fault Exception (#PF)" in
   [IA32-v3a] section 5.15 "Exception and Interrupt Reference". */
static void
page_fault (struct intr_frame *f) 
{
   bool not_present;  /* True: not-present page, false: writing r/o page. */
   bool write;        /* True: access was write, false: access was read. */
   bool user;         /* True: access by user, false: access by kernel. */
   void *fault_addr;  /* Fault address. */

   /* Obtain faulting address, the virtual address that was
      accessed to cause the fault.  It may point to code or to
      data.  It is not necessarily the address of the instruction
      that caused the fault (that's f->eip).
      See [IA32-v2a] "MOV--Move to/from Control Registers" and
      [IA32-v3a] 5.15 "Interrupt 14--Page Fault Exception
      (#PF)". */
   asm ("movl %%cr2, %0" : "=r" (fault_addr));

   /* Turn interrupts back on (they were only off so that we could
      be assured of reading CR2 before it changed). */
   intr_enable ();

   /* Count page faults. */
   page_fault_cnt++;

   /* Determine cause. */
   not_present = (f->error_code & PF_P) == 0;
   write = (f->error_code & PF_W) != 0;
   user = (f->error_code & PF_U) != 0;

   if (!not_present) {
      printf("%s: exit(-1)\n", thread_current()->name);
      thread_exit();
   }

   vm_lock_acquire();

   struct sup_page_table *spt = &thread_current()->spt;
   struct page_table *entry = spt_lookup(spt, fault_addr); //pointer to sup page table

   if (entry==NULL) { //address not known to system
      void *esp = user ? f->esp : thread_current()->user_esp;

      if (is_stack_growth(fault_addr, esp)) {
         if (!spt_zero(spt, pg_round_down(fault_addr))) {
            vm_lock_release();
            printf("%s: exit(-1)\n", thread_current()->name);
            thread_exit();
         }
         entry = spt_lookup(spt, fault_addr);
      }

      if (entry == NULL) {
         vm_lock_release();
         printf("%s: exit(-1)\n", thread_current()->name);
         thread_exit();
      }
   }

   if (write&& !entry->writable) { //write violation
      vm_lock_release();
      printf("%s: exit(-1)\n", thread_current()->name);
      thread_exit();
   }


   void *phys_page = get_frame(PAL_USER, entry->user_page);
   if (phys_page==NULL) {
      vm_lock_release();
      printf("%s: exit(-1)\n", thread_current()->name);
      thread_exit();
   }

   if (entry->state == PAGE_LAZY || entry->state == MMAP_PAGE) {
      // Fetch from file
      lock_acquire(&file_lock);
      int read_bytes = file_read_at(entry->file, phys_page, entry->read_byte, entry->file_offset);
      lock_release(&file_lock);
      if (read_bytes != (int)entry->read_byte) {  //mismtach in number of bytes read
         free_frame(phys_page);
         vm_lock_release();
         printf("%s: exit(-1)\n", thread_current()->name);
         thread_exit();
      }
      memset(phys_page+ entry->read_byte, 0, entry->zero_byte); //fill out remaining empty space with 0
   } 
   else if (entry->state == PAGE_ZERO) {
      // Simply clear the frame
      memset(phys_page, 0, PGSIZE);
   }
   else if (entry->state == PAGE_SWAP) {
      if (!swap_in(entry->ind_swap, phys_page)) {
         free_frame(phys_page);
         vm_lock_release();
         printf("%s: exit(-1)\n", thread_current()->name);
         thread_exit();
      }
      entry->ind_swap = SWAP_SLOT_INVALID;
   }

   if (!pagedir_set_page(thread_current()->pagedir, entry->user_page, phys_page, entry->writable)) { //if virtual page mapped to physical page
      free_frame(phys_page);
      vm_lock_release();
      printf("%s: exit(-1)\n", thread_current()->name);
      thread_exit();
   }
   frame_unpin(phys_page);
   vm_lock_release();

   /* Successfully resolved the fault. Return so the CPU can retry the instruction! */
   return;
}
