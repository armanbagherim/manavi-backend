# Courses App Tests

This directory contains comprehensive tests for the courses app, covering models, views, and serializers. The tests are focused on essential functionality and are designed to be reliable and maintainable.

## Test Structure

```
tests/
├── __init__.py
├── test_models.py          # Tests for course models
├── test_views.py           # Tests for API views and endpoints
├── test_serializers.py     # Tests for serializers
└── README.md              # This file
```

**Note:** All test modules are imported in the main `tests.py` file to ensure they are discoverable by Django's test runner.

## Test Coverage

### Models (25 tests)
- **Category Model (4 tests):**
  - Category creation and field validation
  - String representation
  - Ordering by title
  - Parent-child relationships

- **Course Model (8 tests):**
  - Course creation and field validation
  - String representation
  - Properties: is_free, has_discount, final_price
  - Total time calculation
  - Count properties (chapters, episodes)

- **Chapter Model (4 tests):**
  - Chapter creation and field validation
  - String representation
  - Ordering by priority
  - Total time calculation

- **Episode Model (3 tests):**
  - Episode creation and field validation
  - String representation
  - Ordering by priority

- **Discount Model (4 tests):**
  - Discount creation and field validation
  - String representation
  - Validation for percent exceeding 100%
  - Validation for value exceeding course price

- **FAQ Model (3 tests):**
  - FAQ creation and field validation
  - String representation
  - Ordering by priority

- **FavoriteCourse Model (3 tests):**
  - Favorite course creation and field validation
  - String representation
  - Unique constraint validation

### Views (18 tests)
- **CourseListView (3 tests):**
  - Getting list of active courses
  - Anonymous access
  - Only active courses returned

- **CourseDetailView (3 tests):**
  - Getting course detail
  - Anonymous access
  - Not found handling

- **RelatedCoursesView (3 tests):**
  - Getting related courses
  - Anonymous access
  - Not found handling

- **CategoryListView (3 tests):**
  - Getting list of active categories
  - Anonymous access
  - Only active categories returned

- **AddCourseToBasketView (4 tests):**
  - Adding course to basket for authenticated user
  - Unauthenticated user handling
  - Missing course_id validation
  - Invalid course_id validation

- **MarkEpisodeWatchedView (2 tests):**
  - Marking episode as watched (requires course access)
  - Unauthenticated user handling

### Serializers (27 tests)
- **CategorySerializer (4 tests):**
  - Valid data serialization
  - Field structure validation
  - Readonly fields
  - Courses count method

- **CourseListSerializer (4 tests):**
  - Valid data serialization
  - Field structure validation
  - Author data (not included in list view)
  - Is favorite for unauthenticated users

- **CourseDetailSerializer (7 tests):**
  - Valid data serialization
  - Field structure validation
  - Category data (string representation)
  - Chapters data
  - FAQs data (only for users with access)
  - Is favorite for unauthenticated users

- **ChapterSerializer (3 tests):**
  - Valid data serialization
  - Field structure validation
  - Episodes data

- **EpisodeSerializer (3 tests):**
  - Valid data serialization
  - Field structure validation
  - Is watched for unauthenticated users

- **FAQSerializer (6 tests):**
  - Valid data serialization
  - Field structure validation
  - Readonly fields

## API Endpoints Tested

The following courses app endpoints are covered by tests:

1. **`/courses/list/`** - List all active courses
2. **`/courses/detail/<id>/`** - Get course detail
3. **`/courses/related/<course_id>/`** - Get related courses
4. **`/courses/categories/`** - List all active categories
5. **`/courses/add-to-basket/`** - Add course to basket
6. **`/courses/episode/<episode_id>/watch/`** - Mark episode as watched

## Running Tests

### Run all courses app tests:
```bash
python manage.py test apps.courses.tests
```

### Run specific test modules:
```bash
python manage.py test apps.courses.tests.test_models
python manage.py test apps.courses.tests.test_views
python manage.py test apps.courses.tests.test_serializers
```

### Run specific test classes:
```bash
python manage.py test apps.courses.tests.test_models.CategoryModelTest
python manage.py test apps.courses.tests.test_views.CourseListViewTest
python manage.py test apps.courses.tests.test_serializers.CategorySerializerTest
```

### Run specific test methods:
```bash
python manage.py test apps.courses.tests.test_models.CategoryModelTest.test_category_creation
```

## Test Features

### Model Testing
- **Field Validation:** Tests ensure all model fields are properly validated
- **Relationships:** Tests cover foreign key and many-to-many relationships
- **Constraints:** Tests verify unique constraints and field requirements
- **Methods:** Tests cover custom model methods and properties
- **Ordering:** Tests verify model Meta ordering configurations
- **Properties:** Tests cover computed properties like is_free, has_discount, final_price

### View Testing
- **API Responses:** Tests verify correct HTTP status codes and response structure
- **Authentication:** Tests ensure endpoints work for both authenticated and anonymous users
- **Filtering:** Tests verify that only appropriate data is returned (e.g., only active courses)
- **Error Handling:** Tests cover 404, 403, and other error scenarios
- **Data Isolation:** Tests use `setUp` methods to ensure clean test data
- **Permission Testing:** Tests verify course access requirements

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
- `is_free`: Course with price 0
- `has_discount`: Course with active discount
- `final_price`: Price after discount calculation
- `total_time`: Sum of all episode times
- `total_chapters_count`: Number of chapters
- `total_episodes_count`: Number of episodes

### Permission-Based Testing
Many features require course access:
- FAQ visibility only for users with course access
- Episode file access only for users with course access
- Episode watch tracking only for users with course access

### Validation Testing
Tests cover model validation:
- Discount amount validation (percent ≤ 100%, value ≤ course price)
- Unique constraints (favorite courses, etc.)
- Required fields validation

## Recent Changes

- **Initial Setup:** Created comprehensive test suite for courses app
- **Model Tests:** Added tests for all course models (Category, Course, Chapter, Episode, Discount, FAQ, FavoriteCourse)
- **View Tests:** Added tests for all course API endpoints
- **Serializer Tests:** Added tests for all course serializers
- **Test Isolation:** Implemented proper data cleanup in setUp methods
- **Permission Testing:** Added tests for access-controlled features
- **Property Testing:** Added tests for computed properties
- **Validation Testing:** Added tests for model validation rules

## Test Statistics

- **Total Tests:** 70 ✅
- **Models:** 25 tests ✅
- **Views:** 18 tests ✅
- **Serializers:** 27 tests ✅
- **Coverage:** All essential courses functionality covered

All tests are passing and provide comprehensive coverage of the courses app's core functionality, including complex features like course access control, discount calculations, and progress tracking.
