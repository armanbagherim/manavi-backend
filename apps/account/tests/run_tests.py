#!/usr/bin/env python
"""
Test runner script for the account app.
This script runs all tests for the account app and provides a summary.
"""

import os
import sys

import django
from django.conf import settings
from django.test.utils import get_runner

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "amozesh_manavi.settings")
django.setup()


def run_tests():
    """Run all tests for the account app."""
    TestRunner = get_runner(settings)
    test_runner = TestRunner()

    # Define test patterns for the account app
    test_patterns = [
        "apps.account.tests.test_models",
        "apps.account.tests.test_utils",
        "apps.account.tests.test_views",
        "apps.account.tests.test_serializers",
        "apps.account.tests.test_managers",
        "apps.account.tests.test_permissions",
    ]

    print("=" * 60)
    print("Running Account App Tests")
    print("=" * 60)

    failures = test_runner.run_tests(test_patterns)

    print("\n" + "=" * 60)
    if failures:
        print(f"❌ Tests failed with {failures} failure(s)")
        return False
    else:
        print("✅ All tests passed successfully!")
        return True


def run_specific_test(test_module):
    """Run a specific test module."""
    TestRunner = get_runner(settings)
    test_runner = TestRunner()

    print(f"Running tests for: {test_module}")
    failures = test_runner.run_tests([test_module])

    if failures:
        print(f"❌ Tests failed with {failures} failure(s)")
        return False
    else:
        print("✅ All tests passed successfully!")
        return True


def run_test_coverage():
    """Run tests with coverage report."""
    try:
        import coverage
    except ImportError:
        print("❌ Coverage package not installed. Install with: pip install coverage")
        return False

    # Start coverage
    cov = coverage.Coverage()
    cov.start()

    # Run tests
    success = run_tests()

    # Stop coverage and generate report
    cov.stop()
    cov.save()

    print("\n" + "=" * 60)
    print("Coverage Report")
    print("=" * 60)

    # Generate coverage report
    cov.report()

    # Generate HTML report
    cov.html_report(directory="htmlcov")
    print(f"\nHTML coverage report generated in: htmlcov/")

    return success


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run account app tests")
    parser.add_argument("--module", "-m", help="Run specific test module")
    parser.add_argument("--coverage", "-c", action="store_true", help="Run with coverage report")

    args = parser.parse_args()

    if args.module:
        success = run_specific_test(args.module)
    elif args.coverage:
        success = run_test_coverage()
    else:
        success = run_tests()

    sys.exit(0 if success else 1)
