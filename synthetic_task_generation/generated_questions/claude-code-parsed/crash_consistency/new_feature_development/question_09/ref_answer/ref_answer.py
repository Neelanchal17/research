#!/usr/bin/env python3
"""
Reference answer for: Intent Log for Multi-Step Operations
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void il_init(IntentLog *il) {
    memset(il, 0, sizeof(IntentLog));
}

int il_begin_intent(IntentLog *il, OperationType op) {
    if (il->intent_count >= MAX_INTENTS) return -1;
    Intent *intent = &il->intents[il->intent_count++];
    intent->intent_id = il->next_intent_id++;
    intent->op_type = op;
    intent->step_count = 0;
    intent->current_step = 0;
    intent->completed = false;
    intent->rolled_back = false;
    return intent->intent_id;
}

bool il_add_step(IntentLog *il, int intent_id, const char *desc, int block_id) {
    for (int i = 0; i < il->intent_count; i++) {
        if (il->intents[i].intent_id == intent_id) {
            Intent *intent = &il->intents[i];
            if (intent->step_count >= MAX_STEPS) return false;
            OperationStep *step = &intent->steps[intent->step_count++];
            step->step_id = intent->step_count - 1;
            strncpy(step->description, desc, 63);
            step->block_id = block_id;
            step->status = STEP_PENDING;
            return true;
        }
    }
    return false;
}

bool il_complete_step(IntentLog *il, int intent_id, int step_id) {
    for (int i = 0; i < il->intent_count; i++) {
        if (il->intents[i].intent_id == intent_id) {
            if (step_id < il->intents[i].step_count) {
                il->intents[i].steps[step_id].status = STEP_COMPLETED;
                il->intents[i].current_step = step_id + 1;
                return true;
            }
        }
    }
    return false;
}

bool il_complete_intent(IntentLog *il, int intent_id) {
    for (int i = 0; i < il->intent_count; i++) {
        if (il->intents[i].intent_id == intent_id) {
            il->intents[i].completed = true;
            return true;
        }
    }
    return false;
}

int il_recover(IntentLog *il) {
    int recovered = 0;
    for (int i = 0; i < il->intent_count; i++) {
        if (!il->intents[i].completed && !il->intents[i].rolled_back) {
            il->intents[i].rolled_back = true;
            recovered++;
        }
    }
    return recovered;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
