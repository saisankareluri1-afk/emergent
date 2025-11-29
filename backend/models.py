from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
import uuid

# Base Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    name: str
    picture: Optional[str] = None
    profile_json: Dict[str, Any] = {}
    resume_parsed_json: Dict[str, Any] = {}
    target_roles: List[str] = []
    target_locations: List[str] = []
    work_auth: Optional[str] = None
    salary_expectation: Optional[int] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserCreate(BaseModel):
    email: EmailStr
    name: str
    picture: Optional[str] = None

class Job(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    company: str
    source_url: str = ""
    source_domain: str = ""
    location_raw: str = ""
    location_norm: str = ""
    remote_flag: bool = False
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    currency: str = "USD"
    job_type: str = "full-time"
    seniority: str = "mid"
    skills_extracted: List[str] = []
    description_raw: str = ""
    description_clean: str = ""
    posted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    first_seen_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    hash: str = ""

class JobMatch(BaseModel):
    job: Job
    score: float
    explanation: Dict[str, Any]

class ResumeParseResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    parsed_data: Dict[str, Any]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class SessionData(BaseModel):
    id: str
    email: str
    name: str
    picture: str
    session_token: str

class AuthSession(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    session_token: str
    expires_at: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Response Models
class HealthResponse(BaseModel):
    status: str
    timestamp: datetime

class JobSearchResponse(BaseModel):
    matches: List[Dict[str, Any]]
    total: int
    cached: bool = False

class PerformanceStats(BaseModel):
    endpoints: Dict[str, Any]
    slow_queries: List[Dict[str, Any]]
    total_requests: int

class CacheStats(BaseModel):
    connected: bool
    used_memory: str
    hit_rate: float
    total_commands_processed: int

class ComplianceStats(BaseModel):
    total_decisions: int
    allowed_count: int
    blocked_count: int
    blocked_domains: List[str]
    whitelisted_domains: List[str]
    domain_stats: Dict[str, Any]