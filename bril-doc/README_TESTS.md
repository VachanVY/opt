# Test Runner Setup

This repository now includes a universal test runner script that makes it easy to test any Bril program implementation.

## Quick Start

```bash
./run_tests.sh "python3 DCE.py" bril/examples/test/tdce
```

That's it! The script will:

1. Find all `.bril` test files in the directory
2. Extract test arguments from `# ARGS:` comments
3. Run each test automatically
4. Compare outputs with expected files
5. Show you a nice summary

## What You Get

```
✓ combo         ← Test passed
✓ diamond
✓ double
✓ double-pass
✗ reassign      ← Test failed with diff shown
✓ reassign-dkp
✓ simple
✓ skipped

================== Test Summary ==================
Passed: 7
Failed: 1
Total:  8
```

## Usage Examples

```bash
# Test your DCE implementation
./run_tests.sh "python3 DCE.py" bril/examples/test/tdce

# Test with a specific directory
./run_tests.sh "python3 DCE.py" my_custom_tests/

# Test any Bril program
./run_tests.sh "python3 examples/tdce.py" bril/examples/test/tdce
./run_tests.sh "./my_compiled_program" bril/examples/test/

# Use verbose mode to see what's being run
VERBOSE=1 ./run_tests.sh "python3 DCE.py" bril/examples/test/tdce

# Run tests in parallel
PARALLEL=1 ./run_tests.sh "python3 DCE.py" bril/examples/test/tdce
```

## How It Works

The script:

1. Scans the test directory for `*.bril` files
2. For each test file, looks for a corresponding `.out` file
3. Extracts `# ARGS: <mode>` from the test file (if present)
4. Runs: `bril2json < test.bril | <program> [mode] | bril2txt`
5. Compares the output with expected `.out` file
6. Reports results with color-coded output

## Test Directory Structure

Expected format:

```
test_directory/
├── test1.bril      (input)
├── test1.out       (expected output)
├── test2.bril
├── test2.out
└── ...
```

Test files can include arguments:

```bril
# ARGS: tdce+
@main {
  ...
}
```

## Features

- ✅ Automatic test discovery
- ✅ Automatic ARGS extraction
- ✅ Color-coded output
- ✅ Timeout protection (5 seconds per test)
- ✅ Works with any program that reads Bril JSON
- ✅ Verbose mode for debugging
- ✅ Parallel execution support
- ✅ Detailed error reporting

## Setup Prerequisites

```bash
# Install Bril tools (one-time setup)
cd bril/bril-txt
pip install -e .
```

## Files

- `run_tests.sh` - Universal test runner (main script)
- `TEST.md` - Detailed testing documentation
- `README_TESTS.md` - This file

## Exit Codes

- `0` - All tests passed
- `1` - One or more tests failed

## Tips

- Use `VERBOSE=1` when debugging test failures
- Use `PARALLEL=1` for faster test runs with many tests
- Tests timeout after 5 seconds each (prevents infinite loops)
- Output comparison is byte-exact (no whitespace tolerance)
