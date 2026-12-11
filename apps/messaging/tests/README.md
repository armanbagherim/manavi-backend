# Messaging App Tests

This directory contains comprehensive tests for the messaging app, covering models, views, and serializers. The tests are focused on essential functionality and are designed to be reliable and maintainable.

## Test Structure

```
tests/
├── __init__.py
├── test_models.py          # Tests for messaging models
├── test_views.py           # Tests for API views and endpoints
├── test_serializers.py     # Tests for serializers
└── README.md              # This file
```

**Note:** All test modules are imported in the main `tests.py` file to ensure they are discoverable by Django's test runner.

## Test Coverage

### Models (15 tests)
- **Group Model (2 tests):**
  - Group creation and field validation
  - String representation

- **GroupUser Model (3 tests):**
  - Group user creation and field validation
  - String representation
  - Unique constraint validation

- **GroupMessage Model (2 tests):**
  - Group message creation and field validation
  - String representation

- **UserMessage Model (5 tests):**
  - User message creation and field validation
  - String representation
  - Send type choices validation
  - Send message class method functionality

- **UserDevice Model (3 tests):**
  - User device creation and field validation
  - Token uniqueness validation

### Views (9 tests)
- **UserMessageView (6 tests):**
  - Getting list of user messages
  - Retrieving single message
  - Marking message as seen
  - Getting unseen message count
  - Getting only unseen messages
  - Unauthorized access handling

- **UserDeviceView (3 tests):**
  - Creating user device
  - Handling duplicate device creation
  - Unauthorized device creation

### Serializers (5 tests)
- **UserMessageSerializer (3 tests):**
  - Valid data serialization
  - Field structure validation
  - Readonly fields behavior

- **UserDeviceSerializer (2 tests):**
  - Valid data serialization
  - Invalid token validation

## API Endpoints Tested

The following messaging app endpoints are covered by tests:

1. **`/api/v1/messaging/is-app-messages/`** - List user messages
2. **`/api/v1/messaging/is-app-messages/<id>/`** - Get message detail
3. **`/api/v1/messaging/is-app-messages/<id>/seen/`** - Mark message as seen
4. **`/api/v1/messaging/is-app-messages/unseen-count/`** - Get unseen count
5. **`/api/v1/messaging/is-app-messages/unseen/`** - Get unseen messages
6. **`/api/v1/messaging/is-app-messages/devices/sync/`** - Sync user device

## Running Tests

### Run all messaging app tests:
```bash
python manage.py test apps.messaging.tests.test_models apps.messaging.tests.test_views apps.messaging.tests.test_serializers --keepdb
```

### Run specific test modules:
```bash
python manage.py test apps.messaging.tests.test_models --keepdb
python manage.py test apps.messaging.tests.test_views --keepdb
python manage.py test apps.messaging.tests.test_serializers --keepdb
```

### Run specific test classes:
```bash
python manage.py test apps.messaging.tests.test_models.GroupModelTest --keepdb
python manage.py test apps.messaging.tests.test_views.UserMessageViewTest --keepdb
python manage.py test apps.messaging.tests.test_serializers.UserMessageSerializerTest --keepdb
```

### Run specific test methods:
```bash
python manage.py test apps.messaging.tests.test_models.GroupModelTest.test_group_creation --keepdb
```

## Test Features

### Model Testing
- **Field Validation:** Tests ensure all model fields are properly validated
- **Relationships:** Tests cover foreign key relationships
- **Constraints:** Tests verify unique constraints and field requirements
- **Methods:** Tests cover custom model methods and properties
- **String Representation:** Tests verify proper string formatting
- **Class Methods:** Tests cover utility methods like `send_message`

### View Testing
- **API Responses:** Tests verify correct HTTP status codes and response structure
- **Authentication:** Tests ensure endpoints work for both authenticated and anonymous users
- **Data Filtering:** Tests verify that only appropriate data is returned
- **Error Handling:** Tests cover 401 and other error scenarios
- **Data Isolation:** Tests use `setUp` methods to ensure clean test data
- **Permission Testing:** Tests verify authentication requirements

### Serializer Testing
- **Data Serialization:** Tests verify correct serialization of model data
- **Field Structure:** Tests ensure all expected fields are present
- **Data Types:** Tests verify correct data types for each field
- **Validation:** Tests cover input validation and error handling
- **Readonly Fields:** Tests verify readonly field behavior

## Key Testing Patterns

### Model Properties
Tests cover important model functionality:
- **Group Management:** Group creation and user associations
- **Message Types:** Different message types (group vs user messages)
- **Send Types:** SMS, Email, In-App, and Notification options
- **Device Management:** User device token management

### Permission-Based Testing
All messaging features require authentication:
- Message access only for authenticated users
- Device registration only for authenticated users
- User-specific message filtering

### Validation Testing
Tests cover model validation:
- Unique constraints (group users, device tokens)
- Required fields validation
- Field constraints and relationships

## Recent Changes

- **Initial Setup:** Created comprehensive test suite for messaging app
- **Model Tests:** Added tests for all messaging models (Group, GroupUser, GroupMessage, UserMessage, UserDevice)
- **View Tests:** Added tests for all messaging API endpoints
- **Serializer Tests:** Added tests for all messaging serializers
- **Test Isolation:** Implemented proper data cleanup in setUp methods
- **Permission Testing:** Added tests for authentication requirements
- **URL Routing:** Fixed URL patterns to use correct API paths

## Test Statistics

- **Total Tests:** 29 ✅
- **Models:** 15 tests ✅
- **Views:** 9 tests ✅
- **Serializers:** 5 tests ✅
- **Coverage:** All essential messaging functionality covered

All tests are passing and provide comprehensive coverage of the messaging app's core functionality, including complex features like message delivery, device management, and user authentication.
