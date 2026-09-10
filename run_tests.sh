#!/bin/bash

################################################################################
# Universal Test Runner for Bril Programs
#
# Usage:
#   ./run_tests.sh <program> [test_dir]
#
# Examples:
#   ./run_tests.sh DCE.py
#   ./run_tests.sh DCE.py bril/examples/test/tdce
#   ./run_tests.sh python3\ examples/tdce.py bril/examples/test/tdce
#   ./run_tests.sh "python3 -m mymodule"
#
################################################################################

# Don't exit on error - we handle errors explicitly
set +e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROGRAM="${1:?Error: Please provide a program to test}"
TEST_DIR="${2:-.}"
TIMEOUT=5
VERBOSE="${VERBOSE:-0}"
PARALLEL="${PARALLEL:-0}"

# Counters
PASSED=0
FAILED=0
ERRORS=0
TOTAL=0

################################################################################
# Helper Functions
################################################################################

log_info() {
    echo -e "${BLUE}[INFO]${NC} $*" >&2
}

log_pass() {
    echo -e "${GREEN}✓${NC} $*"
}

log_fail() {
    echo -e "${RED}✗${NC} $*"
}

log_skip() {
    echo -e "${YELLOW}⊘${NC} $*"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $*" >&2
}

# Extract ARGS from first line of test file
extract_args() {
    local file=$1
    head -1 "$file" | grep -oP '# ARGS: \K.*' || echo ""
}

# Run a single test
run_test() {
    local test_input=$1
    local test_expected=$2
    local test_name=$3
    local test_args=$4
    
    ((TOTAL++))
    
    # Extract mode/args from comment if present
    local mode=""
    if [ -n "$test_args" ]; then
        mode="$test_args"
    fi
    
    # Run the test with timeout
    local output_file="/tmp/test_${RANDOM}.out"
    local cmd="bril2json < '$test_input' | $PROGRAM $mode | bril2txt"
    
    if [ "$VERBOSE" -eq 1 ]; then
        log_info "Running: $cmd"
    fi
    
    # Execute test
    if timeout "$TIMEOUT" bash -c "$cmd > '$output_file' 2>&1"; then
        # Compare output
        if diff -q "$test_expected" "$output_file" > /dev/null 2>&1; then
            log_pass "$test_name"
            ((PASSED++))
        else
            log_fail "$test_name (output mismatch)"
            if [ "$VERBOSE" -eq 1 ]; then
                echo "Expected:"
                head -5 "$test_expected" | sed 's/^/  /'
                echo "Got:"
                head -5 "$output_file" | sed 's/^/  /'
            fi
            ((FAILED++))
        fi
    else
        local exit_code=$?
        if [ $exit_code -eq 124 ]; then
            log_fail "$test_name (timeout after ${TIMEOUT}s)"
        else
            log_fail "$test_name (exit code $exit_code)"
        fi
        ((ERRORS++))
    fi
    
    rm -f "$output_file"
}

# Run test in background (for parallel execution)
run_test_async() {
    local test_input=$1
    local test_expected=$2
    local test_name=$3
    local test_args=$4
    
    run_test "$test_input" "$test_expected" "$test_name" "$test_args" &
}

################################################################################
# Main Execution
################################################################################

main() {
    log_info "Test Runner for Bril Programs"
    log_info "Program: $PROGRAM"
    log_info "Test directory: $TEST_DIR"
    echo
    
    # Check if test directory exists
    if [ ! -d "$TEST_DIR" ]; then
        log_error "Test directory not found: $TEST_DIR"
        exit 1
    fi
    
    # Check if we have test files
    local test_files=($(find "$TEST_DIR" -maxdepth 1 -name "*.bril" -type f | sort))
    
    if [ ${#test_files[@]} -eq 0 ]; then
        log_error "No .bril test files found in $TEST_DIR"
        exit 1
    fi
    
    log_info "Found ${#test_files[@]} test file(s)"
    echo
    
    # Run tests
    for test_file in "${test_files[@]}"; do
        # Get base name
        base_name=$(basename "$test_file" .bril)
        expected_file="$TEST_DIR/${base_name}.out"
        
        # Check if expected output file exists
        if [ ! -f "$expected_file" ]; then
            log_skip "$base_name (no expected output file)"
            continue
        fi
        
        # Extract ARGS from test file
        args=$(extract_args "$test_file")
        
        # Run test (async if parallel mode enabled)
        if [ "$PARALLEL" -eq 1 ]; then
            run_test_async "$test_file" "$expected_file" "$base_name" "$args" &
        else
            run_test "$test_file" "$expected_file" "$base_name" "$args"
        fi
    done
    
    # Wait for all background jobs if parallel mode
    if [ "$PARALLEL" -eq 1 ]; then
        wait
    fi
    
    echo
    echo "================== Test Summary =================="
    if [ "$PASSED" -gt 0 ]; then
        echo -e "${GREEN}Passed: $PASSED${NC}"
    fi
    if [ "$FAILED" -gt 0 ]; then
        echo -e "${RED}Failed: $FAILED${NC}"
    fi
    if [ "$ERRORS" -gt 0 ]; then
        echo -e "${RED}Errors: $ERRORS${NC}"
    fi
    echo "Total:  $TOTAL"
    echo "==============================================="
    
    # Return appropriate exit code
    if [ "$FAILED" -eq 0 ] && [ "$ERRORS" -eq 0 ]; then
        echo -e "${GREEN}All tests passed!${NC}"
        return 0
    else
        echo -e "${RED}Some tests failed.${NC}"
        return 1
    fi
}

# Run main function
main "$@"
