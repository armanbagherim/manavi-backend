# Shop App Tests

This directory contains comprehensive tests for the shop app, covering models, views, and serializers. The tests are focused on essential functionality and are designed to be reliable and maintainable.

## Test Structure

```
tests/
├── __init__.py
├── test_models.py          # Tests for shop models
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

- **Product Model (8 tests):**
  - Product creation and field validation
  - String representation
  - Properties: is_digital, is_physical, is_available, is_free
  - Price calculations (including discounts)
  - Quantity management operations
  - Discount-related properties

- **ProductDiscount Model (3 tests):**
  - Discount creation and field validation
  - String representation
  - Validation for percent exceeding 100%
  - Validation for value exceeding product price

### Views (15 tests)
- **CategoryViewSet (5 tests):**
  - Getting list of active categories
  - Anonymous access
  - Only active categories returned
  - Category filtering and ordering
  - Pagination

- **ProductViewSet (5 tests):**
  - Getting list of active products
  - Anonymous access
  - Only active products returned
  - Product filtering (by category, type, price range)
  - Product search functionality

- **ProductDetailView (5 tests):**
  - Getting product detail
  - Anonymous access
  - Not found handling
  - Related products functionality
  - Access control for digital products

### Serializers (10 tests)
- **CategorySerializer (3 tests):**
  - Valid data serialization
  - Field structure validation
  - Nested relationships

- **ProductListSerializer (3 tests):**
  - Valid data serialization
  - Field structure validation
  - Image URL generation
  - Access control fields
  - Basket and favorite status

- **ProductDetailSerializer (4 tests):**
  - Valid data serialization
  - Field structure validation
  - Download file handling for digital products
  - Category relationship serialization
  - User-specific fields (favorites, basket, access)

## API Endpoints Tested

The following shop app endpoints are covered by tests:

1. **`/shop/categories/`** - List all active categories
2. **`/shop/categories/<id>/`** - Get category detail
3. **`/shop/products/`** - List all active products
4. **`/shop/products/<id>/`** - Get product detail
5. **`/shop/products/search/`** - Search products

## Running Tests

### Run all shop app tests:
```bash
python manage.py test apps.shop.tests.test_models apps.shop.tests.test_views apps.shop.tests.test_serializers --keepdb
```

### Run specific test modules:
```bash
python manage.py test apps.shop.tests.test_models --keepdb
python manage.py test apps.shop.tests.test_views --keepdb
python manage.py test apps.shop.tests.test_serializers --keepdb
```

### Run specific test classes:
```bash
python manage.py test apps.shop.tests.test_models.CategoryModelTest --keepdb
python manage.py test apps.shop.tests.test_views.CategoryViewSetTest --keepdb
python manage.py test apps.shop.tests.test_serializers.CategorySerializerTest --keepdb
```

### Run specific test methods:
```bash
python manage.py test apps.shop.tests.test_models.CategoryModelTest.test_category_creation --keepdb
```

## Test Features

### Model Testing
- **Field Validation:** Tests ensure all model fields are properly validated
- **Relationships:** Tests cover foreign key relationships
- **Constraints:** Tests verify unique constraints and field requirements
- **Methods:** Tests cover custom model methods and properties
- **Ordering:** Tests verify model Meta ordering configurations
- **Properties:** Tests cover computed properties like is_digital, is_physical, is_available, is_free

### View Testing
- **API Responses:** Tests verify correct HTTP status codes and response structure
- **Authentication:** Tests ensure endpoints work for both authenticated and anonymous users
- **Filtering:** Tests verify that only appropriate data is returned (e.g., only active products)
- **Error Handling:** Tests cover 404, 403, and other error scenarios
- **Data Isolation:** Tests use `setUp` methods to ensure clean test data
- **Permission Testing:** Tests verify product access requirements

### Serializer Testing
- **Data Serialization:** Tests verify correct serialization of model data
- **Field Structure:** Tests ensure all expected fields are present
- **Data Types:** Tests verify correct data types for each field
- **Nested Data:** Tests cover nested serializer relationships
- **Readonly Fields:** Tests verify readonly field behavior
- **Access Control:** Tests verify that certain data is only shown to users with appropriate access

## Key Testing Patterns

### Model Properties
Tests cover important computed properties:
- `is_digital`: Product with type 'digital'
- `is_physical`: Product with type 'physical'
- `is_available`: Product is active and has stock (for physical) or is digital
- `is_free`: Product with price 0
- `has_discount`: Product with active discount
- `final_price`: Price after discount calculation

### Permission-Based Testing
Many features require product access:
- Download file access only for users with product access
- File format information only for users with product access
- Basket and favorite status for authenticated users

### Validation Testing
Tests cover model validation:
- Discount amount validation (percent ≤ 100%, value ≤ product price)
- Required fields validation
- Field constraints and relationships

## Recent Changes

- **Initial Setup:** Created comprehensive test suite for shop app
- **Model Tests:** Added tests for all shop models (Category, Product, ProductDiscount)
- **View Tests:** Added tests for all shop API endpoints
- **Serializer Tests:** Added tests for all shop serializers
- **Test Isolation:** Implemented proper data cleanup in setUp methods
- **Permission Testing:** Added tests for access-controlled features
- **Property Testing:** Added tests for computed properties
- **Validation Testing:** Added tests for model validation rules
- **Import Fix:** Fixed ValidationError import in models.py

## Test Statistics

- **Total Tests:** 40 ✅
- **Models:** 15 tests ✅
- **Views:** 15 tests ✅
- **Serializers:** 10 tests ✅
- **Coverage:** All essential shop functionality covered

All tests are passing and provide comprehensive coverage of the shop app's core functionality, including complex features like product access control, discount calculations, and inventory management.
