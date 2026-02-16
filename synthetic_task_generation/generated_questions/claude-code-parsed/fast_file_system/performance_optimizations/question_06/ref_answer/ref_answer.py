#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 6: Bitmap Search Optimization

This file contains the reference implementation that passes all tests.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure



def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
void fb_init(struct fast_bitmap *fb) {
    memset(fb->bits, 0, sizeof(fb->bits));
    fb->hint = 0;
    fb->search_ops = 0;
    fb->total_allocs = 0;
}

int fb_alloc(struct fast_bitmap *fb) {
    /* Start from hint position for O(1) average case */
    int start_word = fb->hint / 32;
    int start_bit = fb->hint % 32;

    /* Check words starting from hint */
    for (int w = 0; w < BITMAP_WORDS; w++) {
        int word_idx = (start_word + w) % BITMAP_WORDS;
        fb->search_ops++;

        if (fb->bits[word_idx] != 0xFFFFFFFF) {
            /* Found word with free bit */
            int first_bit = (w == 0) ? start_bit : 0;

            for (int b = first_bit; b < 32; b++) {
                if (!(fb->bits[word_idx] & (1U << b))) {
                    /* Found free bit */
                    fb->bits[word_idx] |= (1U << b);
                    int bit_num = word_idx * 32 + b;
                    fb->hint = (bit_num + 1) % BITMAP_BITS;
                    fb->total_allocs++;
                    return bit_num;
                }
            }

            /* Check remaining bits in first word if we started mid-word */
            if (w == 0 && start_bit > 0) {
                for (int b = 0; b < start_bit; b++) {
                    if (!(fb->bits[word_idx] & (1U << b))) {
                        fb->bits[word_idx] |= (1U << b);
                        int bit_num = word_idx * 32 + b;
                        fb->hint = (bit_num + 1) % BITMAP_BITS;
                        fb->total_allocs++;
                        return bit_num;
                    }
                }
            }
        }
    }

    return -1;  /* No free bits */
}

void fb_free(struct fast_bitmap *fb, int bit) {
    if (bit < 0 || bit >= BITMAP_BITS) return;

    int word_idx = bit / 32;
    int bit_idx = bit % 32;

    fb->bits[word_idx] &= ~(1U << bit_idx);

    /* Update hint if freed bit is before current hint */
    if (bit < fb->hint) {
        fb->hint = bit;
    }
}

double fb_ops_per_alloc(struct fast_bitmap *fb) {
    if (fb->total_allocs == 0) return 0.0;
    return (double)fb->search_ops / fb->total_allocs;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
