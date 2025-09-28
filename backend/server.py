from fastapi import FastAPI, APIRouter, HTTPException, Depends, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import json
import asyncio
from emergentintegrations.llm.chat import LlmChat, UserMessage
import httpx
from hashlib import sha256
import io
import PyPDF2
import re
import time

# Import our new modules
from cache import cache, job_search_key, job_explanation_key, user_profile_key, job_recommendations_key
from compliance import ComplianceManager
from performance import perf_monitor, monitor_performance

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Initialize compliance manager
compliance_manager = ComplianceManager(db)

# Create the main app without a prefix
app = FastAPI(title="SwiftHire API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer(auto_error=False)

# LLM Chat instances
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')

# Models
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

# LLM Task Router
class LLMTaskRouter:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.openai_chat = None
        self.claude_chat = None
        
    def get_openai_chat(self, session_id: str = None):
        if not session_id:
            session_id = f"openai-{uuid.uuid4()}"
        return LlmChat(
            api_key=self.api_key,
            session_id=session_id,
            system_message="You are an expert HR assistant and resume parser."
        ).with_model("openai", "gpt-5")
    
    def get_claude_chat(self, session_id: str = None):
        if not session_id:
            session_id = f"claude-{uuid.uuid4()}"
        return LlmChat(
            api_key=self.api_key,
            session_id=session_id,
            system_message="You are an expert HR assistant and resume parser."
        ).with_model("anthropic", "claude-3-7-sonnet-20250219")
    
    async def parse_resume_text(self, resume_text: str, max_retries: int = 2) -> Dict[str, Any]:
        """Parse resume text with structured JSON output"""
        prompt = f"""
        Parse the following resume and extract structured information. Return ONLY valid JSON with this exact structure:
        {{
            "personal_info": {{
                "name": "string",
                "email": "string", 
                "phone": "string",
                "location": "string"
            }},
            "summary": "string",
            "skills": ["skill1", "skill2"],
            "experience": [
                {{
                    "title": "string",
                    "company": "string", 
                    "duration": "string",
                    "description": "string"
                }}
            ],
            "education": [
                {{
                    "degree": "string",
                    "institution": "string",
                    "year": "string"
                }}
            ],
            "seniority_level": "entry|mid|senior|lead|executive"
        }}
        
        Resume text:
        {resume_text}
        """
        
        for attempt in range(max_retries + 1):
            try:
                # Try OpenAI first
                chat = self.get_openai_chat()
                message = UserMessage(text=prompt)
                response = await chat.send_message(message)
                
                # Parse JSON response
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
                    
            except Exception as e:
                logging.error(f"OpenAI parse attempt {attempt + 1} failed: {e}")
                if attempt < max_retries:
                    # Fallback to Claude
                    try:
                        chat = self.get_claude_chat()
                        message = UserMessage(text=prompt)
                        response = await chat.send_message(message)
                        
                        json_match = re.search(r'\{.*\}', response, re.DOTALL)
                        if json_match:
                            return json.loads(json_match.group())
                    except Exception as claude_error:
                        logging.error(f"Claude fallback failed: {claude_error}")
                        
        # Return basic fallback structure
        return {
            "personal_info": {"name": "", "email": "", "phone": "", "location": ""},
            "summary": "",
            "skills": [],
            "experience": [],
            "education": [],
            "seniority_level": "mid"
        }
    
    async def match_jobs_explanation(self, user_profile: Dict[str, Any], job: Job) -> Dict[str, Any]:
        """Generate explanation for job match"""
        user_skills = user_profile.get('resume_parsed_json', {}).get('skills', [])
        user_experience = user_profile.get('resume_parsed_json', {}).get('experience', [])
        user_seniority = user_profile.get('resume_parsed_json', {}).get('seniority_level', 'mid')
        
        prompt = f"""
        Analyze why this job matches the candidate and provide a structured explanation. 
        Return ONLY valid JSON with this structure:
        {{
            "overall_score": 0.85,
            "skill_matches": ["Python", "React", "AWS"],
            "missing_skills": ["Kubernetes", "GraphQL"],
            "seniority_match": true,
            "location_match": true,
            "summary": "Great match because...",
            "pros": ["Strong technical fit", "Right seniority level"],
            "cons": ["Missing some preferred skills"]
        }}
        
        Candidate Profile:
        - Skills: {', '.join(user_skills)}
        - Seniority: {user_seniority}
        - Experience: {len(user_experience)} roles
        
        Job Details:
        - Title: {job.title}
        - Company: {job.company}
        - Required Skills: {', '.join(job.skills_extracted)}
        - Seniority: {job.seniority}
        - Location: {job.location_norm}
        - Remote: {job.remote_flag}
        """
        
        try:
            chat = self.get_openai_chat()
            message = UserMessage(text=prompt)
            response = await chat.send_message(message)
            
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
                
        except Exception as e:
            logging.error(f"Match explanation failed: {e}")
            
        # Fallback explanation
        skill_overlap = set(user_skills) & set(job.skills_extracted)
        return {
            "overall_score": len(skill_overlap) / max(len(job.skills_extracted), 1) if job.skills_extracted else 0.5,
            "skill_matches": list(skill_overlap),
            "missing_skills": list(set(job.skills_extracted) - set(user_skills)),
            "seniority_match": user_seniority == job.seniority,
            "location_match": job.remote_flag,
            "summary": f"Match based on {len(skill_overlap)} overlapping skills",
            "pros": [f"{len(skill_overlap)} skill matches"],
            "cons": ["Limited analysis available"]
        }

# Initialize LLM router
llm_router = LLMTaskRouter(EMERGENT_LLM_KEY)

# Helper functions
def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF bytes"""
    try:
        pdf_file = io.BytesIO(file_bytes)
        pdf_reader = PyPDF2.PdfReader(pdf_file)
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text()
        return text
    except Exception as e:
        logging.error(f"PDF extraction failed: {e}")
        return ""

def calculate_job_score(user_profile: Dict[str, Any], job: Job) -> float:
    """Calculate basic job match score"""
    score = 0.0
    
    # Skill matching (40% of score)
    user_skills = set(skill.lower() for skill in user_profile.get('resume_parsed_json', {}).get('skills', []))
    job_skills = set(skill.lower() for skill in job.skills_extracted)
    
    if job_skills:
        skill_overlap = len(user_skills & job_skills)
        skill_score = skill_overlap / len(job_skills)
        score += skill_score * 0.4
    
    # Seniority matching (30% of score)
    user_seniority = user_profile.get('resume_parsed_json', {}).get('seniority_level', 'mid')
    if user_seniority == job.seniority:
        score += 0.3
    
    # Recency bonus (20% of score)
    job_posted_at = job.posted_at
    now = datetime.now(timezone.utc)
    
    # Handle timezone comparison properly
    if job_posted_at.tzinfo is None:
        job_posted_at = job_posted_at.replace(tzinfo=timezone.utc)
    
    days_old = (now - job_posted_at).days
    if days_old <= 7:
        score += 0.2
    elif days_old <= 30:
        score += 0.1
    
    # Location/remote (10% of score)
    if job.remote_flag:
        score += 0.1
    
    return min(score, 1.0)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Optional[User]:
    """Get current user from session token"""
    if not credentials:
        return None
        
    session_token = credentials.credentials
    
    # Find session in database
    session = await db.auth_sessions.find_one({"session_token": session_token})
    if not session:
        return None
    
    # Handle timezone comparison properly
    expires_at = session['expires_at']
    now = datetime.now(timezone.utc)
    
    # If expires_at is naive, make it timezone-aware (assume UTC)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    
    if expires_at < now:
        # Session expired, clean it up
        await db.auth_sessions.delete_one({"session_token": session_token})
        return None
        
    # Get user
    user_doc = await db.users.find_one({"id": session['user_id']})
    if not user_doc:
        return None
        
    return User(**user_doc)

# Auth endpoints
@api_router.post("/auth/session")
async def create_session_from_emergent(session_id: str):
    """Exchange Emergent session ID for user session"""
    try:
        # Call Emergent auth service
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": session_id}
            )
            
        if response.status_code != 200:
            raise HTTPException(status_code=400, detail="Invalid session ID")
            
        session_data = SessionData(**response.json())
        
        # Check if user exists
        existing_user = await db.users.find_one({"email": session_data.email})
        
        if not existing_user:
            # Create new user
            new_user = User(
                email=session_data.email,
                name=session_data.name,
                picture=session_data.picture
            )
            await db.users.insert_one(new_user.dict())
            user_id = new_user.id
        else:
            user_id = existing_user['id']
        
        # Create session
        auth_session = AuthSession(
            user_id=user_id,
            session_token=session_data.session_token,
            expires_at=datetime.now(timezone.utc) + timedelta(days=7)
        )
        
        await db.auth_sessions.insert_one(auth_session.dict())
        
        return {"session_token": session_data.session_token, "user_id": user_id}
        
    except Exception as e:
        logging.error(f"Session creation failed: {e}")
        raise HTTPException(status_code=500, detail="Session creation failed")

@api_router.get("/auth/me")
async def get_me(current_user: User = Depends(get_current_user)):
    """Get current user profile"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return current_user

@api_router.post("/auth/logout")
async def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Logout user"""
    if credentials:
        await db.auth_sessions.delete_one({"session_token": credentials.credentials})
    return {"message": "Logged out successfully"}

# Resume endpoints  
@api_router.post("/resume/upload")
@monitor_performance("resume_upload")
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """Upload and parse resume"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
        
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    try:
        # Read file
        file_bytes = await file.read()
        text = extract_text_from_pdf(file_bytes)
        
        if not text.strip():
            raise HTTPException(status_code=400, detail="Could not extract text from PDF")
        
        # Parse with LLM
        parsed_data = await llm_router.parse_resume_text(text)
        
        # Update user profile
        await db.users.update_one(
            {"id": current_user.id},
            {"$set": {"resume_parsed_json": parsed_data}}
        )
        
        # Store parse result
        result = ResumeParseResult(
            user_id=current_user.id,
            parsed_data=parsed_data
        )
        
        await db.resume_parses.insert_one(result.dict())
        
        # Clear user's cached data
        await cache.delete(user_profile_key(current_user.id))
        await cache.delete(job_recommendations_key(current_user.id))
        
        return {"message": "Resume parsed successfully", "data": parsed_data}
        
    except Exception as e:
        logging.error(f"Resume upload failed: {e}")
        raise HTTPException(status_code=500, detail="Resume processing failed")

# Job endpoints
@api_router.get("/jobs/search")
@monitor_performance("job_search")
async def search_jobs(
    query: Optional[str] = None,
    location: Optional[str] = None,
    remote: Optional[bool] = None,
    limit: int = 10,
    current_user: User = Depends(get_current_user)
):
    """Search and match jobs for user"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    try:
        # Check cache first
        cache_key = job_search_key(query or "", location or "", remote or False, current_user.id)
        cached_results = await cache.get(cache_key)
        if cached_results:
            return cached_results
        
        # Build MongoDB filter
        filter_query = {}
        
        if query:
            filter_query["$or"] = [
                {"title": {"$regex": query, "$options": "i"}},
                {"company": {"$regex": query, "$options": "i"}},
                {"skills_extracted": {"$in": [query]}}
            ]
            
        if location:
            filter_query["location_norm"] = {"$regex": location, "$options": "i"}
            
        if remote is not None:
            filter_query["remote_flag"] = remote
        
        # Get jobs from database
        jobs_cursor = db.jobs.find(filter_query).limit(limit * 2)  # Get more for ranking
        jobs_docs = await jobs_cursor.to_list(length=None)
        
        if not jobs_docs:
            result = {"matches": [], "total": 0}
            await cache.set(cache_key, result, ttl=1800)  # Cache for 30 minutes
            return result
        
        jobs = [Job(**job_doc) for job_doc in jobs_docs]
        
        # Get user profile (cached)
        user_profile = await get_cached_user_profile(current_user.id)
        
        # Calculate scores and explanations
        job_matches = []
        for job in jobs:
            score = calculate_job_score(user_profile, job)
            
            # Check for cached explanation
            explanation_key = job_explanation_key(current_user.id, job.id)
            explanation = await cache.get(explanation_key)
            
            if not explanation:
                explanation = await llm_router.match_jobs_explanation(user_profile, job)
                await cache.set(explanation_key, explanation, ttl=7200)  # Cache for 2 hours
            
            job_matches.append(JobMatch(
                job=job,
                score=score,
                explanation=explanation
            ))
        
        # Sort by score and take top results
        job_matches.sort(key=lambda x: x.score, reverse=True)
        top_matches = job_matches[:limit]
        
        result = {
            "matches": [match.dict() for match in top_matches],
            "total": len(top_matches)
        }
        
        # Cache results
        await cache.set(cache_key, result, ttl=1800)  # Cache for 30 minutes
        
        return result
        
    except Exception as e:
        logging.error(f"Job search failed: {e}")
        raise HTTPException(status_code=500, detail="Job search failed")

@api_router.get("/jobs/recommendations")
@monitor_performance("job_recommendations")
async def get_job_recommendations(
    limit: int = 10,
    current_user: User = Depends(get_current_user)
):
    """Get personalized job recommendations"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    # Check cache first
    cache_key = job_recommendations_key(current_user.id)
    cached_recommendations = await cache.get(cache_key)
    if cached_recommendations:
        return cached_recommendations
    
    # Get user's skills and preferences from parsed resume
    user_profile = await get_cached_user_profile(current_user.id)
    
    if not user_profile.get('resume_parsed_json'):
        # Return some sample jobs if no resume parsed yet
        jobs_docs = await db.jobs.find().limit(limit).to_list(length=None)
        jobs = [Job(**job_doc) for job_doc in jobs_docs]
        result = {
            "matches": [{"job": job.dict(), "score": 0.5, "explanation": {"summary": "Upload resume for personalized matches"}} for job in jobs],
            "total": len(jobs)
        }
        await cache.set(cache_key, result, ttl=1800)
        return result
    
    # Use the same logic as search but without filters
    return await search_jobs(limit=limit, current_user=current_user)

async def get_cached_user_profile(user_id: str) -> Dict[str, Any]:
    """Get user profile with caching"""
    cache_key = user_profile_key(user_id)
    cached_profile = await cache.get(cache_key)
    
    if cached_profile:
        return cached_profile
    
    # Fetch from database
    user_doc = await db.users.find_one({"id": user_id})
    if user_doc:
        await cache.set(cache_key, user_doc, ttl=3600)  # Cache for 1 hour
        return user_doc
    
    return {}

# Admin endpoints
@api_router.get("/admin/performance")
@monitor_performance("admin_performance")
async def get_performance_stats():
    """Get performance statistics"""
    return {
        "performance": perf_monitor.get_stats(),
        "cache": await cache.get_stats()
    }

@api_router.get("/admin/compliance")
@monitor_performance("admin_compliance")
async def get_compliance_stats():
    """Get compliance statistics"""
    return await compliance_manager.get_compliance_stats()

@api_router.post("/admin/compliance/block-domain")
async def block_domain(domain: str):
    """Block a domain from crawling"""
    success = await compliance_manager.add_blocked_domain(domain)
    return {"success": success, "message": f"Domain {domain} blocked"}

@api_router.delete("/admin/compliance/block-domain")
async def unblock_domain(domain: str):
    """Unblock a domain"""
    success = await compliance_manager.remove_blocked_domain(domain)
    return {"success": success, "message": f"Domain {domain} unblocked"}

@api_router.post("/admin/compliance/whitelist-domain")
async def whitelist_domain(domain: str):
    """Whitelist a domain"""
    success = await compliance_manager.add_whitelisted_domain(domain)
    return {"success": success, "message": f"Domain {domain} whitelisted"}

# Seed some sample jobs for demo
async def seed_sample_jobs():
    """Add sample jobs to database"""
    sample_jobs = [
        {
            "title": "Senior Full Stack Developer",
            "company": "TechCorp Inc",
            "location_norm": "San Francisco, CA",
            "remote_flag": True,
            "salary_min": 120000,
            "salary_max": 180000,
            "seniority": "senior",
            "skills_extracted": ["Python", "React", "Node.js", "PostgreSQL", "AWS"],
            "description_clean": "Join our team building scalable web applications. We use modern tech stack and value work-life balance.",
            "source_url": "https://example.com/job1",
            "source_domain": "example.com"
        },
        {
            "title": "Frontend React Developer",
            "company": "StartupXYZ",
            "location_norm": "New York, NY", 
            "remote_flag": True,
            "salary_min": 80000,
            "salary_max": 120000,
            "seniority": "mid",
            "skills_extracted": ["React", "TypeScript", "JavaScript", "CSS", "Redux"],
            "description_clean": "Build beautiful user interfaces for our growing SaaS platform. Remote-first company.",
            "source_url": "https://example.com/job2",
            "source_domain": "example.com"
        },
        {
            "title": "Python Backend Engineer",
            "company": "Data Solutions Ltd",
            "location_norm": "Austin, TX",
            "remote_flag": False,
            "salary_min": 90000,
            "salary_max": 140000, 
            "seniority": "mid",
            "skills_extracted": ["Python", "Django", "PostgreSQL", "Redis", "Docker"],
            "description_clean": "Work on data processing pipelines and API development. Great benefits and team culture.",
            "source_url": "https://example.com/job3",
            "source_domain": "example.com"
        },
        {
            "title": "ML Engineer",
            "company": "AI Innovations",
            "location_norm": "Seattle, WA",
            "remote_flag": True,
            "salary_min": 140000,
            "salary_max": 200000,
            "seniority": "senior",
            "skills_extracted": ["Python", "TensorFlow", "PyTorch", "AWS", "Kubernetes"],
            "description_clean": "Build and deploy machine learning models at scale. Cutting-edge research environment.",
            "source_url": "https://example.com/job4", 
            "source_domain": "example.com"
        },
        {
            "title": "DevOps Engineer",
            "company": "Cloud Systems Corp",
            "location_norm": "Denver, CO",
            "remote_flag": True,
            "salary_min": 100000,
            "salary_max": 150000,
            "seniority": "mid",
            "skills_extracted": ["AWS", "Kubernetes", "Docker", "Terraform", "Python"],
            "description_clean": "Manage cloud infrastructure and CI/CD pipelines. Strong focus on automation.",
            "source_url": "https://example.com/job5",
            "source_domain": "example.com"
        },
        {
            "title": "AI Engineer - Generative AI",
            "company": "NTT Data",
            "location_norm": "Remote",
            "remote_flag": True,
            "salary_min": 150000,
            "salary_max": 220000,
            "seniority": "senior",
            "skills_extracted": ["Python", "LangChain", "RAG", "LLMs", "TensorFlow", "PyTorch", "OpenAI", "Hugging Face"],
            "description_clean": "Build and deploy generative AI solutions using LLMs, RAG, and advanced ML techniques. Work with cutting-edge AI technologies.",
            "source_url": "https://example.com/job6",
            "source_domain": "example.com"
        }
    ]
    
    # Check if we already have jobs
    existing_count = await db.jobs.count_documents({})
    if existing_count == 0:
        # Create Job objects and insert
        for job_data in sample_jobs:
            job = Job(**job_data)
            job.hash = sha256(f"{job.company}|{job.title}|{job.location_norm}".encode()).hexdigest()
            await db.jobs.insert_one(job.dict())
        logging.info(f"Seeded {len(sample_jobs)} sample jobs")

# Basic health check
@api_router.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add OPTIONS handler for CORS preflight
@app.options("/{path:path}")
async def options_handler(path: str):
    return {"message": "OK"}

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_db():
    """Initialize database and cache"""
    await cache.connect()
    await seed_sample_jobs()
    logger.info("SwiftHire API started successfully with Redis caching")

@app.on_event("shutdown") 
async def shutdown_db_client():
    await cache.disconnect()
    client.close()