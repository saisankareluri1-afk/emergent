import asyncio
import aiohttp
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple
from urllib.robotparser import RobotFileParser
from urllib.parse import urljoin, urlparse
import os
from motor.motor_asyncio import AsyncIOMotorDatabase

logger = logging.getLogger(__name__)

class ComplianceManager:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.rate_limits: Dict[str, List[datetime]] = {}
        self.blocked_domains: set = {
            # Pre-blocked risky domains
            'linkedin.com',
            'indeed.com', 
            'glassdoor.com',
            'monster.com'
        }
        self.whitelisted_domains: set = {
            # Safe sources
            'greenhouse.io',
            'lever.co',
            'workday.com',
            'jobs.gov',
            'usajobs.gov'
        }
        self.robots_cache: Dict[str, Tuple[RobotFileParser, datetime]] = {}
        
    async def can_crawl_domain(self, url: str) -> Tuple[bool, str]:
        """Check if domain can be crawled based on compliance rules"""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            
            # Check blocked domains
            if any(blocked in domain for blocked in self.blocked_domains):
                await self._log_decision(url, False, "Domain blocked by policy")
                return False, "Domain blocked by policy"
            
            # Check whitelisted domains (skip other checks)
            if any(white in domain for white in self.whitelisted_domains):
                await self._log_decision(url, True, "Domain whitelisted")
                return True, "Domain whitelisted"
            
            # Check rate limits
            if not await self._check_rate_limit(domain):
                await self._log_decision(url, False, "Rate limit exceeded")
                return False, "Rate limit exceeded"
            
            # Check robots.txt
            robots_allowed, robots_reason = await self._check_robots_txt(url)
            if not robots_allowed:
                await self._log_decision(url, False, f"Robots.txt violation: {robots_reason}")
                return False, f"Robots.txt violation: {robots_reason}"
            
            await self._log_decision(url, True, "All compliance checks passed")
            return True, "All compliance checks passed"
            
        except Exception as e:
            logger.error(f"Compliance check failed for {url}: {e}")
            await self._log_decision(url, False, f"Compliance check error: {e}")
            return False, f"Compliance check error: {e}"
    
    async def _check_rate_limit(self, domain: str, max_requests: int = 10, window_minutes: int = 60) -> bool:
        """Check if domain is within rate limits"""
        now = datetime.now(timezone.utc)
        window_start = now - timedelta(minutes=window_minutes)
        
        # Clean old requests
        if domain in self.rate_limits:
            self.rate_limits[domain] = [
                req_time for req_time in self.rate_limits[domain]
                if req_time > window_start
            ]
        else:
            self.rate_limits[domain] = []
        
        # Check current rate
        current_requests = len(self.rate_limits[domain])
        if current_requests >= max_requests:
            return False
        
        # Record this request
        self.rate_limits[domain].append(now)
        return True
    
    async def _check_robots_txt(self, url: str) -> Tuple[bool, str]:
        """Check robots.txt compliance"""
        try:
            parsed = urlparse(url)
            base_url = f"{parsed.scheme}://{parsed.netloc}"
            robots_url = urljoin(base_url, '/robots.txt')
            
            # Check cache
            if robots_url in self.robots_cache:
                rp, cached_time = self.robots_cache[robots_url]
                # Cache for 24 hours
                if datetime.now(timezone.utc) - cached_time < timedelta(hours=24):
                    if rp.can_fetch('*', url):
                        return True, "Allowed by robots.txt"
                    else:
                        return False, "Disallowed by robots.txt"
            
            # Fetch robots.txt
            rp = RobotFileParser()
            rp.set_url(robots_url)
            
            try:
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                    async with session.get(robots_url) as response:
                        if response.status == 200:
                            content = await response.text()
                            # Parse robots.txt content manually
                            lines = content.split('\n')
                            for line in lines:
                                line = line.strip().lower()
                                if line.startswith('disallow:'):
                                    path = line.split(':', 1)[1].strip()
                                    if path and (path == '/' or parsed.path.startswith(path)):
                                        return False, f"Path disallowed: {path}"
                            
                            # Cache successful parse
                            self.robots_cache[robots_url] = (rp, datetime.now(timezone.utc))
                            return True, "Allowed by robots.txt"
                        else:
                            # No robots.txt or error - assume allowed
                            return True, "No robots.txt found - assuming allowed"
                            
            except asyncio.TimeoutError:
                return True, "Robots.txt timeout - assuming allowed"
            except Exception as e:
                logger.warning(f"Robots.txt check failed for {robots_url}: {e}")
                return True, "Robots.txt check failed - assuming allowed"
                
        except Exception as e:
            logger.error(f"Robots.txt validation error: {e}")
            return True, "Robots.txt validation error - assuming allowed"
    
    async def _log_decision(self, url: str, allowed: bool, reason: str):
        """Log compliance decision to database"""
        try:
            decision = {
                "url": url,
                "domain": urlparse(url).netloc,
                "allowed": allowed,
                "reason": reason,
                "timestamp": datetime.now(timezone.utc),
                "user_agent": "SwiftHire-Bot/1.0"
            }
            await self.db.compliance_decisions.insert_one(decision)
        except Exception as e:
            logger.error(f"Failed to log compliance decision: {e}")
    
    async def handle_response_code(self, url: str, status_code: int):
        """Handle response codes and update domain status"""
        domain = urlparse(url).netloc
        
        if status_code == 403:
            # Forbidden - add to blocked domains temporarily
            self.blocked_domains.add(domain)
            await self._log_decision(url, False, f"Domain blocked due to 403 response")
            logger.warning(f"Domain {domain} blocked due to 403 Forbidden")
            
        elif status_code == 429:
            # Rate limited - increase backoff
            await self._log_decision(url, False, f"Domain rate limited (429)")
            logger.warning(f"Domain {domain} rate limited")
            
        elif status_code >= 500:
            # Server error - temporary backoff
            await self._log_decision(url, False, f"Server error: {status_code}")
    
    async def get_compliance_stats(self) -> Dict:
        """Get compliance statistics for admin console"""
        try:
            # Get recent decisions
            recent_decisions = await self.db.compliance_decisions.find(
                {"timestamp": {"$gte": datetime.now(timezone.utc) - timedelta(days=7)}}
            ).to_list(1000)
            
            total_decisions = len(recent_decisions)
            allowed_count = sum(1 for d in recent_decisions if d['allowed'])
            blocked_count = total_decisions - allowed_count
            
            # Domain statistics
            domain_stats = {}
            for decision in recent_decisions:
                domain = decision['domain']
                if domain not in domain_stats:
                    domain_stats[domain] = {'allowed': 0, 'blocked': 0}
                
                if decision['allowed']:
                    domain_stats[domain]['allowed'] += 1
                else:
                    domain_stats[domain]['blocked'] += 1
            
            return {
                "total_decisions": total_decisions,
                "allowed_count": allowed_count, 
                "blocked_count": blocked_count,
                "blocked_domains": list(self.blocked_domains),
                "whitelisted_domains": list(self.whitelisted_domains),
                "domain_stats": domain_stats,
                "active_rate_limits": len(self.rate_limits)
            }
            
        except Exception as e:
            logger.error(f"Failed to get compliance stats: {e}")
            return {"error": str(e)}
    
    async def add_blocked_domain(self, domain: str) -> bool:
        """Add domain to blocked list"""
        self.blocked_domains.add(domain.lower())
        await self._log_decision(f"https://{domain}", False, "Manually blocked via admin")
        return True
    
    async def remove_blocked_domain(self, domain: str) -> bool:
        """Remove domain from blocked list"""
        self.blocked_domains.discard(domain.lower())
        return True
    
    async def add_whitelisted_domain(self, domain: str) -> bool:
        """Add domain to whitelist"""
        self.whitelisted_domains.add(domain.lower())
        await self._log_decision(f"https://{domain}", True, "Manually whitelisted via admin")
        return True
    
    async def remove_whitelisted_domain(self, domain: str) -> bool:
        """Remove domain from whitelist"""
        self.whitelisted_domains.discard(domain.lower())
        return True