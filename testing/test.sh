#!/bin/bash
# Simple test runner script for Manavi project

cd "$(dirname "$0")"

echo "🧪 Manavi Test Runner"
echo "===================="

# Check if virtual environment is activated
if [[ "$VIRTUAL_ENV" == "" ]]; then
    echo "⚠️  Warning: Virtual environment not detected"
    echo "   Make sure to activate your virtual environment first:"
    echo "   source env/bin/activate"
    echo ""
fi

# Run the test script with all arguments passed to this script
python run_all_tests.py "$@"
