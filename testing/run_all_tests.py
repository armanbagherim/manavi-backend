#!/usr/bin/env python
"""
Comprehensive test runner for all Django apps in the Manavi project.
This script can run tests for all apps or specific apps as needed.
"""

import os
import sys

import django
from django.conf import settings
from django.test.utils import get_runner

# Add the project directory to the Python path (go up one level to reach the Django project)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Setup Django environment
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "amozesh_manavi.settings")
django.setup()


def check_django_health():
    """Check if Django is properly configured and working."""
    try:
        from django.core.management import execute_from_command_line
        from django.db import connection

        # Test database connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()

        print("✅ Django: Database connection successful")
        return True
    except Exception as e:
        print(f"❌ Django: Database connection failed - {e}")
        return False


def check_celery_health():
    """Check if Celery is properly configured and can connect to broker."""
    try:
        from celery import current_app
        from celery.result import AsyncResult

        # Test Celery configuration
        app = current_app
        if app.conf.broker_url:
            print("✅ Celery: Configuration found")

            # Try to inspect Celery workers (this will fail if no workers running, but that's OK)
            try:
                inspect = app.control.inspect()
                stats = inspect.stats()
                if stats:
                    print("✅ Celery: Workers are running")
                else:
                    print("⚠️  Celery: No workers running (this is OK for testing)")
            except Exception:
                print("⚠️  Celery: No workers running (this is OK for testing)")

            return True
        else:
            print("❌ Celery: No broker URL configured")
            return False
    except ImportError:
        print("⚠️  Celery: Not installed or not configured")
        return False
    except Exception as e:
        print(f"❌ Celery: Configuration error - {e}")
        return False


def check_redis_health():
    """Check if Redis is accessible."""
    try:
        import redis

        # Try to connect to Redis using Django's cache settings
        redis_url = getattr(settings, "REDIS_URL", None)
        if not redis_url:
            # Fallback to default Redis connection
            redis_url = "redis://localhost:6379/0"

        r = redis.from_url(redis_url)
        r.ping()
        print("✅ Redis: Connection successful")
        return True
    except ImportError:
        print("⚠️  Redis: redis-py not installed")
        return False
    except Exception as e:
        print(f"❌ Redis: Connection failed - {e}")
        return False


def run_health_checks():
    """Run all health checks and return overall status."""
    print("🔍 Running Health Checks...")
    print("=" * 40)

    django_ok = check_django_health()
    celery_ok = check_celery_health()
    redis_ok = check_redis_health()

    print("=" * 40)

    if django_ok and celery_ok and redis_ok:
        print("✅ All health checks passed!")
        return True
    elif django_ok:
        print("⚠️  Django is OK, but some services have issues")
        return True  # Still allow tests to run
    else:
        print("❌ Critical health check failed - Django is not working")
        return False


def run_tests(apps=None, verbosity=2, interactive=True, failfast=False):
    """
    Run tests for specified apps or all apps.

    Args:
        apps (list): List of app names to test. If None, tests all apps.
        verbosity (int): Test verbosity level (0=minimal, 1=normal, 2=verbose)
        interactive (bool): Whether to run tests interactively
        failfast (bool): Whether to stop on first failure
    """

    # Get all available apps with their test modules
    app_test_modules = {
        "apps.account": [
            "apps.account.tests.test_models",
            "apps.account.tests.test_views",
            "apps.account.tests.test_serializers",
            "apps.account.tests.test_utils",
            "apps.account.tests.test_config",
        ],
        "apps.base": [
            "apps.base.tests.test_models",
            "apps.base.tests.test_views",
            "apps.base.tests.test_serializers",
        ],
        "apps.blog": [
            "apps.blog.tests.test_models",
            "apps.blog.tests.test_views",
            "apps.blog.tests.test_serializers",
        ],
        "apps.courses": [
            "apps.courses.tests.test_models",
            "apps.courses.tests.test_views",
            "apps.courses.tests.test_serializers",
        ],
        "apps.dashboard": [
            "apps.dashboard.tests",
        ],
        "apps.messaging": [
            "apps.messaging.tests.test_models",
            "apps.messaging.tests.test_views",
            "apps.messaging.tests.test_serializers",
        ],
        "apps.order": [
            "apps.order.tests.test_models",
            "apps.order.tests.test_views",
            "apps.order.tests.test_serializers",
            "apps.order.tests.test_order_flow",
        ],
        "apps.payment": [
            "apps.payment.tests.test_models",
            "apps.payment.tests.test_views",
            "apps.payment.tests.test_serializers",
        ],
        "apps.shop": [
            "apps.shop.tests.test_models",
            "apps.shop.tests.test_views",
            "apps.shop.tests.test_serializers",
        ],
        "apps.landing": [
            "apps.landing.tests.test_admin",
            "apps.landing.tests.test_views",
        ],
    }

    # If no specific apps provided, test all apps
    if apps is None:
        apps = list(app_test_modules.keys())
    else:
        # Validate app names
        for app in apps:
            if app not in app_test_modules:
                print(
                    f"Warning: App '{app}' not found in available apps: {list(app_test_modules.keys())}"
                )

    print(f"Running tests for apps: {apps}")
    print("=" * 50)

    # Use Django's manage.py test command
    from django.core.management import execute_from_command_line

    # Build the command line arguments
    cmd_args = ["manage.py", "test", "--verbosity", str(verbosity)]

    if failfast:
        cmd_args.append("--failfast")

    # Add specific test modules for each app
    for app in apps:
        if app in app_test_modules:
            cmd_args.extend(app_test_modules[app])

    # Execute the test command
    try:
        execute_from_command_line(cmd_args)
        print("\n✅ All tests passed!")
        return True
    except SystemExit as e:
        if e.code == 0:
            print("\n✅ All tests passed!")
            return True
        else:
            print(f"\n❌ Some tests failed!")
            return False


def run_specific_test_pattern(pattern, verbosity=2):
    """
    Run tests matching a specific pattern.

    Args:
        pattern (str): Test pattern to match (e.g., 'test_models', 'test_views')
        verbosity (int): Test verbosity level
    """
    print(f"Running tests matching pattern: {pattern}")
    print("=" * 50)

    # Get all available apps with their test modules
    app_test_modules = {
        "apps.account": [
            "apps.account.tests.test_models",
            "apps.account.tests.test_views",
            "apps.account.tests.test_serializers",
            "apps.account.tests.test_utils",
            "apps.account.tests.test_config",
        ],
        "apps.base": [
            "apps.base.tests.test_models",
            "apps.base.tests.test_views",
            "apps.base.tests.test_serializers",
        ],
        "apps.blog": [
            "apps.blog.tests.test_models",
            "apps.blog.tests.test_views",
            "apps.blog.tests.test_serializers",
        ],
        "apps.courses": [
            "apps.courses.tests.test_models",
            "apps.courses.tests.test_views",
            "apps.courses.tests.test_serializers",
        ],
        "apps.dashboard": [
            "apps.dashboard.tests",
        ],
        "apps.messaging": [
            "apps.messaging.tests.test_models",
            "apps.messaging.tests.test_views",
            "apps.messaging.tests.test_serializers",
        ],
        "apps.order": [
            "apps.order.tests.test_models",
            "apps.order.tests.test_views",
            "apps.order.tests.test_serializers",
            "apps.order.tests.test_order_flow",
        ],
        "apps.payment": [
            "apps.payment.tests.test_models",
            "apps.payment.tests.test_views",
            "apps.payment.tests.test_serializers",
        ],
        "apps.shop": [
            "apps.shop.tests.test_models",
            "apps.shop.tests.test_views",
            "apps.shop.tests.test_serializers",
        ],
    }

    # Filter test modules that match the pattern
    matching_modules = []
    for app_modules in app_test_modules.values():
        for module in app_modules:
            if pattern in module:
                matching_modules.append(module)

    if not matching_modules:
        print(f"No test modules found matching pattern: {pattern}")
        return False

    print(f"Found {len(matching_modules)} test modules matching pattern: {pattern}")

    # Use Django's manage.py test command
    from django.core.management import execute_from_command_line

    # Build the command line arguments
    cmd_args = ["manage.py", "test", "--verbosity", str(verbosity)]
    cmd_args.extend(matching_modules)

    # Execute the test command
    try:
        execute_from_command_line(cmd_args)
        print("\n✅ All tests passed!")
        return True
    except SystemExit as e:
        if e.code == 0:
            print("\n✅ All tests passed!")
            return True
        else:
            print(f"\n❌ Some tests failed!")
            return False


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run Django tests for Manavi project")
    parser.add_argument("--apps", nargs="+", help="Specific apps to test")
    parser.add_argument("--pattern", help="Test pattern to match")
    parser.add_argument("--verbosity", type=int, default=2, help="Test verbosity (0-2)")
    parser.add_argument("--failfast", action="store_true", help="Stop on first failure")
    parser.add_argument(
        "--list-apps", action="store_true", help="List all available apps"
    )
    parser.add_argument(
        "--skip-health-checks", action="store_true", help="Skip health checks"
    )

    args = parser.parse_args()

    if args.list_apps:
        print("Available apps:")
        for app in [
            "apps.account",
            "apps.base",
            "apps.blog",
            "apps.courses",
            "apps.dashboard",
            "apps.messaging",
            "apps.order",
            "apps.payment",
            "apps.shop",
        ]:
            print(f"  - {app}")
        sys.exit(0)

    # Run health checks unless skipped
    if not args.skip_health_checks:
        health_ok = run_health_checks()
        if not health_ok:
            print("\n❌ Health checks failed. Use --skip-health-checks to bypass.")
            sys.exit(1)
        print()  # Add spacing

    if args.pattern:
        success = run_specific_test_pattern(args.pattern, args.verbosity)
    else:
        success = run_tests(args.apps, args.verbosity, failfast=args.failfast)

    sys.exit(0 if success else 1)
