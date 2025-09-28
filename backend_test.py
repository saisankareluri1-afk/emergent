#!/usr/bin/env python3
"""
SwiftHire Backend API Testing Suite
Tests all backend endpoints for the SwiftHire MVP application
"""

import requests
import sys
import json
import time
from datetime import datetime
from typing import Dict, Any, Optional

class SwiftHireAPITester:
    def __init__(self, base_url: str = "https://talentlaunch.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name: str, success: bool, details: str = "", response_data: Any = None):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            
        result = {
            "test_name": name,
            "success": success,
            "details": details,
            "response_data": response_data,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {name}")
        if details:
            print(f"    Details: {details}")
        if not success and response_data:
            print(f"    Response: {response_data}")
        print()

    def test_health_endpoint(self) -> bool:
        """Test the health check endpoint"""
        try:
            response = requests.get(f"{self.api_url}/health", timeout=10)
            success = response.status_code == 200
            
            if success:
                data = response.json()
                details = f"Status: {data.get('status', 'unknown')}"
            else:
                details = f"Status code: {response.status_code}"
                
            self.log_test("Health Check", success, details, response.json() if success else response.text)
            return success
            
        except Exception as e:
            self.log_test("Health Check", False, f"Exception: {str(e)}")
            return False

    def test_jobs_recommendations_without_auth(self) -> bool:
        """Test job recommendations endpoint without authentication"""
        try:
            response = requests.get(f"{self.api_url}/jobs/recommendations", timeout=10)
            # Should return 401 for unauthenticated request
            success = response.status_code == 401
            
            details = f"Status code: {response.status_code} (Expected 401 for unauthenticated)"
            self.log_test("Job Recommendations (No Auth)", success, details, response.text[:200])
            return success
            
        except Exception as e:
            self.log_test("Job Recommendations (No Auth)", False, f"Exception: {str(e)}")
            return False

    def test_auth_me_without_token(self) -> bool:
        """Test /auth/me endpoint without token"""
        try:
            response = requests.get(f"{self.api_url}/auth/me", timeout=10)
            # Should return 401 for unauthenticated request
            success = response.status_code == 401
            
            details = f"Status code: {response.status_code} (Expected 401 for unauthenticated)"
            self.log_test("Auth Me (No Token)", success, details, response.text[:200])
            return success
            
        except Exception as e:
            self.log_test("Auth Me (No Token)", False, f"Exception: {str(e)}")
            return False

    def test_job_search_without_auth(self) -> bool:
        """Test job search endpoint without authentication"""
        try:
            response = requests.get(f"{self.api_url}/jobs/search?query=python", timeout=10)
            # Should return 401 for unauthenticated request
            success = response.status_code == 401
            
            details = f"Status code: {response.status_code} (Expected 401 for unauthenticated)"
            self.log_test("Job Search (No Auth)", success, details, response.text[:200])
            return success
            
        except Exception as e:
            self.log_test("Job Search (No Auth)", False, f"Exception: {str(e)}")
            return False

    def test_resume_upload_without_auth(self) -> bool:
        """Test resume upload endpoint without authentication"""
        try:
            # Create a dummy file for testing
            files = {'file': ('test.pdf', b'dummy pdf content', 'application/pdf')}
            response = requests.post(f"{self.api_url}/resume/upload", files=files, timeout=10)
            
            # Should return 401 for unauthenticated request
            success = response.status_code == 401
            
            details = f"Status code: {response.status_code} (Expected 401 for unauthenticated)"
            self.log_test("Resume Upload (No Auth)", success, details, response.text[:200])
            return success
            
        except Exception as e:
            self.log_test("Resume Upload (No Auth)", False, f"Exception: {str(e)}")
            return False

    def test_cors_headers(self) -> bool:
        """Test CORS headers are properly set"""
        try:
            response = requests.options(f"{self.api_url}/health", timeout=10)
            
            # Check for CORS headers
            cors_headers = {
                'Access-Control-Allow-Origin': response.headers.get('Access-Control-Allow-Origin'),
                'Access-Control-Allow-Methods': response.headers.get('Access-Control-Allow-Methods'),
                'Access-Control-Allow-Headers': response.headers.get('Access-Control-Allow-Headers')
            }
            
            # At least one CORS header should be present
            success = any(cors_headers.values())
            
            details = f"CORS headers: {cors_headers}"
            self.log_test("CORS Headers", success, details, cors_headers)
            return success
            
        except Exception as e:
            self.log_test("CORS Headers", False, f"Exception: {str(e)}")
            return False

    def test_invalid_endpoints(self) -> bool:
        """Test that invalid endpoints return 404"""
        try:
            response = requests.get(f"{self.api_url}/invalid/endpoint", timeout=10)
            success = response.status_code == 404
            
            details = f"Status code: {response.status_code} (Expected 404 for invalid endpoint)"
            self.log_test("Invalid Endpoint", success, details, response.text[:200])
            return success
            
        except Exception as e:
            self.log_test("Invalid Endpoint", False, f"Exception: {str(e)}")
            return False

    def test_api_response_format(self) -> bool:
        """Test that API responses are in JSON format"""
        try:
            response = requests.get(f"{self.api_url}/health", timeout=10)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    success = isinstance(data, dict)
                    details = f"Response is valid JSON: {success}"
                except json.JSONDecodeError:
                    success = False
                    details = "Response is not valid JSON"
            else:
                success = False
                details = f"Health endpoint failed with status: {response.status_code}"
                
            self.log_test("JSON Response Format", success, details)
            return success
            
        except Exception as e:
            self.log_test("JSON Response Format", False, f"Exception: {str(e)}")
            return False

    def test_server_connectivity(self) -> bool:
        """Test basic server connectivity"""
        try:
            response = requests.get(self.base_url, timeout=10)
            # Any response (even 404) means server is reachable
            success = True
            details = f"Server reachable, status: {response.status_code}"
            
            self.log_test("Server Connectivity", success, details)
            return success
            
        except requests.exceptions.ConnectionError:
            self.log_test("Server Connectivity", False, "Connection refused - server may be down")
            return False
        except requests.exceptions.Timeout:
            self.log_test("Server Connectivity", False, "Connection timeout")
            return False
        except Exception as e:
            self.log_test("Server Connectivity", False, f"Exception: {str(e)}")
            return False

    def run_all_tests(self) -> Dict[str, Any]:
        """Run all backend tests"""
        print("🚀 Starting SwiftHire Backend API Tests")
        print(f"Testing against: {self.base_url}")
        print("=" * 60)
        
        # Test basic connectivity first
        if not self.test_server_connectivity():
            print("❌ Server connectivity failed - stopping tests")
            return self.get_test_summary()
        
        # Test API endpoints
        self.test_health_endpoint()
        self.test_api_response_format()
        self.test_cors_headers()
        
        # Test authentication requirements
        self.test_auth_me_without_token()
        self.test_jobs_recommendations_without_auth()
        self.test_job_search_without_auth()
        self.test_resume_upload_without_auth()
        
        # Test error handling
        self.test_invalid_endpoints()
        
        return self.get_test_summary()

    def get_test_summary(self) -> Dict[str, Any]:
        """Get test summary"""
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        
        summary = {
            "total_tests": self.tests_run,
            "passed_tests": self.tests_passed,
            "failed_tests": self.tests_run - self.tests_passed,
            "success_rate": round(success_rate, 2),
            "test_results": self.test_results,
            "timestamp": datetime.now().isoformat()
        }
        
        print("=" * 60)
        print("📊 TEST SUMMARY")
        print(f"Total Tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {self.tests_run - self.tests_passed}")
        print(f"Success Rate: {success_rate:.1f}%")
        
        if success_rate < 70:
            print("⚠️  WARNING: Low success rate - major issues detected")
        elif success_rate < 90:
            print("⚠️  Some issues detected - review failed tests")
        else:
            print("✅ Most tests passed - backend appears healthy")
            
        return summary

def main():
    """Main test execution"""
    tester = SwiftHireAPITester()
    
    try:
        summary = tester.run_all_tests()
        
        # Save results to file
        with open('/app/test_reports/backend_test_results.json', 'w') as f:
            json.dump(summary, f, indent=2)
        
        # Return appropriate exit code
        if summary['success_rate'] >= 70:
            return 0
        else:
            return 1
            
    except KeyboardInterrupt:
        print("\n⚠️  Tests interrupted by user")
        return 1
    except Exception as e:
        print(f"❌ Test execution failed: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())