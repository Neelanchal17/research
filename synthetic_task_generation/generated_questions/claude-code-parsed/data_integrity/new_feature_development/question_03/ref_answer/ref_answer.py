#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 3: Hierarchical Checksums

Answer Derivation:
    This question tests understanding of Merkle tree checksums.
    Key aspects:
    1. Tree structure for hierarchical integrity
    2. Efficient proof generation
    3. O(log n) verification
    4. Incremental update handling
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return '''
```c
/* Allocate a new Merkle tree for the given number of blocks */
struct merkle_tree *merkle_tree_alloc(size_t num_blocks) {
    struct merkle_tree *tree = calloc(1, sizeof(struct merkle_tree));
    if (!tree)
        return NULL;

    tree->leaves = calloc(num_blocks, sizeof(struct merkle_node *));
    if (!tree->leaves) {
        free(tree);
        return NULL;
    }

    tree->num_leaves = num_blocks;
    tree->block_size = MERKLE_BLOCK_SIZE;
    tree->root = NULL;

    return tree;
}

/* Hash a single data block */
int merkle_hash_block(struct merkle_tree *tree, const void *data, u8 *out) {
    simple_hash((const u8 *)data, tree->block_size, out);
    return 0;
}

/* Hash two child hashes to produce parent hash */
int merkle_hash_pair(struct merkle_tree *tree, const u8 *left, const u8 *right, u8 *out) {
    u8 combined[MERKLE_HASH_SIZE * 2];
    memcpy(combined, left, MERKLE_HASH_SIZE);
    memcpy(combined + MERKLE_HASH_SIZE, right, MERKLE_HASH_SIZE);
    simple_hash(combined, sizeof(combined), out);
    return 0;
}

/* Helper to create a new node */
static struct merkle_node *create_node(void) {
    struct merkle_node *node = calloc(1, sizeof(struct merkle_node));
    return node;
}

/* Build the Merkle tree from data blocks */
int merkle_build_tree(struct merkle_tree *tree, const void *data, size_t len) {
    if (!tree || !data || len == 0)
        return -1;

    size_t num_blocks = len / tree->block_size;
    if (num_blocks != tree->num_leaves)
        return -1;

    const u8 *bytes = (const u8 *)data;

    /* Create leaf nodes and hash each block */
    for (size_t i = 0; i < num_blocks; i++) {
        struct merkle_node *leaf = create_node();
        if (!leaf)
            return -1;
        merkle_hash_block(tree, bytes + i * tree->block_size, leaf->hash);
        leaf->left = NULL;
        leaf->right = NULL;
        leaf->parent = NULL;
        tree->leaves[i] = leaf;
    }

    /* Build tree bottom-up */
    struct merkle_node **current_level = malloc(num_blocks * sizeof(struct merkle_node *));
    if (!current_level)
        return -1;

    memcpy(current_level, tree->leaves, num_blocks * sizeof(struct merkle_node *));
    size_t level_size = num_blocks;

    while (level_size > 1) {
        size_t next_size = (level_size + 1) / 2;
        struct merkle_node **next_level = malloc(next_size * sizeof(struct merkle_node *));
        if (!next_level) {
            free(current_level);
            return -1;
        }

        for (size_t i = 0; i < level_size; i += 2) {
            struct merkle_node *parent = create_node();
            if (!parent) {
                free(next_level);
                free(current_level);
                return -1;
            }

            parent->left = current_level[i];
            current_level[i]->parent = parent;

            if (i + 1 < level_size) {
                parent->right = current_level[i + 1];
                current_level[i + 1]->parent = parent;
                merkle_hash_pair(tree, current_level[i]->hash, current_level[i + 1]->hash, parent->hash);
            } else {
                /* Odd number of nodes: duplicate the last one */
                parent->right = NULL;
                merkle_hash_pair(tree, current_level[i]->hash, current_level[i]->hash, parent->hash);
            }

            next_level[i / 2] = parent;
        }

        free(current_level);
        current_level = next_level;
        level_size = next_size;
    }

    tree->root = current_level[0];
    free(current_level);

    return 0;
}

/* Get proof path for verifying a specific block */
int merkle_get_proof(struct merkle_tree *tree, size_t block_index, u8 **proof, size_t *proof_len) {
    if (!tree || !proof || !proof_len || block_index >= tree->num_leaves)
        return -1;

    if (!tree->leaves[block_index])
        return -1;

    *proof_len = 0;

    struct merkle_node *current = tree->leaves[block_index];

    /* Traverse up to root, collecting sibling hashes */
    while (current->parent != NULL) {
        struct merkle_node *parent = current->parent;

        if (parent->left == current) {
            /* Current is left child, sibling is right */
            if (parent->right) {
                proof[*proof_len] = parent->right->hash;
            } else {
                proof[*proof_len] = current->hash; /* duplicate for odd case */
            }
        } else {
            /* Current is right child, sibling is left */
            proof[*proof_len] = parent->left->hash;
        }

        (*proof_len)++;
        current = parent;
    }

    return 0;
}

/* Verify a block using its proof path */
bool merkle_verify_block(struct merkle_tree *tree, const void *block_data,
                         size_t block_index, u8 **proof, size_t proof_len,
                         const u8 *root_hash) {
    if (!tree || !block_data || !proof || !root_hash)
        return false;

    u8 current_hash[MERKLE_HASH_SIZE];
    u8 computed_hash[MERKLE_HASH_SIZE];

    /* Hash the block data */
    merkle_hash_block(tree, block_data, current_hash);

    size_t idx = block_index;

    /* Walk up the tree using the proof */
    for (size_t i = 0; i < proof_len; i++) {
        if (idx % 2 == 0) {
            /* Current is left child */
            merkle_hash_pair(tree, current_hash, proof[i], computed_hash);
        } else {
            /* Current is right child */
            merkle_hash_pair(tree, proof[i], current_hash, computed_hash);
        }
        memcpy(current_hash, computed_hash, MERKLE_HASH_SIZE);
        idx /= 2;
    }

    /* Compare computed root with expected root */
    return memcmp(current_hash, root_hash, MERKLE_HASH_SIZE) == 0;
}

/* Free all nodes in the tree */
static void free_nodes_recursive(struct merkle_node *node) {
    if (!node)
        return;
    /* Only free internal nodes here; leaves are freed separately */
    if (node->left && node->left->left == NULL && node->left->right == NULL) {
        /* left is a leaf, don't recurse */
    } else {
        free_nodes_recursive(node->left);
    }
    if (node->right && node->right->left == NULL && node->right->right == NULL) {
        /* right is a leaf, don't recurse */
    } else {
        free_nodes_recursive(node->right);
    }
    free(node);
}

/* Free the Merkle tree */
void merkle_tree_free(struct merkle_tree *tree) {
    if (!tree)
        return;

    /* Free all leaf nodes */
    if (tree->leaves) {
        for (size_t i = 0; i < tree->num_leaves; i++) {
            if (tree->leaves[i]) {
                free(tree->leaves[i]);
            }
        }
        free(tree->leaves);
    }

    /* Free internal nodes by traversing from root */
    if (tree->root) {
        /* Free internal nodes only (not leaves) */
        struct merkle_node *node = tree->root;
        /* Simple approach: just free the root if it's not a leaf */
        if (node->left || node->right) {
            /* Build a list of internal nodes to free */
            struct merkle_node *stack[256];
            int sp = 0;
            stack[sp++] = node;

            while (sp > 0) {
                struct merkle_node *n = stack[--sp];
                if (!n)
                    continue;

                /* Check if children are internal nodes (have children themselves) */
                if (n->left && (n->left->left || n->left->right)) {
                    stack[sp++] = n->left;
                }
                if (n->right && (n->right->left || n->right->right)) {
                    stack[sp++] = n->right;
                }

                /* Free this node if it's not a leaf */
                if (n->left || n->right) {
                    free(n);
                }
            }
        }
    }

    free(tree);
}
```
'''


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
