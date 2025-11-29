import hashlib
import io
import PyPDF2
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from models import Job

logger = logging.getLogger(__name__)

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
        logger.error(f"PDF extraction failed: {e}")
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

def generate_job_hash(company: str, title: str, location: str) -> str:
    """Generate a hash for job deduplication"""
    return hashlib.sha256(f"{company}|{title}|{location}".encode()).hexdigest()

def normalize_location(location_raw: str) -> str:
    """Normalize location string for better matching"""
    if not location_raw:
        return ""
    
    # Basic normalization - can be enhanced with more sophisticated logic
    normalized = location_raw.strip().title()
    
    # Common abbreviations
    replacements = {
        "Ca": "CA",
        "Ny": "NY",
        "Tx": "TX",
        "Fl": "FL",
        "Wa": "WA"
    }
    
    for old, new in replacements.items():
        normalized = normalized.replace(old, new)
    
    return normalized

def extract_skills_from_description(description: str) -> list:
    """Extract skills from job description using basic keyword matching"""
    # Common tech skills - this could be enhanced with ML models
    skill_keywords = [
        "python", "javascript", "java", "react", "angular", "vue", "node.js",
        "docker", "kubernetes", "aws", "azure", "gcp", "postgresql", "mysql",
        "mongodb", "redis", "tensorflow", "pytorch", "scikit-learn", "pandas",
        "numpy", "flask", "django", "fastapi", "express", "spring", "laravel",
        "git", "jenkins", "terraform", "ansible", "linux", "sql", "nosql",
        "machine learning", "artificial intelligence", "data science", "devops",
        "microservices", "api", "rest", "graphql", "ci/cd", "agile", "scrum",
        "llm", "langchain", "rag", "hugging face", "openai", "generative ai"
    ]
    
    description_lower = description.lower()
    found_skills = []
    
    for skill in skill_keywords:
        if skill in description_lower:
            found_skills.append(skill.title())
    
    return list(set(found_skills))  # Remove duplicates

def determine_seniority(title: str, description: str) -> str:
    """Determine job seniority level from title and description"""
    title_lower = title.lower()
    description_lower = description.lower()
    
    senior_keywords = ["senior", "lead", "principal", "architect", "staff", "expert"]
    junior_keywords = ["junior", "entry", "associate", "intern", "graduate"]
    
    for keyword in senior_keywords:
        if keyword in title_lower or keyword in description_lower:
            return "senior"
    
    for keyword in junior_keywords:
        if keyword in title_lower or keyword in description_lower:
            return "entry"
    
    return "mid"  # Default to mid-level

def clean_html(text: str) -> str:
    """Basic HTML tag removal"""
    import re
    # Remove HTML tags
    clean_text = re.sub(r'<[^>]+>', '', text)
    # Remove extra whitespace
    clean_text = ' '.join(clean_text.split())
    return clean_text.strip()

def validate_email(email: str) -> bool:
    """Basic email validation"""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def format_salary_range(min_salary: Optional[int], max_salary: Optional[int], currency: str = "USD") -> str:
    """Format salary range for display"""
    if min_salary and max_salary:
        return f"${min_salary:,} - ${max_salary:,} {currency}"
    elif min_salary:
        return f"${min_salary:,}+ {currency}"
    elif max_salary:
        return f"Up to ${max_salary:,} {currency}"
    else:
        return "Salary not specified"