"""
Account app tests.
This file imports and runs all test modules for the account app.
"""

# Import all test modules
from .tests import test_managers, test_models, test_permissions, test_serializers, test_utils, test_views  # noqa: F401

# This allows running tests with: python manage.py test apps.account
# All test classes from the imported modules will be discovered and run
