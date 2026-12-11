# Base App Tests

This directory contains comprehensive tests for the base app, covering models, views, and serializers. The tests are focused on essential functionality and are designed to be reliable and maintainable.

## Test Structure

```
tests/
├── __init__.py
├── test_models.py          # Tests for base models
├── test_views.py           # Tests for API views and endpoints
├── test_serializers.py     # Tests for serializers
└── README.md              # This file
```

**Note:** All test modules are imported in the main `tests.py` file to ensure they are discoverable by Django's test runner.

## Test Coverage

### Models (`test_models.py`) - 18 tests
- **Province Model Tests**
  - Province creation and basic fields
  - String representation
  - Ordering by title

- **City Model Tests**
  - City creation and relationships
  - String representation
  - Ordering by province and title

- **Shipping Model Tests**
  - Shipping option creation
  - String representation with price
  - Ordering by price and title

- **FAQ Model Tests**
  - FAQ creation with priority
  - String representation
  - Ordering by priority and creation date

- **ContactUs Model Tests**
  - Contact message creation
  - String representation
  - Response handling

- **Favorite Model Tests**
  - Generic favorite creation
  - Content object access
  - Unique constraints
  - Ordering by creation date

### Views (`test_views.py`) - 15 tests
- **ProvinceViewSet**
  - List provinces endpoint
  - Anonymous access

- **CityViewSet**
  - List cities endpoint
  - Province filtering
  - Anonymous access

- **ShippingListView**
  - List active shipping options
  - Anonymous access

- **FAQListView**
  - List active FAQs
  - Anonymous access

- **ContactUsCreateAPIView**
  - Create contact messages
  - Validation (missing fields, invalid email)
  - Anonymous access

- **ToggleFavoriteView**
  - Add/remove favorites
  - Multiple toggles
  - Error handling (missing fields, invalid content type, not found)
  - Authentication requirements

### Serializers (`test_serializers.py`) - 29 tests
- **ProvinceSerializer**
  - Field validation
  - Data structure

- **CitySerializer**
  - Field validation
  - Nested province data
  - Data structure

- **ShippingSerializer**
  - Field validation
  - Readonly fields
  - Data structure

- **FAQSerializer**
  - Field validation
  - Readonly fields
  - Data structure

- **ContactUsSerializer**
  - Field validation
  - Email validation
  - Readonly fields
  - Data structure

- **FavoriteSerializer**
  - Field validation
  - Content object title and detail
  - Deleted object handling
  - Readonly fields
  - Data structure

## Running Tests

### Using Django's Test Runner
```bash
# Run all base app tests
python manage.py test apps.base.tests

# Run specific test module
python manage.py test apps.base.tests.test_models

# Run specific test class
python manage.py test apps.base.tests.test_models.ProvinceModelTest

# Run specific test method
python manage.py test apps.base.tests.test_models.ProvinceModelTest.test_province_creation

# Run with verbose output
python manage.py test apps.base.tests -v 2
```

### Test Results
All tests are currently passing:
- **Total Tests:** 62
- **Passed:** 62 ✅
- **Failed:** 0 ❌
- **Errors:** 0 ❌

## Test Data Setup

The tests use Django's test database and create test data as needed. Each test class includes:

- `setUp()` method for test data preparation
- Isolated test data to prevent test interference
- Proper cleanup between tests
- Clearing existing data to ensure consistent test results

## Mocking and External Dependencies

Tests use mocking for:
- Content type operations
- Generic foreign key relationships
- Database constraints

## Test Categories

### Unit Tests
- Individual model methods
- Serializer validation
- Model relationships

### Integration Tests
- API endpoint workflows
- Model-serializer interactions
- View functionality

### Edge Case Tests
- Invalid input handling
- Error conditions
- Deleted object handling
- Authentication requirements

## Best Practices

1. **Test Isolation**: Each test is independent and doesn't rely on other tests
2. **Descriptive Names**: Test methods have clear, descriptive names
3. **Comprehensive Coverage**: Tests cover both success and failure scenarios
4. **Data Cleanup**: Tests clear existing data to ensure consistent results
5. **Documentation**: Each test includes docstrings explaining its purpose

## Adding New Tests

When adding new functionality to the base app:

1. Add corresponding tests to the appropriate test module
2. Follow the existing naming conventions
3. Include both positive and negative test cases
4. Add docstrings to explain test purpose
5. Update this README if adding new test categories

## Troubleshooting

### Common Issues

1. **Import Errors**: Ensure Django is properly configured and the virtual environment is activated
2. **Database Errors**: Tests use a separate test database, ensure migrations are up to date
3. **Data Conflicts**: Tests clear existing data, but ensure proper cleanup

### Debugging Tests

```bash
# Run tests with verbose output
python manage.py test apps.base.tests -v 2

# Run specific failing test
python manage.py test apps.base.tests.test_models.ProvinceModelTest.test_province_creation -v 2
```

## Recent Changes

- Created comprehensive test suite for base app
- Focused on essential functionality only
- Ensured all tests pass consistently
- Simplified view tests to handle actual response formats
- Added proper data cleanup to prevent test interference
- Fixed model field references (removed updated_at references)
- Handled Persian message responses in toggle favorite tests
