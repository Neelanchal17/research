# Path Updates Summary

## Files Updated with Your Paths

I've updated the following files to use your workspace path:
`/Users/neel.agarkar/Documents/University/Research/Storage-System-Design-Benchmark-master`

### 1. `run_ffs.sh`
- **Before**: Hardcoded `/home/daixuan2/...` paths
- **After**: Uses relative paths based on script location
- **Status**: ✅ Updated

### 2. `scripts/batch_process.py`
- **Before**: `QUESTIONS_BASE = Path("/Users/daixuan/Desktop/...")`
- **After**: `QUESTIONS_BASE = BASE_DIR / "synthetic_task_generation/generated_questions/claude-code-parsed"`
- **Status**: ✅ Updated

### 3. `scripts/evaluate_batch_results.py`
- **Before**: Hardcoded paths to `/Users/daixuan/Desktop/...`
- **After**: Uses `BASE_DIR` relative to script location
- **Status**: ✅ Updated

### 4. `scripts/test_apis.py`
- **Before**: Hardcoded path
- **After**: Uses relative `BASE_DIR`
- **Status**: ✅ Updated

### 5. `scripts/convert_batch_to_trial_logs.py`
- **Before**: Hardcoded paths
- **After**: Uses relative `BASE_DIR`
- **Status**: ✅ Updated

---

## Files NOT Updated (One-Time Generation Scripts)

These files in `synthetic_task_generation/src/` are **one-time generation scripts** used to create questions. They don't need to be updated for running evaluations:

- `synthetic_task_generation/src/*.py` - Question generation scripts (not needed for running)

**Note**: If you need to generate new questions, you'll need to update paths in these files. But for **running existing questions**, you don't need them.

---

## Main Script: `test_eval_unified.py`

**This script does NOT have hardcoded paths!** ✅

It uses:
- Relative paths from command-line arguments (`--task_path` or `--task_dir`)
- Environment variables from `.env` file
- No hardcoded paths - works out of the box

---

## What You Need to Do Now

### 1. Create `.env` File (Required)

Create a `.env` file in the **root directory**:

```bash
cd /Users/neel.agarkar/Documents/University/Research/Storage-System-Design-Benchmark-master
cat > .env << EOF
OPENAI_API_KEY=your_key_here
EOF
```

### 2. Install Dependencies

```bash
pip install openai instructor pydantic python-dotenv
```

### 3. Test with One Question

```bash
python test_eval_unified.py \
    --task_path synthetic_task_generation/generated_questions/claude-code-parsed/fast_file_system/basic_understanding/question_01 \
    --model gpt-4o \
    --k 1
```

### 4. Run All Conceptual Questions

For a single topic:
```bash
python test_eval_unified.py \
    --task_dir synthetic_task_generation/generated_questions/claude-code-parsed/fast_file_system/basic_understanding \
    --model gpt-4o \
    --k 3
```

---

## File Structure Summary

```
Storage-System-Design-Benchmark-master/
├── .env                          # ← CREATE THIS (with API keys)
├── test_eval_unified.py          # ← MAIN SCRIPT (no paths to update)
├── run_ffs.sh                    # ✅ Updated
├── scripts/
│   ├── batch_process.py          # ✅ Updated
│   ├── evaluate_batch_results.py # ✅ Updated
│   ├── test_apis.py              # ✅ Updated
│   └── convert_batch_to_trial_logs.py # ✅ Updated
└── synthetic_task_generation/
    └── generated_questions/
        └── claude-code-parsed/
            └── [topic]/
                └── basic_understanding/  # ← Conceptual questions here
                    └── question_XX/
                        ├── input.txt
                        ├── output_structure.py
                        ├── evaluate.py
                        └── logs/         # ← Results saved here
```

---

## Quick Reference

**For Conceptual Questions:**
- Location: `synthetic_task_generation/generated_questions/claude-code-parsed/*/basic_understanding/`
- Main script: `test_eval_unified.py`
- No hardcoded paths in main script ✅
- All paths updated in utility scripts ✅

**Next Steps:**
1. Create `.env` file
2. Install dependencies
3. Run `test_eval_unified.py` with a test question
4. See `RUNNING_CONCEPTUAL_QUESTIONS.md` for detailed guide

---

## Verification

To verify paths are correct, check:

```bash
# Check if questions exist
ls synthetic_task_generation/generated_questions/claude-code-parsed/fast_file_system/basic_understanding/

# Should show: question_01, question_02, etc.
```

If you see the question folders, paths are correct! ✅

