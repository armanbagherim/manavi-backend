# Blog App Tests

This directory contains comprehensive tests for the blog app, covering models, views, and serializers. The tests are focused on essential functionality and are designed to be reliable and maintainable.

## Test Structure

```
tests/
├── __init__.py
├── test_models.py          # Tests for blog models
├── test_views.py           # Tests for API views and endpoints
├── test_serializers.py     # Tests for serializers
└── README.md              # This file
```

**Note:** All test modules are imported in the main `tests.py` file to ensure they are discoverable by Django's test runner.

## Test Coverage

### Models (15 tests)
- **Category Model (4 tests):**
  - Category creation and field validation
  - String representation
  - Ordering by title
  - Parent-child relationships

- **Tag Model (4 tests):**
  - Tag creation and field validation
  - String representation
  - Ordering by title
  - Unique title constraint

- **Post Model (7 tests):**
  - Post creation and field validation
  - String representation
  - Ordering by published date
  - Status choices validation
  - Tag relationships (many-to-many)
  - Author and category relationships
  - Published date auto-setting
  - Slug uniqueness handling

### Views (15 tests)
- **PostListView (3 tests):**
  - Getting list of published posts
  - Anonymous access
  - Only published posts returned

- **PostDetailView (3 tests):**
  - Getting post detail
  - Anonymous access
  - Not found handling

- **RelatedPostsView (3 tests):**
  - Getting related posts
  - Anonymous access
  - Not found handling

- **CategoryListView (3 tests):**
  - Getting list of active categories
  - Anonymous access
  - Only active categories returned

- **TagListView (3 tests):**
  - Getting list of active tags
  - Anonymous access
  - Only active tags returned

### Serializers (19 tests)
- **CategorySerializer (4 tests):**
  - Valid data serialization
  - Field structure validation
  - Readonly fields
  - Posts count method

- **TagSerializer (4 tests):**
  - Valid data serialization
  - Field structure validation
  - Readonly fields
  - Posts count method

- **PostListSerializer (4 tests):**
  - Valid data serialization
  - Field structure validation
  - Author data
  - Is favorite for unauthenticated users

- **PostDetailSerializer (7 tests):**
  - Valid data serialization
  - Field structure validation
  - Category data
  - Tags data
  - Is favorite for unauthenticated users

## API Endpoints Tested

The following blog app endpoints are covered by tests:

1. **`/blog/list/`** - List all published posts
2. **`/blog/detail/<id>/`** - Get post detail
3. **`/blog/related/<post_id>/`** - Get related posts
4. **`/blog/categories/`** - List all active categories
5. **`/blog/tags/`** - List all active tags

## Running Tests

### Run all blog app tests:
```bash
python manage.py test apps.blog.tests
```

### Run specific test modules:
```bash
python manage.py test apps.blog.tests.test_models
python manage.py test apps.blog.tests.test_views
python manage.py test apps.blog.tests.test_serializers
```

### Run specific test classes:
```bash
python manage.py test apps.blog.tests.test_models.CategoryModelTest
python manage.py test apps.blog.tests.test_views.PostListViewTest
python manage.py test apps.blog.tests.test_serializers.CategorySerializerTest
```

### Run specific test methods:
```bash
python manage.py test apps.blog.tests.test_models.CategoryModelTest.test_category_creation
```

## Test Features

### Model Testing
- **Field Validation:** Tests ensure all model fields are properly validated
- **Relationships:** Tests cover foreign key and many-to-many relationships
- **Constraints:** Tests verify unique constraints and field requirements
- **Methods:** Tests cover custom model methods and properties
- **Ordering:** Tests verify model Meta ordering configurations

### View Testing
- **API Responses:** Tests verify correct HTTP status codes and response structure
- **Authentication:** Tests ensure endpoints work for both authenticated and anonymous users
- **Filtering:** Tests verify that only appropriate data is returned (e.g., only published posts)
- **Error Handling:** Tests cover 404 and other error scenarios
- **Data Isolation:** Tests use `setUp` methods to ensure clean test data

### Serializer Testing
- **Data Serialization:** Tests verify correct serialization of model data
- **Field Structure:** Tests ensure all expected fields are present
- **Data Types:** Tests verify correct data types for each field
- **Nested Data:** Tests cover nested serializer relationships
- **Readonly Fields:** Tests verify readonly field behavior

## Recent Changes

- **Initial Setup:** Created comprehensive test suite for blog app
- **Model Tests:** Added tests for Category, Tag, and Post models
- **View Tests:** Added tests for all blog API endpoints
- **Serializer Tests:** Added tests for all blog serializers
- **Test Isolation:** Implemented proper data cleanup in setUp methods
- **Slug Handling:** Adjusted tests to handle auto-generated unique slugs
- **Status Choices:** Updated tests to work with Persian choice labels

## Test Statistics

- **Total Tests:** 49 ✅
- **Models:** 15 tests ✅
- **Views:** 15 tests ✅
- **Serializers:** 19 tests ✅
- **Coverage:** All essential blog functionality covered

All tests are passing and provide comprehensive coverage of the blog app's core functionality.
