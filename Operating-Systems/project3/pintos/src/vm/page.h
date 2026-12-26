#ifndef PAGE_H
#define PAGE_H
#include <stdio.h>
#include <stdbool.h>
#include "threads/vaddr.h"
#include "filesys/off_t.h"

enum state_page {
    PAGE_SWAP, // page that is evicted
    MMAP_PAGE, // page for memory mapped file
    PAGE_ZERO, //page with uninitialized data
    PAGE_LAZY //page loaded on demand
};

struct page_table {
    void *user_page; //user virtual address
    bool writable; 

    enum state_page state;  //status, location of data

    struct file *file;
    off_t file_offset;
    size_t zero_byte;
    size_t read_byte;
    size_t ind_swap; //metadata swapped
    int mapid;
    bool dirty;

};

struct sup_page_table {
    struct page_table **entries;   //array of pointers for lookup
    size_t capacity;
    size_t count;
};

void sup_pt_init(struct sup_page_table *spt);
struct page_table *spt_lookup(struct sup_page_table *spt, void *upage);
bool spt_lazy(struct sup_page_table *spt, void *upage, 
            struct file *file, off_t offset, size_t read_byte, size_t zero_byte, bool is_writable);
bool spt_mmap(struct sup_page_table *spt, void *upage,
            struct file *file, off_t offset, size_t read_byte, size_t zero_byte, int mapid);
bool spt_zero(struct sup_page_table *spt, void *upage);
struct page_table *spt_delete(struct sup_page_table *spt, void *upage);
void spt_destroy(struct sup_page_table *spt);

#endif
