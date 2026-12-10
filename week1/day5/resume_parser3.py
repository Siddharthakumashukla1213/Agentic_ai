
import os
import json
from pathlib import Path

from groq import Groq
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pypdf import PdfReader
from docx import Document


# ============================================================
# 1. INITIALIZATION
# ============================================================

load_dotenv()

my_api_key = os.getenv("GROQ_API_KEY")

# PREVIOUS:
# client = Groq(api_key=my_api_key)
# This could fail later with a confusing authentication error
# if the API key was missing.

# UPDATED:
# Check the API key before initializing the Groq client.
if not my_api_key:
    raise ValueError("GROQ_API_KEY not found in environment variables.")

print("Connected to LLM:", bool(my_api_key))

client = Groq(api_key=my_api_key)
model = "openai/gpt-oss-120b"


# ============================================================
# 2. JOB DESCRIPTION
# ============================================================

job_description = """
Are you a software engineer who is excited about writing clean,
well-tested code that ships to production and impacts millions
of customers?

At Amazon, you will have the opportunity to build software that
operates at massive scale while growing your technical skills.

Key job responsibilities:
- Design, develop, test, deploy, and maintain software components.
- Write logical, well-organized code using optimal data structures
  and algorithms.
- Participate in code reviews and operational support.
- Leverage generative AI tools where appropriate.
- Collaborate with team members to refactor and improve software.

Basic qualifications:
- 1+ years of non-internship professional software development experience.
- Experience programming with at least one software programming language.

Preferred qualifications:
- Bachelor's degree in computer science or equivalent.
"""


# ============================================================
# 3. PYDANTIC MODEL FOR JOB DESCRIPTION
# ============================================================

# PREVIOUS:
# class JobD(BaseModel):
#     role: str
#     preferred_skills: list[str]
#     minimum_experience: float | None
#     education_requirement: list[str]
#     responsibilities: list[str]
#
# PROBLEM:
# - Required and preferred skills were mixed together.
# - Lists could cause validation errors when the LLM returned null.
#
# UPDATED:
# - Separate required skills from preferred skills.
# - Use default_factory=list for list fields.
# - Preserve the non-internship experience requirement.

class JobD(BaseModel):
    role: str | None = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    minimum_experience: float | None = None
    experience_requirement: str | None = None
    education_requirement: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)


job_schema = JobD.model_json_schema()


# ============================================================
# 4. EXTRACT STRUCTURED INFORMATION FROM JOB DESCRIPTION
# ============================================================

system_prompt = f"""
You are an expert HR assistant.

Analyze the job description and extract its requirements.

Return only valid JSON matching this schema:
{job_schema}

Rules:
1. Extract only information explicitly supported by the job description.
2. Put mandatory qualifications in required_skills.
3. Put preferred qualifications in preferred_skills.
4. Do not invent technical skills that are not mentioned.
5. If minimum experience is specified as 1+ years,
   return minimum_experience as 1.0.
6. Preserve additional conditions such as non-internship
   professional experience in experience_requirement.
7. If information for a list is missing, return [].
8. If minimum experience is not mentioned, return null.
9. Do not return the schema itself.
"""

user_prompt = f"""
Analyze this job description:

{job_description}
"""

messages = [
    {"role": "system", "content": system_prompt},
    {"role": "user", "content": user_prompt}
]

response = client.chat.completions.create(
    model=model,
    messages=messages,
    response_format={"type": "json_object"}
)

answer = response.choices[0].message.content

# PREVIOUS:
# job_data = json.loads(answer)
# job = JobD(**job_data)

# UPDATED:
# Pydantic directly parses and validates the JSON string.
job = JobD.model_validate_json(answer)

print("\nExtracted job requirements:")
print(job.model_dump_json(indent=2))


# ============================================================
# 5. PYDANTIC MODELS FOR RESUME
# ============================================================

# PREVIOUS:
# experinces:list[Experience]=[]
# skills:list[str]=[]
#
# PROBLEM:
# - "experinces" was misspelled.
# - Mutable list defaults should be avoided.
#
# UPDATED:
# - Correct field name: experiences.
# - Field(default_factory=list) creates a fresh list per instance.

class Experience(BaseModel):
    company: str | None = None
    role: str | None = None
    duration: str | None = None
    description: str | None = None
    skills_used: list[str] = Field(default_factory=list)
    is_internship: bool | None = None


class Resume(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None

    # Extract professional, non-internship experience in years
    # when the resume provides enough information to determine it.
    total_yoe: float | None = None

    skills: list[str] = Field(default_factory=list)
    experiences: list[Experience] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


resume_schema = Resume.model_json_schema()


# ============================================================
# 6. READ PDF AND DOCX FILES
# ============================================================

def read_pdf(file_path: Path) -> str:

    reader = PdfReader(str(file_path))
    text = ""

    for page in reader.pages:

        page_text = page.extract_text()

        # PREVIOUS:
        # if page.text:
        #     text += page_text + "\n"
        #
        # PROBLEM:
        # page.text is not the extracted text variable.
        #
        # UPDATED:
        # Check page_text before appending it.

        if page_text:
            text += page_text + "\n"

    return text


def read_docx(file_path: Path) -> str:

    document = Document(str(file_path))
    text = ""

    # Extract paragraphs.
    for para in document.paragraphs:

        if para.text.strip():
            text += para.text + "\n"

    # Extract tables.
    for table in document.tables:

        for row in table.rows:

            for cell in row.cells:

                if cell.text.strip():
                    text += cell.text + "\n"

    return text


def read_resume(file_path: Path) -> str:

    # PREVIOUS:
    # if file_path.suffix().lower() == ".pdf":
    #
    # PROBLEM:
    # suffix is a property, not a function.
    #
    # UPDATED:
    # Use file_path.suffix.lower().

    if file_path.suffix.lower() == ".pdf":
        return read_pdf(file_path)

    elif file_path.suffix.lower() == ".docx":
        return read_docx(file_path)

    else:
        raise ValueError(
            f"Unsupported file format: {file_path.suffix}"
        )


# ============================================================
# 7. RESUME PARSING FUNCTION
# ============================================================

def parse_resume(resume_text: str) -> Resume:

    system_prompt = f"""
You are an expert resume parser.

Extract candidate information from the provided resume.

Return only valid JSON matching this schema:
{resume_schema}

Rules:
1. Extract only information available in the resume.
2. Do not invent skills, experience, projects, or certifications.
3. If a field is unavailable, return null for optional scalar fields.
4. For list fields with no information, return [].
5. Distinguish internships from non-internship employment.
6. Calculate total non-internship professional experience only
   when the dates and information support a reliable calculation.
7. Do not treat academic projects as professional work experience.
8. Keep project descriptions concise but meaningful.
"""

    user_prompt = f"""
Parse the following resume:

{resume_text}
"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        response_format={"type": "json_object"}
    )

    answer = response.choices[0].message.content

    # PREVIOUS:
    # raw_json = answer
    # resume_data = json.loads(raw_json)
    # resume = Resume(**resume_data)
    #
    # UPDATED:
    # Parse and validate the JSON directly using Pydantic.
    resume = Resume.model_validate_json(answer)

    return resume


# ============================================================
# 8. PYDANTIC MODELS FOR MATCHING RESULTS
# ============================================================

# PREVIOUS:
# class MatchResult(BaseModel):
#     score: float
#     details: dict
#
# PROBLEM:
# - details was unrestricted.
# - Later you referenced MarksResult, which was undefined.
#
# UPDATED:
# - Define a structured MatchDetails model.
# - Use MatchResult consistently.

class SkillEvidence(BaseModel):
    skill: str
    evidence: str


class MatchDetails(BaseModel):
    candidate_name: str | None = None
    matching_skills: list[SkillEvidence] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    experience_requirement_met: bool | None = None
    education_match: str | None = None
    verdict: str


class MatchResult(BaseModel):
    score: float = Field(ge=0, le=100)
    details: MatchDetails


match_schema = MatchResult.model_json_schema()


# ============================================================
# 9. FINAL MATCHING FUNCTION
# ============================================================

def final_score(job: JobD, resume: Resume) -> MatchResult:

    # PREVIOUS:
    # match_schema = MarksResult.model_json_schema()
    #
    # PROBLEM:
    # MarksResult was never defined.
    #
    # UPDATED:
    # Use MatchResult, the actual Pydantic model.

    system_prompt = f"""
You are an expert technical recruiter.

Compare the candidate's resume against the job requirements.

Return only valid JSON matching this schema:
{match_schema}

Evaluation rules:

1. Evaluate the candidate only using information in the resume.
2. Do not invent skills or professional experience.
3. Do not treat internships as non-internship professional experience.
4. Do not treat academic projects as professional work experience.
5. A related skill is not automatically an exact skill match.
6. Provide evidence from the resume for every matching skill.
7. List required skills that are not demonstrated as missing.
8. Evaluate education against the stated education requirement.
9. Evaluate the minimum experience requirement separately.
10. Return a score between 0 and 100.
11. Give a concise final verdict.
12. Do not automatically reject a candidate merely because
    one preferred qualification is missing.
"""

    # PREVIOUS:
    # Your original code placed all the data and instructions
    # together in one user prompt.
    #
    # UPDATED:
    # Keep evaluation rules in the system prompt and provide
    # job/resume information in the user prompt.

    user_prompt = f"""
JOB DESCRIPTION DATA:

{job.model_dump_json(indent=2)}

CANDIDATE RESUME DATA:

{resume.model_dump_json(indent=2)}

Evaluate this candidate against the job description.
"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        response_format={"type": "json_object"}
    )

    answer = response.choices[0].message.content

    # PREVIOUS:
    # data = json.loads(raw_json)
    # return MatchResult(**data)
    #
    # UPDATED:
    # Direct JSON parsing and Pydantic validation.
    result = MatchResult.model_validate_json(answer)

    return result


# ============================================================
# 10. PROCESS ALL RESUMES
# ============================================================

resume_folder = Path("resumes")
all_results = []

# PREVIOUS:
# if file_path.suffix().lower() not in ["pdf", ".docx"]:
#     continue
#
# PROBLEMS:
# - "pdf" was missing the leading dot.
# - suffix() was incorrectly called as a function.
#
# UPDATED:
# Use file_path.suffix.lower() and ".pdf".

if not resume_folder.exists():
    raise FileNotFoundError(
        f"Resume folder not found: {resume_folder.resolve()}"
    )

for file_path in resume_folder.iterdir():

    if not file_path.is_file():
        continue

    if file_path.suffix.lower() not in [".pdf", ".docx"]:
        continue

    print("\nProcessing:", file_path.name)

    try:

        # PREVIOUS:
        # resume_text = read_resume(filepath)
        #
        # PROBLEM:
        # filepath was undefined.
        #
        # UPDATED:
        # Pass the actual loop variable file_path.

        resume_text = read_resume(file_path)

        if not resume_text.strip():
            print("No readable text found. Skipping.")
            continue

        # Step 1: Parse resume.
        parsed_resume = parse_resume(resume_text)

        # Step 2: Match candidate against job.
        result = final_score(job, parsed_resume)

        # Step 3: Display candidate score.
        print("Candidate:", parsed_resume.name)
        print("Score:", result.score)
        print("Verdict:", result.details.verdict)

        # Step 4: Store candidate result.
        all_results.append({
            "name": parsed_resume.name,
            "score": result.score,
            "details": result.details.model_dump()
        })

    except Exception as e:

        # UPDATED:
        # One failed resume should not stop processing
        # the remaining resumes.
        print(f"Error processing {file_path.name}: {e}")


# ============================================================
# 11. RANK CANDIDATES
# ============================================================

# PREVIOUS:
# worst2 = all_results[-2]
#
# PROBLEM:
# This returns only one candidate.
#
# UPDATED:
# Use [-2:] to return the bottom two candidates.

if not all_results:

    print("\nNo resumes were successfully processed.")

else:

    # Sort in descending order of match score.
    all_results.sort(
        key=lambda candidate: candidate["score"],
        reverse=True
    )

    top2 = all_results[:2]
    worst2 = all_results[-2:]

    print("\n========== ALL CANDIDATES ==========")
    print(json.dumps(all_results, indent=4))

    print("\n========== TOP 2 CANDIDATES ==========")
    print(json.dumps(top2, indent=4))

    print("\n========== BOTTOM 2 CANDIDATES ==========")
    print(json.dumps(worst2, indent=4))
