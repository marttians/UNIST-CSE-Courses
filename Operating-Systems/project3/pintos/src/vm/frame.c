#include "vm/frame.h"
#include "threads/palloc.h"
#include "threads/synch.h"
#include "threads/vaddr.h"
#include "userprog/pagedir.h"
#include "vm/page.h"
#include "vm/swap.h"
#include <string.h>


static struct frame_entry f_table[1024];
static struct lock frame_lock;
static struct lock vm_lock;
static size_t num_frames;
static size_t clock_hand;

static void *
evict_frame (void *user_page)
{
    size_t scanned;

    for (scanned = 0; scanned < num_frames * 2; scanned++) {
        struct frame_entry *frame = &f_table[clock_hand];
        clock_hand = (clock_hand + 1) % num_frames;

        if (frame->phys_page == NULL || frame->own == NULL
            || frame->own->pagedir == NULL || frame->user_page == NULL)
            continue;

        if (frame->pinned)
            continue;

        if (pagedir_is_accessed(frame->own->pagedir, frame->user_page)) {
            pagedir_set_accessed(frame->own->pagedir, frame->user_page, false);
            continue;
        }

        struct page_table *entry = spt_lookup(&frame->own->spt, frame->user_page);
        if (entry == NULL)
            continue;

        entry->dirty = entry->dirty
            || pagedir_is_dirty(frame->own->pagedir, frame->user_page);
        pagedir_clear_page(frame->own->pagedir, frame->user_page);
        entry->ind_swap = swap_out(frame->phys_page);
        entry->state = PAGE_SWAP;

        frame->own = thread_current();
        frame->user_page = user_page;
        frame->pinned = true;
        return frame->phys_page;
    }

    return NULL;
}

void frame_init(void) {
    lock_init(&frame_lock);
    lock_init(&vm_lock);
    size_t i;
    for ( i = 0; i < 1024; i++) {
        f_table[i].phys_page = NULL;
        f_table[i].own = NULL;
        f_table[i].user_page = NULL;
        f_table[i].pinned = false;
    }
    num_frames = 1024;
    clock_hand = 0;
}

void *get_frame(enum palloc_flags flags, void *user_page) {
    // Only user pages
    if (!(flags & PAL_USER) || user_page == NULL) return NULL;
    
    size_t i;
    lock_acquire(&frame_lock);
    
    void *p_page = palloc_get_page(flags);
    if (p_page == NULL) {  // NEED TO IMPLEMENT EVICTION
        p_page = evict_frame(user_page);
        if (p_page != NULL && (flags & PAL_ZERO))
            memset(p_page, 0, PGSIZE);
        lock_release(&frame_lock);
        return p_page; 
    }
    // Find a free frame
    for (i = 0; i < num_frames; i++) {
        if (f_table[i].phys_page == NULL) {
            f_table[i].phys_page = p_page; //allocate frame from the selected user page
            f_table[i].own = thread_current();
            f_table[i].user_page = user_page;
            f_table[i].pinned = true;
            
            lock_release(&frame_lock);
            return p_page;
        }
    }

    palloc_free_page(p_page);
    lock_release(&frame_lock);
    return NULL; 
}

void free_frame(void *kpage) {
    lock_acquire(&frame_lock);
    size_t i;
    for ( i = 0; i < num_frames; i++) {
        if (f_table[i].phys_page == kpage) {
            f_table[i].phys_page = NULL;
            f_table[i].own = NULL;
            f_table[i].user_page = NULL;
            f_table[i].pinned = false;
            palloc_free_page(kpage);
            break;
        }
    }
    lock_release(&frame_lock);
}

void
frame_unpin(void *kpage)
{
    size_t i;

    if (kpage == NULL)
        return;

    lock_acquire(&frame_lock);
    for (i = 0; i < num_frames; i++) {
        if (f_table[i].phys_page == kpage) {
            f_table[i].pinned = false;
            break;
        }
    }
    lock_release(&frame_lock);
}

void
vm_lock_acquire(void)
{
    lock_acquire(&vm_lock);
}

void
vm_lock_release(void)
{
    lock_release(&vm_lock);
}
