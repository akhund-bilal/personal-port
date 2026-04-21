"""
Tester Agent for RestoFlow Self-Healing System

Provides test execution, coverage analysis, and test generation capabilities.
Critical for validating patches before deployment.
"""

import subprocess
import logging
import json
from typing import Dict, Any, List, Tuple, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class TesterAgent:
    """
    AI-powered testing agent that executes tests and analyzes coverage.
    
    Responsibilities:
    1. Run test suite with various configurations
    2. Analyze test coverage
    3. Identify untested code paths
    4. Generate test cases for new functionality
    5. Validate API contracts
    """
    
    def __init__(self, backend_dir: str = "/workspace/backend"):
        self.backend_dir = Path(backend_dir)
        self.tests_dir = self.backend_dir / "tests"
        self.coverage_dir = self.backend_dir / "coverage"
        
        # Ensure directories exist
        self.tests_dir.mkdir(parents=True, exist_ok=True)
        self.coverage_dir.mkdir(parents=True, exist_ok=True)
    
    def run_tests(self, 
                  test_pattern: str = None,
                  verbose: bool = True,
                  coverage: bool = True,
                  timeout: int = 300) -> Tuple[bool, str]:
        """
        Execute the test suite.
        
        Args:
            test_pattern: Optional pattern to filter tests (e.g., "test_auth")
            verbose: Whether to show detailed output
            coverage: Whether to collect coverage data
            timeout: Maximum execution time in seconds
            
        Returns:
            Tuple of (success: bool, output: str)
        """
        logger.info("🧪 Running test suite...")
        
        cmd = ["pytest"]
        
        # Add verbosity
        if verbose:
            cmd.extend(["-v", "--tb=short"])
        
        # Add coverage
        if coverage:
            cmd.extend([
                "--cov=.",
                "--cov-report=term-missing",
                f"--cov-report=html:{self.coverage_dir}",
                f"--cov-report=json:{self.coverage_dir}/coverage.json"
            ])
        
        # Add max failures limit
        cmd.extend(["--maxfail=3"])
        
        # Add test pattern if specified
        if test_pattern:
            cmd.append(f"-k {test_pattern}")
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.backend_dir,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            output = result.stdout + result.stderr
            success = result.returncode == 0
            
            if success:
                logger.info("✅ All tests passed!")
            else:
                logger.error(f"❌ Tests failed with exit code {result.returncode}")
            
            return success, output
            
        except subprocess.TimeoutExpired:
            error_msg = f"Test execution timed out after {timeout} seconds"
            logger.error(error_msg)
            return False, error_msg
        except Exception as e:
            error_msg = f"Error running tests: {str(e)}"
            logger.error(error_msg)
            return False, error_msg
    
    def get_test_coverage(self) -> Dict[str, Any]:
        """
        Analyze test coverage from the last test run.
        
        Returns:
            Dictionary with coverage metrics
        """
        coverage_file = self.coverage_dir / "coverage.json"
        
        if not coverage_file.exists():
            logger.warning("Coverage file not found. Run tests with coverage enabled first.")
            return {"error": "No coverage data available"}
        
        try:
            with open(coverage_file, 'r') as f:
                coverage_data = json.load(f)
            
            # Extract key metrics
            summary = coverage_data.get("totals", {})
            
            coverage_metrics = {
                "lines_total": summary.get("num_lines", 0),
                "lines_covered": summary.get("num_covered", 0),
                "lines_missing": summary.get("num_missing", 0),
                "percent_covered": summary.get("percent_covered", 0),
                "branches_total": summary.get("num_branches", 0),
                "branches_covered": summary.get("num_branches_covered", 0),
                "percent_branches": summary.get("percent_branches", 0),
                "files_analyzed": len(coverage_data.get("files", {})),
            }
            
            # Identify files with low coverage
            low_coverage_files = []
            for file_path, file_data in coverage_data.get("files", {}).items():
                file_coverage = file_data.get("summary", {}).get("percent_covered", 100)
                if file_coverage < 80:  # Less than 80% coverage
                    low_coverage_files.append({
                        "file": file_path,
                        "coverage": file_coverage,
                        "missing_lines": file_data.get("missing_lines", [])
                    })
            
            coverage_metrics["low_coverage_files"] = sorted(
                low_coverage_files,
                key=lambda x: x["coverage"]
            )[:10]  # Top 10 worst files
            
            logger.info(f"📊 Coverage: {coverage_metrics['percent_covered']:.1f}% lines, "
                       f"{coverage_metrics['percent_branches']:.1f}% branches")
            
            return coverage_metrics
            
        except Exception as e:
            logger.error(f"Error analyzing coverage: {str(e)}")
            return {"error": str(e)}
    
    def run_specific_test(self, test_file: str, test_name: str = None) -> Tuple[bool, str]:
        """
        Run a specific test or test file.
        
        Args:
            test_file: Name of the test file (e.g., "test_auth.py")
            test_name: Optional specific test name within the file
            
        Returns:
            Tuple of (success: bool, output: str)
        """
        test_path = f"tests/{test_file}"
        if test_name:
            test_path += f"::{test_name}"
        
        logger.info(f"🧪 Running specific test: {test_path}")
        
        cmd = [
            "pytest",
            "-v",
            "--tb=long",
            test_path
        ]
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.backend_dir,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            output = result.stdout + result.stderr
            success = result.returncode == 0
            
            return success, output
            
        except Exception as e:
            return False, f"Error running test: {str(e)}"
    
    def generate_test_template(self, 
                               endpoint: str,
                               method: str = "GET",
                               description: str = "") -> str:
        """
        Generate a test template for a new API endpoint.
        
        Args:
            endpoint: The API endpoint path (e.g., "/api/v1/orders")
            method: HTTP method (GET, POST, PUT, DELETE)
            description: Optional description of what the endpoint does
            
        Returns:
            Test code template as string
        """
        # Convert endpoint to test name
        endpoint_name = endpoint.strip("/").replace("/", "_").replace("-", "_")
        test_name = f"test_{method.lower()}_{endpoint_name}"
        
        # Generate appropriate test based on method
        if method.upper() == "GET":
            test_code = f'''
def test_{test_name}(client, auth_token):
    """
    Test GET {endpoint}
    {description}
    """
    response = client.get(
        "{endpoint}",
        headers={{"Authorization": f"Bearer {{auth_token}}"}}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "data" in data or isinstance(data, list)
    
    # TODO: Add specific assertions based on expected response
'''
        
        elif method.upper() == "POST":
            test_code = f'''
def test_{test_name}(client, auth_token):
    """
    Test POST {endpoint}
    {description}
    """
    # TODO: Replace with actual payload structure
    payload = {{
        # "field1": "value1",
        # "field2": "value2"
    }}
    
    response = client.post(
        "{endpoint}",
        json=payload,
        headers={{"Authorization": f"Bearer {{auth_token}}"}}
    )
    
    assert response.status_code == 201
    data = response.json()
    assert "id" in data or "data" in data
    
    # TODO: Add specific assertions based on expected response


def test_{test_name}_validation(client, auth_token):
    """
    Test POST {endpoint} validation errors
    """
    # Test with invalid/missing required fields
    payload = {{}}  # Empty or invalid payload
    
    response = client.post(
        "{endpoint}",
        json=payload,
        headers={{"Authorization": f"Bearer {{auth_token}}"}}
    )
    
    assert response.status_code == 422  # Validation error
'''
        
        elif method.upper() == "PUT":
            test_code = f'''
def test_{test_name}(client, auth_token, test_fixture_id):
    """
    Test PUT {endpoint}
    {description}
    """
    # TODO: Replace with actual payload structure
    payload = {{
        # "field1": "updated_value",
    }}
    
    response = client.put(
        f"{endpoint}/{{test_fixture_id}}",
        json=payload,
        headers={{"Authorization": f"Bearer {{auth_token}}"}}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data.get("id") == test_fixture_id
    
    # TODO: Verify updated fields
'''
        
        elif method.upper() == "DELETE":
            test_code = f'''
def test_{test_name}(client, auth_token, test_fixture_id):
    """
    Test DELETE {endpoint}
    {description}
    """
    response = client.delete(
        f"{endpoint}/{{test_fixture_id}}",
        headers={{"Authorization": f"Bearer {{auth_token}}"}}
    )
    
    assert response.status_code == 200 or response.status_code == 204
    
    # Verify deletion
    get_response = client.get(
        f"{endpoint}/{{test_fixture_id}}",
        headers={{"Authorization": f"Bearer {{auth_token}}"}}
    )
    
    assert get_response.status_code == 404  # Should be not found
'''
        
        else:
            test_code = f"# TODO: Generate test for {method} {endpoint}\n"
        
        return test_code.strip()
    
    def identify_untested_endpoints(self) -> List[Dict[str, str]]:
        """
        Identify API endpoints that don't have corresponding tests.
        
        Returns:
            List of untested endpoints with metadata
        """
        # This would require parsing the FastAPI app routes
        # For now, return a placeholder implementation
        logger.info("🔍 Identifying untested endpoints...")
        
        untested = []
        
        # TODO: Implement by:
        # 1. Parsing FastAPI app to get all routes
        # 2. Parsing test files to get covered routes
        # 3. Comparing to find gaps
        
        return untested
    
    def create_test_fixtures(self) -> Dict[str, Any]:
        """
        Create common test fixtures for the application.
        
        Returns:
            Dictionary with fixture configurations
        """
        fixtures_content = '''
"""
Common test fixtures for RestoFlow backend tests.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from typing import Generator

# Import your app and models
# from main import app
# from database import Base, get_db
# from models import User, Restaurant, Order


@pytest.fixture(scope="session")
def test_engine():
    """Create a test database engine."""
    engine = create_engine(
        "sqlite:///./test.db",
        connect_args={"check_same_thread": False}
    )
    
    # Create all tables
    # Base.metadata.create_all(bind=engine)
    
    yield engine
    
    # Cleanup
    # Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(test_engine) -> Generator:
    """Create a fresh database session for each test."""
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine
    )
    
    session = TestingSessionLocal()
    
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(db_session) -> Generator:
    """Create a test client with overridden database dependency."""
    
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    # Override the dependency
    # app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    # Remove override
    # app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def test_user(db_session) -> dict:
    """Create a test user."""
    user_data = {
        "email": "test@example.com",
        "password": "testpassword123",
        "role": "customer",
        "tenant_id": "test-tenant-uuid"
    }
    
    # TODO: Create user in database
    # user = User(**user_data)
    # db_session.add(user)
    # db_session.commit()
    # db_session.refresh(user)
    
    return user_data


@pytest.fixture(scope="function")
def auth_token(client, test_user) -> str:
    """Get authentication token for test user."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": test_user["email"],
            "password": test_user["password"]
        }
    )
    
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.fixture(scope="function")
def test_restaurant(db_session, test_user) -> dict:
    """Create a test restaurant."""
    restaurant_data = {
        "name": "Test Restaurant",
        "tenant_id": test_user["tenant_id"],
        "owner_id": test_user["id"] if "id" in test_user else None,
        "status": "active"
    }
    
    # TODO: Create restaurant in database
    
    return restaurant_data


@pytest.fixture(scope="function")
def test_menu_item(db_session, test_restaurant) -> dict:
    """Create a test menu item."""
    menu_item_data = {
        "name": "Test Item",
        "price": 9.99,
        "restaurant_id": test_restaurant["id"] if "id" in test_restaurant else None,
        "available": True
    }
    
    # TODO: Create menu item in database
    
    return menu_item_data


@pytest.fixture(scope="function")
def test_order(db_session, test_user, test_restaurant) -> dict:
    """Create a test order."""
    order_data = {
        "customer_id": test_user["id"] if "id" in test_user else None,
        "restaurant_id": test_restaurant["id"] if "id" in test_restaurant else None,
        "status": "pending",
        "total_amount": 19.98
    }
    
    # TODO: Create order in database
    
    return order_data
'''
        
        fixtures_path = self.tests_dir / "conftest.py"
        
        with open(fixtures_path, 'w') as f:
            f.write(fixtures_content)
        
        logger.info(f"✅ Created test fixtures at {fixtures_path}")
        
        return {"fixtures_file": str(fixtures_path)}


def run_tests(test_pattern: str = None, verbose: bool = True) -> Tuple[bool, str]:
    """
    Main entry point for running tests.
    
    Args:
        test_pattern: Optional pattern to filter tests
        verbose: Whether to show detailed output
        
    Returns:
        Tuple of (success: bool, output: str)
    """
    tester = TesterAgent()
    return tester.run_tests(test_pattern=test_pattern, verbose=verbose)


def get_test_coverage() -> Dict[str, Any]:
    """
    Main entry point for getting test coverage.
    
    Returns:
        Dictionary with coverage metrics
    """
    tester = TesterAgent()
    return tester.get_test_coverage()


# For direct invocation
if __name__ == "__main__":
    import sys
    
    tester = TesterAgent()
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "run":
            pattern = sys.argv[2] if len(sys.argv) > 2 else None
            success, output = tester.run_tests(test_pattern=pattern)
            print(output)
            sys.exit(0 if success else 1)
        
        elif command == "coverage":
            coverage = tester.get_test_coverage()
            print(json.dumps(coverage, indent=2))
        
        elif command == "generate-test":
            if len(sys.argv) < 4:
                print("Usage: python tester.py generate-test <endpoint> <method> [description]")
                sys.exit(1)
            
            endpoint = sys.argv[2]
            method = sys.argv[3]
            description = sys.argv[4] if len(sys.argv) > 4 else ""
            
            test_code = tester.generate_test_template(endpoint, method, description)
            print(test_code)
        
        elif command == "fixtures":
            tester.create_test_fixtures()
            print("Fixtures created successfully")
        
        else:
            print(f"Unknown command: {command}")
            print("Available commands: run, coverage, generate-test, fixtures")
            sys.exit(1)
    else:
        # Default: run all tests
        success, output = tester.run_tests()
        print(output)
        sys.exit(0 if success else 1)
