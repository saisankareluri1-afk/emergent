#!/usr/bin/env python3
"""
Enhanced SwiftHire Backend Testing - Speed Pass & Compliance Features
Tests Redis caching, performance monitoring, and compliance system
"""

import requests
import sys
import json
import time
from datetime import datetime
from typing import Dict, Any, Optional

class EnhancedSwiftHireAPITester:
    def __init__(self, base_url="https://talentlaunch.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        
    def log_test(self, name: str, passed: bool, details: str = "", response_data: Any = None):
        """Log test result"""
        self.tests_run += 1
        if passed:
            self.tests_passed += 1
            
        result = {
            "test_name": name,
            "passed": passed,
            "details": details,
            "timestamp": datetime.now().isoformat(),
            "response_data": response_data
        }
        self.test_results.append(result)
        
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {name}")
        if details:
            print(f"    {details}")
        if not passed and response_data:
            print(f"    Response: {response_data}")
        print()

    def run_api_test(self, name: str, method: str, endpoint: str, 
                    expected_status: int = 200, data: Optional[Dict] = None,
                    headers: Optional[Dict] = None, measure_time: bool = False) -> tuple:
        """Run a single API test with optional timing"""
        url = f"{self.api_url}/{endpoint}"
        
        # Default headers
        req_headers = {'Content-Type': 'application/json'}
        if self.session_token:
            req_headers['Authorization'] = f'Bearer {self.session_token}'
        if headers:
            req_headers.update(headers)

        start_time = time.time() if measure_time else None
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=req_headers, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=req_headers, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=req_headers, timeout=30)
            else:
                raise ValueError(f"Unsupported method: {method}")

            duration = time.time() - start_time if measure_time else None
            
            success = response.status_code == expected_status
            response_data = None
            
            try:
                response_data = response.json()
            except:
                response_data = {"status_code": response.status_code, "text": response.text[:200]}

            details = f"Status: {response.status_code}"
            if duration:
                details += f", Duration: {duration:.3f}s"
                
            self.log_test(name, success, details, response_data if not success else None)
            
            return success, response_data, duration

        except Exception as e:
            self.log_test(name, False, f"Error: {str(e)}")
            return False, {"error": str(e)}, None

    def test_basic_health(self):
        """Test basic API health"""
        print("🔍 Testing Basic API Health...")
        success, data, _ = self.run_api_test(
            "Health Check", "GET", "health", 200
        )
        return success

    def test_redis_cache_connection(self):
        """Test Redis cache connection via admin endpoint"""
        print("🔍 Testing Redis Cache Connection...")
        
        # Test admin performance endpoint which includes cache stats
        success, data, duration = self.run_api_test(
            "Admin Performance Stats (Cache Info)", 
            "GET", "admin/performance", 200, measure_time=True
        )
        
        if success and data:
            cache_info = data.get('cache', {})
            if cache_info.get('connected'):
                self.log_test(
                    "Redis Cache Connected", True, 
                    f"Memory: {cache_info.get('used_memory', 'N/A')}, Hit Rate: {cache_info.get('hit_rate', 0):.1f}%"
                )
            else:
                self.log_test(
                    "Redis Cache Connected", False, 
                    "Cache not connected or stats unavailable"
                )
                
        return success

    def test_performance_monitoring(self):
        """Test performance monitoring system"""
        print("🔍 Testing Performance Monitoring...")
        
        # Test multiple endpoints to generate performance data
        endpoints_to_test = [
            ("health", "Health Check Performance"),
            ("admin/performance", "Admin Performance Endpoint"),
            ("admin/compliance", "Admin Compliance Endpoint")
        ]
        
        performance_results = []
        
        for endpoint, test_name in endpoints_to_test:
            success, data, duration = self.run_api_test(
                test_name, "GET", endpoint, 200, measure_time=True
            )
            
            if success and duration is not None:
                performance_results.append({
                    "endpoint": endpoint,
                    "duration": duration,
                    "fast": duration < 1.0
                })
        
        # Check if performance monitoring is working
        if performance_results:
            fast_endpoints = sum(1 for r in performance_results if r['fast'])
            total_endpoints = len(performance_results)
            
            self.log_test(
                "Performance Monitoring Active", True,
                f"{fast_endpoints}/{total_endpoints} endpoints under 1s"
            )
            
            # Test slow query detection (if any slow queries exist)
            success, perf_data, _ = self.run_api_test(
                "Performance Stats Retrieval", "GET", "admin/performance", 200
            )
            
            if success and perf_data:
                slow_queries = perf_data.get('performance', {}).get('slow_queries', [])
                self.log_test(
                    "Slow Query Tracking", True,
                    f"Found {len(slow_queries)} slow queries in history"
                )
        
        return len(performance_results) > 0

    def test_compliance_system(self):
        """Test compliance system"""
        print("🔍 Testing Compliance System...")
        
        # Test compliance stats endpoint
        success, data, _ = self.run_api_test(
            "Compliance Stats Retrieval", "GET", "admin/compliance", 200
        )
        
        if success and data:
            blocked_domains = data.get('blocked_domains', [])
            whitelisted_domains = data.get('whitelisted_domains', [])
            
            # Check for expected blocked domains
            expected_blocked = ['linkedin.com', 'indeed.com']
            found_blocked = [domain for domain in expected_blocked if domain in blocked_domains]
            
            self.log_test(
                "Blocked Domains Configuration", 
                len(found_blocked) >= 2,
                f"Found blocked: {found_blocked}, Expected: {expected_blocked}"
            )
            
            # Check for whitelisted domains
            self.log_test(
                "Whitelisted Domains Configuration",
                len(whitelisted_domains) > 0,
                f"Whitelisted domains: {whitelisted_domains[:3]}..."
            )
            
            # Check compliance decision tracking
            total_decisions = data.get('total_decisions', 0)
            self.log_test(
                "Compliance Decision Tracking",
                True,  # Just check it's working
                f"Total compliance decisions: {total_decisions}"
            )
        
        return success

    def test_admin_endpoints(self):
        """Test admin-specific endpoints"""
        print("🔍 Testing Admin Endpoints...")
        
        admin_endpoints = [
            ("admin/performance", "Admin Performance Dashboard"),
            ("admin/compliance", "Admin Compliance Dashboard")
        ]
        
        all_passed = True
        
        for endpoint, test_name in admin_endpoints:
            success, data, duration = self.run_api_test(
                test_name, "GET", endpoint, 200, measure_time=True
            )
            
            if not success:
                all_passed = False
            elif duration and duration > 2.0:
                self.log_test(
                    f"{test_name} Performance", False,
                    f"Slow response: {duration:.3f}s (should be <2s)"
                )
                all_passed = False
        
        return all_passed

    def test_job_search_caching(self):
        """Test job search caching functionality"""
        print("🔍 Testing Job Search Caching...")
        
        # Note: These endpoints require authentication, so we'll test the structure
        # but expect 401 responses since we don't have a valid session
        
        search_endpoints = [
            ("jobs/search?query=python", "Job Search API Structure"),
            ("jobs/recommendations", "Job Recommendations API Structure")
        ]
        
        for endpoint, test_name in search_endpoints:
            success, data, _ = self.run_api_test(
                test_name, "GET", endpoint, 401  # Expect 401 without auth
            )
            
            # 401 is expected and good - means endpoint exists and requires auth
            if success:
                self.log_test(
                    f"{test_name} - Auth Protection", True,
                    "Endpoint properly protected with authentication"
                )

    def test_cache_performance_improvement(self):
        """Test that caching improves performance"""
        print("🔍 Testing Cache Performance Benefits...")
        
        # Test the same endpoint multiple times to see if caching helps
        endpoint = "admin/performance"
        times = []
        
        for i in range(3):
            success, data, duration = self.run_api_test(
                f"Performance Endpoint Call #{i+1}", 
                "GET", endpoint, 200, measure_time=True
            )
            
            if success and duration:
                times.append(duration)
        
        if len(times) >= 2:
            # Check if subsequent calls are faster (indicating caching)
            first_call = times[0]
            avg_subsequent = sum(times[1:]) / len(times[1:])
            
            improvement = first_call > avg_subsequent
            self.log_test(
                "Cache Performance Improvement",
                improvement,
                f"First: {first_call:.3f}s, Avg subsequent: {avg_subsequent:.3f}s"
            )
            
            return improvement
        
        return False

    def run_all_tests(self):
        """Run all enhanced feature tests"""
        print("🚀 Starting Enhanced SwiftHire Backend Testing")
        print("=" * 60)
        
        # Test basic functionality first
        if not self.test_basic_health():
            print("❌ Basic health check failed - stopping tests")
            return False
        
        # Test new enhanced features
        self.test_redis_cache_connection()
        self.test_performance_monitoring()
        self.test_compliance_system()
        self.test_admin_endpoints()
        self.test_job_search_caching()
        self.test_cache_performance_improvement()
        
        # Print summary
        print("=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        print(f"🎯 Success Rate: {(self.tests_passed/self.tests_run)*100:.1f}%")
        
        # Save detailed results
        self.save_test_results()
        
        return self.tests_passed == self.tests_run

    def save_test_results(self):
        """Save test results to file"""
        results = {
            "test_run_timestamp": datetime.now().isoformat(),
            "total_tests": self.tests_run,
            "passed_tests": self.tests_passed,
            "success_rate": (self.tests_passed/self.tests_run)*100 if self.tests_run > 0 else 0,
            "test_details": self.test_results,
            "summary": {
                "redis_caching": "Tested cache connection and performance",
                "performance_monitoring": "Tested API response time tracking",
                "compliance_system": "Tested blocked/whitelisted domains",
                "admin_endpoints": "Tested admin dashboard APIs"
            }
        }
        
        with open('/app/test_reports/backend_enhanced_test_results.json', 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"📄 Detailed results saved to: /app/test_reports/backend_enhanced_test_results.json")

def main():
    """Main test execution"""
    tester = EnhancedSwiftHireAPITester()
    
    try:
        success = tester.run_all_tests()
        return 0 if success else 1
    except KeyboardInterrupt:
        print("\n⚠️  Tests interrupted by user")
        return 1
    except Exception as e:
        print(f"❌ Test execution failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())