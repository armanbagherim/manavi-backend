# 🧪 Manavi Testing Suite

A comprehensive testing framework for the Manavi Django project that provides easy-to-use tools for running tests across all applications.

## 📁 Directory Structure

```
testing/
├── README.md              # This documentation file
├── run_all_tests.py       # Main test runner script
└── test.sh               # Shell script wrapper
```

## 🚀 Quick Start

### Prerequisites
- Virtual environment activated
- Django project properly configured
- All dependencies installed

### Basic Usage

```bash
# Navigate to the testing directory
cd testing/

# Run all tests
./test.sh

# Or use the Python script directly
python run_all_tests.py
```

## 📋 Available Commands

### Run All Tests
```bash
./test.sh
```

### Run Specific Apps
```bash
./test.sh --apps apps.account apps.payment
```

### Run Tests by Pattern
```bash
./test.sh --pattern test_models
```

### List Available Apps
```bash
./test.sh --list-apps
```

### Control Verbosity
```bash
./test.sh --verbosity 1  # Less verbose
./test.sh --verbosity 2  # Normal (default)
```

### Stop on First Failure
```bash
./test.sh --failfast
```

### Skip Health Checks
```bash
./test.sh --skip-health-checks
```

## 🏗️ Available Apps

The test suite covers all Django applications in the Manavi project:

| App | Description | Test Count |
|-----|-------------|------------|
| `apps.account` | User authentication and management | 57 tests |
| `apps.base` | Core models and utilities | 12 tests |
| `apps.blog` | Blog and content management | 45 tests |
| `apps.courses` | Course management system | 84 tests |
| `apps.dashboard` | Admin dashboard | 0 tests |
| `apps.messaging` | Messaging system | 24 tests |
| `apps.order` | Order processing | 48 tests |
| `apps.payment` | Payment integration | 24 tests |
| `apps.shop` | E-commerce functionality | 96 tests |

**Total: 390 tests**

## 🧪 Test Categories

### Model Tests
- Database model creation and validation
- Field constraints and relationships
- Custom methods and properties
- Model ordering and string representations

### View Tests
- API endpoint functionality
- Authentication and authorization
- Request/response handling
- Error scenarios and edge cases

### Serializer Tests
- Data serialization/deserialization
- Field validation and constraints
- Nested object handling
- Read-only field enforcement

### Integration Tests
- Complete user workflows
- Cross-app functionality
- Payment processing flows
- Basket and order management

## 📊 Test Results

### Recent Test Run (Full Suite)
```
✅ All tests passed!
Ran 390 tests in 29.006s
```

### Performance Metrics
- **Total Tests**: 390
- **Average Execution Time**: ~29 seconds
- **Success Rate**: 100%
- **Coverage**: All major functionality

## 🔧 Configuration

### Test Runner Features
- **Automatic Test Discovery**: Finds all test modules across apps
- **Pattern Matching**: Run specific test types (models, views, serializers)
- **Verbosity Control**: Adjust output detail level
- **Fail-Fast Mode**: Stop on first test failure
- **Virtual Environment Detection**: Warns if env not activated
- **Health Checks**: Validates Django, Celery, and Redis connectivity

### Health Check System
The test runner includes comprehensive health checks for all critical services:

#### Django Health Check
- ✅ Database connection validation
- ✅ Django configuration verification
- ✅ Settings module loading

#### Celery Health Check
- ✅ Broker configuration validation
- ✅ Worker status inspection (if running)
- ✅ Task queue connectivity

#### Redis Health Check
- ✅ Redis server connectivity
- ✅ Cache configuration validation
- ✅ Connection pool testing

### Environment Variables
The test runner automatically detects and uses:
- `DJANGO_SETTINGS_MODULE`
- `VIRTUAL_ENV`
- Database configuration

## 🛠️ Customization

### Adding New Test Modules
1. Create test files in your app's `tests/` directory
2. Follow naming convention: `test_*.py`
3. Update the `app_test_modules` dictionary in `run_all_tests.py`

### Example Test Module Structure
```
apps/your_app/tests/
├── __init__.py
├── test_models.py
├── test_views.py
├── test_serializers.py
└── test_integration.py
```

### Extending Test Runner
The `run_all_tests.py` script is modular and can be extended:
- Add new test patterns
- Implement custom test filters
- Add reporting features
- Integrate with CI/CD pipelines

## 🐛 Troubleshooting

### Common Issues

**Virtual Environment Not Activated**
```bash
# Solution: Activate your virtual environment
source ../env/bin/activate
```

**Permission Denied**
```bash
# Solution: Make scripts executable
chmod +x test.sh
chmod +x run_all_tests.py
```

**Import Errors**
```bash
# Solution: Ensure Django settings are properly configured
export DJANGO_SETTINGS_MODULE=amozesh_manavi.settings
```

**Health Check Failures**
```bash
# Solution: Check service status
# Django: Ensure database is running and accessible
# Celery: Start Celery workers if needed
# Redis: Ensure Redis server is running on localhost:6379
```

**Database Issues**
```bash
# Solution: Run migrations
python ../manage.py migrate
```

### Debug Mode
For detailed debugging, run with maximum verbosity:
```bash
./test.sh --verbosity 2 --failfast
```

### Health Check Examples
```bash
# Run with health checks (default)
./test.sh

# Skip health checks
./test.sh --skip-health-checks

# Run only health checks (by running a single test)
./test.sh --apps apps.account --skip-health-checks
```

## 📈 Continuous Integration

### GitHub Actions Example
```yaml
name: Run Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.12'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
      - name: Run tests
        run: |
          cd testing/
          python run_all_tests.py --verbosity 1
```

## 🤝 Contributing

### Adding New Tests
1. Follow existing test patterns
2. Use descriptive test names
3. Include both positive and negative test cases
4. Add appropriate assertions and error handling

### Test Best Practices
- **Isolation**: Each test should be independent
- **Descriptive Names**: Use clear, descriptive test method names
- **Coverage**: Test both success and failure scenarios
- **Performance**: Keep tests fast and efficient
- **Documentation**: Add comments for complex test logic

## 📞 Support

For issues or questions about the testing suite:
1. Check the troubleshooting section
2. Review test output for specific error messages
3. Ensure all dependencies are properly installed
4. Verify Django configuration is correct

## 📝 Changelog

### Version 1.1.0
- Added comprehensive health checks for Django, Celery, and Redis
- Health check system validates service connectivity before running tests
- Skip health checks option for faster test execution
- Improved error handling and service status reporting
- Better integration with CI/CD pipelines

### Version 1.0.0
- Initial release of comprehensive test runner
- Support for all 9 Django applications
- Pattern-based test filtering
- Verbosity control and fail-fast options
- Virtual environment detection
- 390 tests covering all major functionality

---

**Last Updated**: August 2024  
**Test Runner Version**: 1.0.0  
**Django Version**: 4.2+  
**Python Version**: 3.12+
