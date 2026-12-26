#include "vm/page.h"
#include "threads/malloc.h"
#include "threads/thread.h"
#include "threads/vaddr.h"
#include "userprog/pagedir.h"
#include "vm/frame.h"
#include "vm/swap.h"

#define SPT_INITIAL_CAPACITY 36

static bool
spt_reserve_slot (struct sup_page_table *spt)
{
    if (spt->capacity == 0) {
        spt->capacity = SPT_INITIAL_CAPACITY;
        spt->entries = malloc(sizeof *spt->entries * spt->capacity);
        return spt->entries != NULL;
    }

    if (spt->count < spt->capacity)
        return true;

    spt->capacity *= 2;
    spt->entries = realloc(spt->entries, sizeof *spt->entries * spt->capacity);
    return spt->entries != NULL;
}

void sup_pt_init(struct sup_page_table *spt) {
    spt->capacity = SPT_INITIAL_CAPACITY;
    spt->count = 0;
    spt->entries = malloc(sizeof(struct page_table *) * spt->capacity);
}

struct page_table *spt_lookup(struct sup_page_table *spt, void *upage) {
    if (spt == NULL || spt->entries == NULL)
        return NULL;

    void *ind = pg_round_down(upage); //locate the page that faulted
    size_t i;
    for (i=0;i<spt->count;i++) {
        if (spt->entries[i]->user_page == ind ) {
            return spt->entries[i]; //use the supplemental page table entry to locate the data that goes in the page
        }
    }
    return NULL;
}

bool spt_lazy(struct sup_page_table *spt, void *upage, struct file *file, off_t offset, size_t read_byte, size_t zero_byte, bool is_writable) {
    if (spt_lookup(spt, upage) != NULL) //check if virtual address already matched to sth else
        return false;

    if (!spt_reserve_slot(spt))
        return false;

    struct page_table *entry = malloc(sizeof(struct page_table)); //tracking block for demand loaded page
    if (entry == NULL) return false;

    entry->user_page = pg_round_down(upage);
    entry->state = PAGE_LAZY; //set the page is not in memory, will be demmand loaded
    //save the metadata
    entry->file = file;
    entry->file_offset = offset;
    entry->read_byte = read_byte;
    entry->zero_byte = zero_byte;
    entry->ind_swap = (size_t) -1;
    entry->mapid = -1;
    entry->dirty = false;
    entry->writable = is_writable;

    spt->entries[spt->count++] = entry; //save to table list
    return true;
}

bool spt_mmap(struct sup_page_table *spt, void *upage,
              struct file *file, off_t offset, size_t read_byte,
              size_t zero_byte, int mapid) {
    if (spt_lookup(spt, upage) != NULL)
        return false;

    if (!spt_reserve_slot(spt))
        return false;

    struct page_table *entry = malloc(sizeof(struct page_table));
    if (entry == NULL) return false;

    entry->user_page = pg_round_down(upage);
    entry->state = MMAP_PAGE;
    entry->file = file;
    entry->file_offset = offset;
    entry->read_byte = read_byte;
    entry->zero_byte = zero_byte;
    entry->ind_swap = (size_t) -1;
    entry->mapid = mapid;
    entry->dirty = false;
    entry->writable = true;

    spt->entries[spt->count++] = entry;
    return true;
}

bool spt_zero(struct sup_page_table *spt, void *upage) {
    if (spt_lookup(spt, upage) != NULL) //check if virtual address already matched to sth else
        return false;

    if (!spt_reserve_slot(spt))
        return false;

    struct page_table *entry = malloc(sizeof(struct page_table)); //tracking block 
    if (entry == NULL) return false;

    entry->user_page = pg_round_down(upage);
    entry->state = PAGE_ZERO; 
    //save the metadata
    entry->file = NULL;
    entry->file_offset = 0;
    entry->read_byte = 0;
    entry->zero_byte =PGSIZE;
    entry->ind_swap = (size_t) -1;
    entry->mapid = -1;
    entry->dirty = false;
    entry->writable = true;

    spt->entries[spt->count++] = entry; //save to table list
    return true;
}

struct page_table *spt_delete(struct sup_page_table *spt, void *upage) {
    if (spt == NULL || spt->entries == NULL)
        return NULL;

    void *page = pg_round_down(upage);
    size_t i;
    for (i = 0; i < spt->count; i++) {
        if (spt->entries[i]->user_page == page) {
            struct page_table *entry = spt->entries[i];
            size_t j;
            for (j = i + 1; j < spt->count; j++)
                spt->entries[j - 1] = spt->entries[j];
            spt->count--;
            return entry;
        }
    }
    return NULL;
}

void spt_destroy(struct sup_page_table *spt) {
    if (spt == NULL || spt->entries == NULL) 
        return;
    size_t i;
    struct thread *cur = thread_current();

    for ( i = 0; i < spt->count; i++) {
        struct page_table *entry = spt->entries[i];
        if (entry != NULL) {
            void *kpage = NULL;

            if (cur->pagedir != NULL)
                kpage = pagedir_get_page(cur->pagedir, entry->user_page);

            if (kpage != NULL) {
                pagedir_clear_page(cur->pagedir, entry->user_page);
                free_frame(kpage);
            }

            if (entry->state == PAGE_SWAP)
                swap_free(entry->ind_swap);

            free(entry);
        }
    }

    free(spt->entries);
    
    // Reset counters
    spt->entries = NULL;
    spt->count = 0;
    spt->capacity = 0;
}
