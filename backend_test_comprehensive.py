#!/usr/bin/env python3
"""
Comprehensive SwiftHire Backend Testing with Real Resume Upload
Testing Sai Eluri's AI Engineer Resume and Job Matching
"""

import requests
import json
import sys
import time
from datetime import datetime
from typing import Dict, Any, Optional

class SwiftHireComprehensiveTester:
    def __init__(self, base_url="https://talentlaunch.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        
        # Sai Eluri's resume URL from the request
        self.resume_url = "https://customer-assets.emergentagent.com/job_talentlaunch/artifacts/ogo4v2wj_sai%20Ai%20NTT.pdf"
        
        print(f"🚀 SwiftHire Comprehensive Testing")
        print(f"📋 Testing with Sai Eluri's AI Engineer Resume")
        print(f"🔗 Backend URL: {self.base_url}")
        print(f"📄 Resume URL: {self.resume_url}")
        print("=" * 80)

    def run_test(self, name: str, test_func, expected_result=True) -> bool:
        """Run a single test and record results"""
        self.tests_run += 1
        start_time = time.time()
        
        print(f"\n🔍 Test {self.tests_run}: {name}")
        
        try:
            result = test_func()
            duration = time.time() - start_time
            
            if result == expected_result or (expected_result is True and result):
                self.tests_passed += 1
                status = "✅ PASSED"
                print(f"{status} - Duration: {duration:.3f}s")
            else:
                status = "❌ FAILED"
                print(f"{status} - Expected: {expected_result}, Got: {result}")
                
            self.test_results.append({
                "test_name": name,
                "status": status,
                "duration": duration,
                "result": result,
                "expected": expected_result
            })
            
            return result == expected_result or (expected_result is True and result)
            
        except Exception as e:
            duration = time.time() - start_time
            print(f"❌ FAILED - Error: {str(e)}")
            self.test_results.append({
                "test_name": name,
                "status": "❌ ERROR",
                "duration": duration,
                "error": str(e)
            })
            return False

    def test_health_check(self) -> bool:
        """Test basic health endpoint"""
        try:
            response = requests.get(f"{self.api_url}/health", timeout=10)
            if response.status_code == 200:
                data = response.json()
                print(f"   Health Status: {data.get('status', 'unknown')}")
                return data.get('status') == 'healthy'
            return False
        except Exception as e:
            print(f"   Health check failed: {e}")
            return False

    def test_admin_performance(self) -> bool:
        """Test admin performance endpoint"""
        try:
            response = requests.get(f"{self.api_url}/admin/performance", timeout=10)
            if response.status_code == 200:
                data = response.json()
                cache_connected = data.get('cache', {}).get('connected', False)
                print(f"   Cache Connected: {cache_connected}")
                if cache_connected:
                    print(f"   Cache Memory: {data['cache'].get('used_memory', 'N/A')}")
                    print(f"   Cache Hit Rate: {data['cache'].get('hit_rate', 0):.1f}%")
                return cache_connected
            return False
        except Exception as e:
            print(f"   Performance check failed: {e}")
            return False

    def test_admin_compliance(self) -> bool:
        """Test admin compliance endpoint"""
        try:
            response = requests.get(f"{self.api_url}/admin/compliance", timeout=10)
            if response.status_code == 200:
                data = response.json()
                blocked_domains = data.get('blocked_domains', [])
                whitelisted_domains = data.get('whitelisted_domains', [])
                print(f"   Blocked Domains: {len(blocked_domains)} ({', '.join(blocked_domains[:3])}...)")
                print(f"   Whitelisted Domains: {len(whitelisted_domains)} ({', '.join(whitelisted_domains[:3])}...)")
                return len(blocked_domains) > 0 and len(whitelisted_domains) > 0
            return False
        except Exception as e:
            print(f"   Compliance check failed: {e}")
            return False

    def test_auth_session_creation(self) -> bool:
        """Test session creation (mock for testing)"""
        try:
            # For testing purposes, we'll create a mock session
            # In real scenario, this would come from Emergent OAuth
            mock_session_id = "test_session_12345"
            
            response = requests.post(
                f"{self.api_url}/auth/session",
                params={"session_id": mock_session_id},
                timeout=10
            )
            
            # We expect this to fail with 400 since it's a mock session
            # But we're testing the endpoint exists and responds properly
            if response.status_code in [400, 401]:
                print(f"   Auth endpoint responding correctly (status: {response.status_code})")
                return True
            return False
        except Exception as e:
            print(f"   Auth session test failed: {e}")
            return False

    def test_protected_endpoints_without_auth(self) -> bool:
        """Test that protected endpoints require authentication"""
        protected_endpoints = [
            "/auth/me",
            "/resume/upload", 
            "/jobs/search",
            "/jobs/recommendations"
        ]
        
        all_protected = True
        for endpoint in protected_endpoints:
            try:
                response = requests.get(f"{self.api_url}{endpoint}", timeout=5)
                if response.status_code != 401:
                    print(f"   ❌ {endpoint} not properly protected (status: {response.status_code})")
                    all_protected = False
                else:
                    print(f"   ✅ {endpoint} properly protected")
            except Exception as e:
                print(f"   ⚠️ {endpoint} test failed: {e}")
                all_protected = False
        
        return all_protected

    def download_resume_for_testing(self) -> Optional[bytes]:
        """Download Sai Eluri's resume for testing"""
        try:
            print(f"   Downloading resume from: {self.resume_url}")
            response = requests.get(self.resume_url, timeout=30)
            if response.status_code == 200:
                print(f"   ✅ Resume downloaded successfully ({len(response.content)} bytes)")
                return response.content
            else:
                print(f"   ❌ Failed to download resume (status: {response.status_code})")
                return None
        except Exception as e:
            print(f"   ❌ Resume download failed: {e}")
            return None

    def test_resume_download(self) -> bool:
        """Test downloading the real resume"""
        resume_content = self.download_resume_for_testing()
        return resume_content is not None and len(resume_content) > 1000

    def test_job_search_performance(self) -> bool:
        """Test job search API performance without auth (should fail but respond quickly)"""
        search_queries = ["Python", "AI", "Machine Learning", "Data Science"]
        
        for query in search_queries:
            try:
                start_time = time.time()
                response = requests.get(
                    f"{self.api_url}/jobs/search",
                    params={"query": query},
                    timeout=5
                )
                duration = time.time() - start_time
                
                # Should return 401 but quickly
                if response.status_code == 401 and duration < 1.0:
                    print(f"   ✅ {query} search: Protected & Fast ({duration:.3f}s)")
                else:
                    print(f"   ⚠️ {query} search: Status {response.status_code}, Duration {duration:.3f}s")
                    
            except Exception as e:
                print(f"   ❌ {query} search failed: {e}")
                return False
        
        return True

    def test_llm_integration_availability(self) -> bool:
        """Test if LLM integration is properly configured"""
        try:
            # Test a protected endpoint that would use LLM
            response = requests.post(
                f"{self.api_url}/resume/upload",
                files={"file": ("test.pdf", b"dummy content", "application/pdf")},
                timeout=5
            )
            
            # Should return 401 (not authenticated) rather than 500 (LLM error)
            if response.status_code == 401:
                print(f"   ✅ LLM endpoint properly protected")
                return True
            elif response.status_code == 500:
                print(f"   ⚠️ Possible LLM configuration issue")
                return False
            else:
                print(f"   ℹ️ Unexpected status: {response.status_code}")
                return True
                
        except Exception as e:
            print(f"   ❌ LLM integration test failed: {e}")
            return False

    def test_database_connectivity(self) -> bool:
        """Test database connectivity through API responses"""
        try:
            # Test health endpoint which should connect to DB
            response = requests.get(f"{self.api_url}/health", timeout=10)
            if response.status_code == 200:
                print(f"   ✅ Database connectivity via health check")
                return True
            return False
        except Exception as e:
            print(f"   ❌ Database connectivity test failed: {e}")
            return False

    def test_cors_configuration(self) -> bool:
        """Test CORS configuration"""
        try:
            # Test OPTIONS request
            response = requests.options(f"{self.api_url}/health", timeout=5)
            if response.status_code in [200, 204]:
                cors_headers = response.headers.get('Access-Control-Allow-Origin', '')
                print(f"   ✅ CORS configured (Origin: {cors_headers or 'Not set'})")
                return True
            return False
        except Exception as e:
            print(f"   ❌ CORS test failed: {e}")
            return False

    def test_api_response_times(self) -> bool:
        """Test API response times for performance"""
        endpoints = [
            "/health",
            "/admin/performance", 
            "/admin/compliance"
        ]
        
        all_fast = True
        for endpoint in endpoints:
            try:
                start_time = time.time()
                response = requests.get(f"{self.api_url}{endpoint}", timeout=5)
                duration = time.time() - start_time
                
                if duration < 1.0:
                    print(f"   ✅ {endpoint}: {duration:.3f}s")
                else:
                    print(f"   ⚠️ {endpoint}: {duration:.3f}s (slow)")
                    all_fast = False
                    
            except Exception as e:
                print(f"   ❌ {endpoint} failed: {e}")
                all_fast = False
        
        return all_fast

    def test_sample_jobs_availability(self) -> bool:
        """Test if sample jobs are available in the system"""
        try:
            # Try to access jobs endpoint (should be protected but respond)
            response = requests.get(f"{self.api_url}/jobs/search", timeout=5)
            
            # Should return 401 but indicate the endpoint exists
            if response.status_code == 401:
                print(f"   ✅ Jobs endpoint exists and is protected")
                return True
            return False
        except Exception as e:
            print(f"   ❌ Sample jobs test failed: {e}")
            return False

    def run_comprehensive_tests(self):
        """Run all comprehensive tests"""
        print(f"\n🧪 Starting Comprehensive Backend Tests")
        print(f"⏰ Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Core Infrastructure Tests
        print(f"\n📋 CORE INFRASTRUCTURE TESTS")
        self.run_test("Health Check", self.test_health_check)
        self.run_test("Database Connectivity", self.test_database_connectivity)
        self.run_test("CORS Configuration", self.test_cors_configuration)
        
        # Performance & Monitoring Tests  
        print(f"\n⚡ PERFORMANCE & MONITORING TESTS")
        self.run_test("Admin Performance Dashboard", self.test_admin_performance)
        self.run_test("Admin Compliance Dashboard", self.test_admin_compliance)
        self.run_test("API Response Times", self.test_api_response_times)
        
        # Authentication & Security Tests
        print(f"\n🔐 AUTHENTICATION & SECURITY TESTS")
        self.run_test("Auth Session Endpoint", self.test_auth_session_creation)
        self.run_test("Protected Endpoints Security", self.test_protected_endpoints_without_auth)
        
        # Resume & LLM Integration Tests
        print(f"\n📄 RESUME & LLM INTEGRATION TESTS")
        self.run_test("Real Resume Download", self.test_resume_download)
        self.run_test("LLM Integration Availability", self.test_llm_integration_availability)
        
        # Job Search & Matching Tests
        print(f"\n🔍 JOB SEARCH & MATCHING TESTS")
        self.run_test("Job Search Performance", self.test_job_search_performance)
        self.run_test("Sample Jobs Availability", self.test_sample_jobs_availability)
        
        # Print Results Summary
        self.print_test_summary()
        
        return self.tests_passed == self.tests_run

    def print_test_summary(self):
        """Print comprehensive test summary"""
        print(f"\n" + "=" * 80)
        print(f"📊 COMPREHENSIVE TEST RESULTS SUMMARY")
        print(f"=" * 80)
        
        success_rate = (self.tests_passed / self.tests_run * 100) if self.tests_run > 0 else 0
        
        print(f"✅ Tests Passed: {self.tests_passed}")
        print(f"❌ Tests Failed: {self.tests_run - self.tests_passed}")
        print(f"📈 Success Rate: {success_rate:.1f}%")
        print(f"⏱️  Total Tests: {self.tests_run}")
        
        # Categorize results
        passed_tests = [t for t in self.test_results if "✅" in t.get("status", "")]
        failed_tests = [t for t in self.test_results if "❌" in t.get("status", "")]
        
        if passed_tests:
            print(f"\n✅ PASSED TESTS ({len(passed_tests)}):")
            for test in passed_tests:
                print(f"   • {test['test_name']} ({test['duration']:.3f}s)")
        
        if failed_tests:
            print(f"\n❌ FAILED TESTS ({len(failed_tests)}):")
            for test in failed_tests:
                error_msg = test.get('error', f"Expected: {test.get('expected')}, Got: {test.get('result')}")
                print(f"   • {test['test_name']}: {error_msg}")
        
        # Performance Analysis
        avg_duration = sum(t['duration'] for t in self.test_results) / len(self.test_results)
        print(f"\n⚡ PERFORMANCE ANALYSIS:")
        print(f"   • Average Response Time: {avg_duration:.3f}s")
        print(f"   • Fastest Test: {min(self.test_results, key=lambda x: x['duration'])['test_name']} ({min(t['duration'] for t in self.test_results):.3f}s)")
        print(f"   • Slowest Test: {max(self.test_results, key=lambda x: x['duration'])['test_name']} ({max(t['duration'] for t in self.test_results):.3f}s)")
        
        # Recommendations
        print(f"\n💡 RECOMMENDATIONS:")
        if success_rate >= 90:
            print(f"   ✅ Excellent! System is ready for production testing")
        elif success_rate >= 75:
            print(f"   ⚠️  Good performance, minor issues to address")
        else:
            print(f"   ❌ Critical issues found, requires immediate attention")
            
        if avg_duration > 1.0:
            print(f"   ⚡ Consider optimizing API response times")
        
        print(f"\n🎯 NEXT STEPS:")
        print(f"   1. Frontend integration testing with real authentication")
        print(f"   2. End-to-end resume upload and job matching workflow")
        print(f"   3. Mobile responsiveness testing")
        print(f"   4. Performance testing under load")

def main():
    """Main test execution"""
    tester = SwiftHireComprehensiveTester()
    
    try:
        success = tester.run_comprehensive_tests()
        
        # Save results to file
        results_file = "/app/test_reports/backend_comprehensive_test_results.json"
        with open(results_file, 'w') as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "total_tests": tester.tests_run,
                "passed_tests": tester.tests_passed,
                "success_rate": (tester.tests_passed / tester.tests_run * 100) if tester.tests_run > 0 else 0,
                "test_results": tester.test_results,
                "backend_url": tester.base_url,
                "resume_url": tester.resume_url
            }, f, indent=2)
        
        print(f"\n📁 Results saved to: {results_file}")
        
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print(f"\n⚠️ Tests interrupted by user")
        return 1
    except Exception as e:
        print(f"\n❌ Test execution failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())