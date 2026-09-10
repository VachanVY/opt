# DCE.py Testing Guide

This document contains all commands used to test the DCE.py Dead Code Elimination implementation against the Bril test suite.

## Quick Start

The easiest way to run all tests is to use the universal test runner script:

```bash
./run_tests.sh "python3 DCE.py" bril/examples/test/tdce
```

This will automatically:

- Find all `.bril` test files
- Extract test modes from `# ARGS:` comments
- Run each test with proper arguments
- Compare output with expected `.out` files
- Display results with a summary

**Output example:**

```
[INFO] Test Runner for Bril Programs
[INFO] Program: python3 DCE.py
[INFO] Test directory: bril/examples/test/tdce

[INFO] Found 8 test file(s)

✓ combo
✓ diamond
✓ double
✓ double-pass
✗ reassign (output mismatch)
✓ reassign-dkp
✓ simple
✓ skipped

================== Test Summary ==================
Passed: 7
Failed: 1
Total:  8
===============================================
```

## Prerequisites

### Install Bril Tools

First, install the `bril2json` and `bril2txt` conversion tools:

```bash
cd bril/bril-txt
pip install -e .
cd ../../
```

This installs the briltxt package which provides:

- `bril2json`: Convert Bril text format to JSON
- `bril2txt`: Convert Bril JSON to text format

## Basic Test Commands

### Test a Single File

Convert a Bril file to JSON, apply DCE optimization, and convert back to text:

```bash
bril2json < bril/examples/test/tdce/simple.bril | python3 DCE.py | bril2txt
```

### Compare with Expected Output

Test with direct diff comparison:

```bash
bril2json < bril/examples/test/tdce/double.bril | python3 DCE.py | bril2txt > /tmp/dce_double.out
diff -u bril/examples/test/tdce/double.out /tmp/dce_double.out
```

### Test with Timeout

Use timeout to prevent infinite loops:

```bash
timeout 5 bash -c "bril2json < bril/examples/test/tdce/diamond.bril | python3 DCE.py | bril2txt"
```

## Universal Test Runner Script

For easy testing of any program with automatic ARGS handling, use `run_tests.sh`:

### Basic Usage

```bash
./run_tests.sh "python3 DCE.py" bril/examples/test/tdce
```

### More Examples

```bash
# Test with default test directory (current directory)
./run_tests.sh "python3 DCE.py"

# Test reference implementation
./run_tests.sh "python3 examples/tdce.py" bril/examples/test/tdce

# Test with verbose output
VERBOSE=1 ./run_tests.sh "python3 DCE.py" bril/examples/test/tdce

# Run tests in parallel
PARALLEL=1 ./run_tests.sh "python3 DCE.py" bril/examples/test/tdce

# Test a different program
./run_tests.sh "./bril-llvm/brilc" bril/examples/test/custom
```

### Features

- ✅ Automatically discovers `.bril` test files
- ✅ Extracts test modes from `# ARGS:` comments
- ✅ Handles custom command-line arguments
- ✅ Color-coded output (✓ pass, ✗ fail, ⊘ skip)
- ✅ Timeout protection (5 seconds per test)
- ✅ Detailed test summary
- ✅ Verbose and parallel execution modes
- ✅ Works with any program that reads JSON on stdin

## Testing Different Modes

### Default Mode (Full DCE with Multiple Passes)

```bash
bril2json < bril/examples/test/tdce/simple.bril | python3 DCE.py | bril2txt
```

### Single-Pass Mode (tdcep)

For tests that require only a single pass:

```bash
bril2json < bril/examples/test/tdce/double-pass.bril | python3 DCE.py tdcep | bril2txt
```

### Multi-Pass Mode (tdce+)

For tests requiring multiple passes with drop-killed locals:

```bash
bril2json < bril/examples/test/tdce/combo.bril | python3 DCE.py tdce+ | bril2txt
```

### Drop-Killed-Local Mode (dkp)

For specialized dead code elimination:

```bash
bril2json < bril/examples/test/tdce/reassign-dkp.bril | python3 DCE.py dkp | bril2txt
```

## Batch Testing

### Quick Individual Test

Test a single file with timeout and report pass/fail:

```bash
for name in simple double diamond; do
  echo -n "Testing $name... "
  timeout 5 bash -c "bril2json < bril/examples/test/tdce/${name}.bril | python3 DCE.py | bril2txt > /tmp/dce_test.out && diff -q bril/examples/test/tdce/${name}.out /tmp/dce_test.out > /dev/null 2>&1" && echo "✓" || echo "✗"
done
```

### Test All 8 Test Cases

Simple loop testing all test files:

```bash
cd /home/vvy/Desktop/repos/llvm-backend-xx
for name in combo diamond double double-pass reassign reassign-dkp simple skipped; do
  echo -n "Testing $name... "
  timeout 5 bash -c "bril2json < bril/examples/test/tdce/${name}.bril | python3 DCE.py | bril2txt > /tmp/dce_test.out && diff -q bril/examples/test/tdce/${name}.out /tmp/dce_test.out > /dev/null 2>&1" && echo "✓" || echo "✗"
done
```

## Comprehensive Test Script

Create and run a comprehensive test script that handles all test modes:

```bash
cat <<'EOF' > /tmp/test_dce.sh
#!/bin/bash
cd /home/vvy/Desktop/repos/llvm-backend-xx

# Test cases with their modes
declare -a tests
declare -a modes

tests+=(combo)
modes+=(tdce+)

tests+=(diamond)
modes+=(tdce)

tests+=(double)
modes+=(tdce)

tests+=(double-pass)
modes+=(tdcep)

tests+=(reassign)
modes+=(tdce)

tests+=(reassign-dkp)
modes+=(tdce)

tests+=(simple)
modes+=(tdce)

tests+=(skipped)
modes+=(tdce)

echo "Test Results Summary:"
passed=0
failed=0

for i in ${!tests[@]}; do
  name=${tests[$i]}
  mode=${modes[$i]}

  # Read ARGS from file if present
  actual_mode="$mode"
  args=$(head -1 "bril/examples/test/tdce/${name}.bril" | grep "# ARGS:" | sed 's/# ARGS: //')
  if [ -n "$args" ]; then
    actual_mode="$args"
  fi

  echo -n "  $name (mode: $actual_mode): "

  timeout 5 bash -c "bril2json < bril/examples/test/tdce/${name}.bril | python3 DCE.py $actual_mode | bril2txt > /tmp/dce_test.out 2>&1 && diff -q bril/examples/test/tdce/${name}.out /tmp/dce_test.out > /dev/null 2>&1"
  if [ $? -eq 0 ]; then
    echo "✓"
    ((passed++))
  else
    echo "✗"
    ((failed++))
  fi
done

echo ""
echo "Total: $passed passed, $failed failed (out of $((passed + failed)))"
EOF

chmod +x /tmp/test_dce.sh
/tmp/test_dce.sh
```

## Debugging Tests

### View JSON Structure

See the Bril JSON format (first 50 lines):

```bash
bril2json < bril/examples/test/tdce/diamond.bril | python3 -m json.tool | head -50
```

### Compare Expected vs Actual

View the differences between expected and actual output:

```bash
echo "=== Expected ===" && cat bril/examples/test/tdce/combo.out
echo "=== Actual ===" && bril2json < bril/examples/test/tdce/combo.bril | python3 DCE.py | bril2txt
```

### Test with Detailed Diff

Show detailed differences between outputs:

```bash
bril2json < bril/examples/test/tdce/reassign.bril | python3 DCE.py | bril2txt > /tmp/dce_actual.out
diff -u bril/examples/test/tdce/reassign.out /tmp/dce_actual.out
```

## Test Results Summary

### Current Status: 7/8 Tests Passing ✓

| Test File    | Mode  | Status |
| ------------ | ----- | ------ |
| combo        | tdce+ | ✓ Pass |
| diamond      | tdce  | ✓ Pass |
| double       | tdce  | ✓ Pass |
| double-pass  | tdcep | ✓ Pass |
| reassign     | tdce  | ✗ Fail |
| reassign-dkp | dkp   | ✓ Pass |
| simple       | tdce  | ✓ Pass |
| skipped      | tdce  | ✓ Pass |

### Test File Locations

All test files are located in:

```
bril/examples/test/tdce/
```

Each test has:

- Input: `<name>.bril` (Bril text format)
- Expected output: `<name>.out` (Bril text format)
- Optional ARGS: Specified in comment `# ARGS: <mode>` at the top of the `.bril` file

## Running Tests in Practice

### One-Time Quick Test

```bash
cd /home/vvy/Desktop/repos/llvm-backend-xx
bril2json < bril/examples/test/tdce/simple.bril | python3 DCE.py | bril2txt
```

### Verify All Tests Pass

```bash
cd /home/vvy/Desktop/repos/llvm-backend-xx
/tmp/test_dce.sh
```

### Test Specific Mode

```bash
cd /home/vvy/Desktop/repos/llvm-backend-xx
# Test with multi-pass DCE+
bril2json < bril/examples/test/tdce/combo.bril | python3 DCE.py tdce+ | bril2txt
```

## Notes

- Tests use 5-second timeout to prevent infinite loops
- Each test compares binary-exact output (no whitespace differences allowed)
- Test modes are extracted from `# ARGS:` comments in test files
- Exit code 0 = all tests pass, non-zero = one or more tests failed
