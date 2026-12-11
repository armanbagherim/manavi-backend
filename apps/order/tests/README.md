# Order App Tests

This directory contains comprehensive tests for the order app, covering models, views, serializers, and complete order flow scenarios. The tests are designed to be reliable, maintainable, and provide good coverage of the order management functionality.

## Test Structure

```
tests/
├── __init__.py
├── test_models.py          # Tests for order models
├── test_views.py           # Tests for API views and endpoints
├── test_serializers.py     # Tests for serializers
├── test_order_flow.py      # Comprehensive order flow tests
└── README.md              # This file
```

**Note:** All test modules are imported in the main `tests.py` file to ensure they are discoverable by Django's test runner.

## Test Coverage

### Models (16 tests)
- **Discount Model (3 tests):**
  - Discount creation and field validation
  - String representation
  - Discount code validation

- **Basket Model (6 tests):**
  - Basket creation for authenticated and anonymous users
  - String representation
  - Total items and price properties
  - Get or create basket functionality
  - Basket merging capabilities

- **Order Model (4 tests):**
  - Order creation and field validation
  - String representation
  - Order status choices validation
  - Required field validation

- **ShippingInformation Model (3 tests):**
  - Shipping information creation
  - String representation
  - Field validation

### Views (12 tests)
- **BasketView (3 tests):**
  - Getting basket for authenticated users
  - Getting basket for anonymous users with session ID
  - Unauthorized access handling

- **OrderPreviewView (3 tests):**
  - Order preview for authenticated users
  - Order preview with discount codes
  - Unauthorized access handling

- **OrderCreateView (2 tests):**
  - Order creation for authenticated users
  - Unauthorized access handling

- **PaymentMethodsView (2 tests):**
  - Getting payment methods for authenticated users
  - Anonymous access to payment methods

- **ShippingMethodsView (2 tests):**
  - Getting shipping methods for authenticated users
  - Anonymous access to shipping methods

### Serializers (13 tests)
- **Discount Model Tests (2 tests):**
  - Discount model creation
  - String representation

- **BasketSerializer (4 tests):**
  - Valid data serialization
  - Field structure validation
  - Total price and items calculation

- **BasketSummarySerializer (4 tests):**
  - Valid data serialization
  - Field structure validation
  - Summary data calculation

- **OrderSerializer (4 tests):**
  - Valid data serialization
  - Field structure validation
  - Status and price handling

- **OrderCreateSerializer (2 tests):**
  - Field structure validation
  - Required fields validation

- **OrderPreviewSerializer (3 tests):**
  - Field structure validation
  - Discount code handling
  - Required fields validation

### Order Flow (18 tests)
- **Anonymous User Tests (3 tests):**
  - Adding items to anonymous basket
  - Adding expensive items to basket
  - Basket operations without session ID

- **Authentication Tests (2 tests):**
  - Simple login functionality
  - Complete login flow with OTP verification

- **Basket Merging Tests (3 tests):**
  - Basket merging after login
  - Basket merging on subsequent logins
  - Logout and new anonymous basket creation

- **Order Preview & Creation Tests (4 tests):**
  - Order flow for orders under 1000 toman
  - Order flow for orders over 1000 toman
  - Invalid discount code handling
  - Empty basket order creation

- **Payment Flow Tests (3 tests):**
  - Complete payment flow with sandbox simulation
  - Order flow for low-value orders
  - Order flow for high-value orders

- **Validation Tests (3 tests):**
  - Digital product quantity limits
  - Course duplicate prevention
  - Discount code validation

## API Endpoints Tested

The following order app endpoints are covered by tests:

1. **`/api/v1/order/basket/`** - Get user's basket
2. **`/api/v1/order/preview/`** - Order preview with calculations
3. **`/api/v1/order/create/`** - Create new order
4. **`/api/v1/order/payment-methods/`** - Get available payment methods
5. **`/api/v1/order/shipping-methods/`** - Get available shipping methods

## Running Tests

### Run all order app tests:
```bash
python manage.py test apps.order.tests --keepdb
```

### Run specific test modules:
```bash
python manage.py test apps.order.tests.test_models --keepdb
python manage.py test apps.order.tests.test_views --keepdb
python manage.py test apps.order.tests.test_serializers --keepdb
python manage.py test apps.order.tests.test_order_flow --keepdb
```

### Run specific test classes:
```bash
python manage.py test apps.order.tests.test_models.DiscountModelTest --keepdb
python manage.py test apps.order.tests.test_views.BasketViewTest --keepdb
python manage.py test apps.order.tests.test_serializers.BasketSerializerTest --keepdb
```

### Run specific test methods:
```bash
python manage.py test apps.order.tests.test_models.DiscountModelTest.test_discount_creation --keepdb
```

## Test Features

### Model Testing
- **Field Validation:** Tests ensure all model fields are properly validated
- **Relationships:** Tests cover foreign key relationships
- **Constraints:** Tests verify unique constraints and field requirements
- **Methods:** Tests cover custom model methods and properties
- **Lifecycle Hooks:** Tests verify Django lifecycle model hooks

### View Testing
- **API Responses:** Tests verify correct HTTP status codes and response structure
- **Authentication:** Tests ensure endpoints work for both authenticated and anonymous users
- **Permission Handling:** Tests verify proper permission enforcement
- **Data Isolation:** Tests use `setUp` methods to ensure clean test data

### Serializer Testing
- **Data Serialization:** Tests verify correct serialization of model data
- **Field Structure:** Tests ensure all expected fields are present
- **Data Types:** Tests verify correct data types for each field
- **Context Handling:** Tests cover serializer context requirements

### Order Flow Testing
- **Complete Scenarios:** Tests cover end-to-end order flow
- **Payment Integration:** Tests include payment gateway simulation
- **Basket Management:** Tests cover anonymous and authenticated basket handling
- **Error Handling:** Tests verify proper error responses
- **Data Consistency:** Tests ensure data integrity throughout the flow

## Test Data

The tests use the following test data:
- **Physical Products:** Cheap (500K toman) and Expensive (1.5M toman)
- **Digital Product:** 300K toman
- **Course:** 800K toman
- **Discount:** 20% off with code "TEST20"
- **Shipping:** Standard shipping (50K toman)
- **Test User:** Phone 09123456789, OTP 1234

## Payment Integration

- **Zarinpal Sandbox:** Tests use Zarinpal sandbox for payment simulation
- **Automatic Success:** Orders under 1000 toman are automatically successful
- **Gateway Integration:** Orders over 1000 toman require payment gateway
- **Callback Simulation:** Tests simulate payment callback scenarios

## Recent Changes

- **Initial Setup:** Created comprehensive test suite for order app
- **Model Tests:** Added tests for all order models (Discount, Basket, Order, ShippingInformation)
- **View Tests:** Added tests for all order API endpoints
- **Serializer Tests:** Added tests for all order serializers
- **Order Flow Tests:** Moved comprehensive order flow tests to separate module
- **Test Isolation:** Implemented proper data cleanup in setUp methods
- **Payment Integration:** Added payment gateway simulation tests

## Test Statistics

- **Total Tests:** 59 ✅
- **Models:** 16 tests ✅
- **Views:** 12 tests ✅
- **Serializers:** 13 tests ✅
- **Order Flow:** 18 tests ✅
- **Coverage:** All essential order functionality covered

All tests are passing and provide comprehensive coverage of the order app's core functionality, including the complete order flow from basket management to payment processing.
