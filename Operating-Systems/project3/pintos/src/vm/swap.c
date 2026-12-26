#include "vm/swap.h"
#include <debug.h>
#include "devices/block.h"
#include "lib/kernel/bitmap.h"
#include "threads/synch.h"
#include "threads/vaddr.h"

static struct block *swap_block;
static struct bitmap *swap_slots;
static struct lock swap_lock;
static size_t sectors_per_page;

void
swap_init (void)
{
  lock_init (&swap_lock);
  swap_block = block_get_role (BLOCK_SWAP);
  sectors_per_page = PGSIZE / BLOCK_SECTOR_SIZE;

  if (swap_block == NULL)
    {
      swap_slots = NULL;
      return;
    }

  swap_slots = bitmap_create (block_size (swap_block) / sectors_per_page);
  if (swap_slots == NULL)
    PANIC ("could not create swap bitmap");
}

size_t
swap_out (void *kpage)
{
  size_t slot;
  size_t i;

  ASSERT (kpage != NULL);
  if (swap_block == NULL || swap_slots == NULL)
    PANIC ("no swap device");

  lock_acquire (&swap_lock);
  slot = bitmap_scan_and_flip (swap_slots, 0, 1, false);
  if (slot == BITMAP_ERROR)
    PANIC ("swap disk full");

  for (i = 0; i < sectors_per_page; i++)
    block_write (swap_block, slot * sectors_per_page + i,
                 (uint8_t *) kpage + i * BLOCK_SECTOR_SIZE);

  lock_release (&swap_lock);
  return slot;
}

bool
swap_in (size_t slot, void *kpage)
{
  size_t i;

  ASSERT (kpage != NULL);
  if (swap_block == NULL || swap_slots == NULL
      || slot == SWAP_SLOT_INVALID || slot >= bitmap_size (swap_slots))
    return false;

  lock_acquire (&swap_lock);
  if (!bitmap_test (swap_slots, slot))
    {
      lock_release (&swap_lock);
      return false;
    }

  for (i = 0; i < sectors_per_page; i++)
    block_read (swap_block, slot * sectors_per_page + i,
                (uint8_t *) kpage + i * BLOCK_SECTOR_SIZE);

  bitmap_reset (swap_slots, slot);
  lock_release (&swap_lock);
  return true;
}

void
swap_free (size_t slot)
{
  if (swap_slots == NULL || slot == SWAP_SLOT_INVALID
      || slot >= bitmap_size (swap_slots))
    return;

  lock_acquire (&swap_lock);
  bitmap_reset (swap_slots, slot);
  lock_release (&swap_lock);
}
