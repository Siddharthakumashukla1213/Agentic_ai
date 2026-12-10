# AI-Powered Resume Parser and Job Matching System

## 1. Project Overview

The AI-Powered Resume Parser and Job Matching System is an LLM-based application designed to automate the initial resume screening process.

The system extracts structured information from job descriptions and candidate resumes, evaluates how well each candidate matches a given job, and ranks candidates based on their match scores.

It uses the Groq API with the `openai/gpt-oss-120b` model to perform information extraction and candidate evaluation. Pydantic is used to validate and structure the generated JSON responses.

The application supports PDF and DOCX resume formats and can process multiple resumes in a directory.

### Key Features

- Job description analysis and requirement extraction.
- Resume parsing from PDF and DOCX files.
- Structured information extraction using LLMs.
- Pydantic-based data validation.
- Candidate-to-job matching.
- Identification of matching and missing skills.
- Experience and education requirement evaluation.
- Candidate match scoring.
- Automatic candidate ranking.
- Error handling during batch processing.

---

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Groq API | LLM inference and text processing |
| GPT-OSS-120B | Job description extraction, resume parsing and matching |
| Pydantic | Data modelling and JSON validation |
| PyPDF | Extracting text from PDF resumes |
| python-docx | Extracting text from DOCX resumes |
| python-dotenv | Managing environment variables |
| pathlib | File and directory management |
| JSON | Structured data exchange |

---

## 3. System Architecture

The application follows a sequential processing architecture.

### Overall workflow

1. Load the API key and initialize the Groq client.
2. Pass the job description to the LLM.
3. Extract structured job requirements.
4. Scan the resume directory.
5. Read each PDF or DOCX resume.
6. Send extracted resume text to the LLM.
7. Convert the extracted information into a validated Pydantic object.
8. Compare the structured resume with the structured job requirements.
9. Generate a match score and evaluation details.
10. Rank all successfully processed candidates.

### Architecture diagram

```text
              START
                |
                v
       Load Environment Variables
                |
                v
         Initialize Groq Client
                |
                v
         Input Job Description
                |
                v
       LLM: Job Description Parser
                |
                v
        Structured Job Data
                |
                v
        Scan Resumes Directory
                |
                v
       Read PDF / DOCX Resume
                |
                v
         Extract Resume Text
                |
                v
         LLM: Resume Parser
                |
                v
        Structured Resume Data
                |
                v
       Pydantic Validation
                |
                v
       LLM: Resume Job Matching
                |
                v
         Match Score + Details
                |
                v
         Store Candidate Result
                |
                v
        Process Next Resume
                |
                v
        Rank All Candidates
                |
                v
        Display Top and Bottom 2
                |
                v
               END
```

---

## 4. Project Structure

```text
resume_parser/
│
├── main.py
│
├── .env
│
├── .gitignore
│
└── resumes/
    ├── resume1.pdf
    ├── resume2.docx
    ├── resume3.pdf
    └── resume4.docx
```

### File descriptions

| File/Directory | Description |
|---|---|
| `main.py` | Contains the complete resume parsing and matching implementation. |
| `.env` | Stores the Groq API key. |
| `.gitignore` | Prevents sensitive files from being committed to Git. |
| `resumes/` | Contains candidate resumes for processing. |

---

## 5. Module-wise Explanation

### 5.1 Environment Configuration and LLM Initialization

The application uses `python-dotenv` to load environment variables from the `.env` file.

The Groq client is initialized using the API key.

```python
load_dotenv()

my_api_key = os.getenv("GROQ_API_KEY")

if not my_api_key:
    raise ValueError("GROQ_API_KEY not found")

client = Groq(api_key=my_api_key)

model = "openai/gpt-oss-120b"
```

**Purpose:**
- Securely manage API credentials.
- Initialize the Groq client.
- Specify the LLM used throughout the application.

### 5.2 Job Description Extraction

The job description is provided as input to the LLM.

The model identifies important job requirements and converts them into structured JSON.

A Pydantic model defines the expected output structure.

```python
class JobD(BaseModel):
    role: str | None = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    minimum_experience: float | None = None
    experience_requirement: str | None = None
    education_requirement: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
```

**Information extracted:**

- Job role.
- Required technical skills.
- Preferred skills.
- Minimum experience.
- Experience conditions.
- Educational qualifications.
- Job responsibilities.

The schema is converted into JSON Schema using:

```python
job_schema = JobD.model_json_schema()
```

The schema is included in the system prompt to guide the LLM's response.

The generated JSON is validated using:

```python
job = JobD.model_validate_json(answer)
```

This ensures that the extracted job information follows the expected structure.

### 5.3 Resume Reading and Text Extraction

The application supports two document formats:

**PDF extraction**

The PyPDF library reads PDF documents and extracts text page by page.

```python
reader = PdfReader(str(file_path))

for page in reader.pages:
    page_text = page.extract_text()
```

**DOCX extraction**

The python-docx library extracts:

- Paragraph text.
- Table contents.
- Text from individual table cells.

The `read_resume()` function identifies the file extension and calls the appropriate extraction function.

Supported formats:

- `.pdf`
- `.docx`

### 5.4 Resume Information Extraction

After extracting the raw text, the application sends it to the LLM for structured information extraction.

The Pydantic models define the candidate data structure.

**Experience model**

```python
class Experience(BaseModel):
    company: str | None = None
    role: str | None = None
    duration: str | None = None
    description: str | None = None
    skills_used: list[str] = Field(default_factory=list)
    is_internship: bool | None = None
```

**Resume model**

```python
class Resume(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    total_yoe: float | None = None
    skills: list[str] = Field(default_factory=list)
    experiences: list[Experience] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
```

**Information extracted:**

| Category | Extracted information |
|---|---|
| Personal information | Name, email and phone |
| Experience | Company, role, duration and description |
| Skills | Technical and other listed skills |
| Education | Degrees and qualifications |
| Projects | Project descriptions |
| Certifications | Professional and technical certifications |

The LLM generates JSON, which is validated using:

```python
resume = Resume.model_validate_json(answer)
```

This converts the response into a structured Resume object.

### 5.5 Candidate Matching and Evaluation

The `final_score()` function compares the extracted job requirements with the candidate's structured resume.

Both objects are converted into JSON representations using:

```python
job.model_dump_json(indent=2)

resume.model_dump_json(indent=2)
```

The LLM receives:

- Job description data.
- Candidate resume data.
- Matching instructions.
- The expected output schema.

The model evaluates the candidate based on the available evidence.

**Matching criteria:**

1. Matching skills.
2. Missing skills.
3. Experience requirement.
4. Educational qualification.
5. Overall match percentage.
6. Final evaluation verdict.

### 5.6 Matching Result Structure

The output is defined using Pydantic models.

```python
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
```

The matching result includes:

| Field | Description |
|---|---|
| `score` | Overall candidate match score between 0 and 100 |
| `candidate_name` | Candidate's name |
| `matching_skills` | Skills supported by resume evidence |
| `missing_skills` | Job requirements not demonstrated in the resume |
| `experience_requirement_met` | Whether the experience requirement is met |
| `education_match` | Education matching assessment |
| `verdict` | Short candidate evaluation |

The generated JSON is validated using:

```python
result = MatchResult.model_validate_json(answer)
```

The score is generated by the LLM and is an estimated match percentage, not a mathematically calibrated probability of hiring success.

### 5.7 Batch Resume Processing

The application scans the `resumes/` directory using `pathlib`.

```python
resume_folder = Path("resumes")

for file_path in resume_folder.iterdir():
```

For each supported file:

1. Read the resume.
2. Extract the text.
3. Parse candidate information.
4. Match the candidate against the job.
5. Store the candidate's score and evaluation details.

A `try-except` block ensures that an error in processing one resume does not stop the remaining files from being processed.

Candidate results are stored in the `all_results` list.

### 5.8 Candidate Ranking

After processing all resumes, the results are sorted in descending order of match score.

```python
all_results.sort(
    key=lambda candidate: candidate["score"],
    reverse=True
)
```

The application then extracts:

```python
top2 = all_results[:2]

worst2 = all_results[-2:]
```

**Output:**

- Top two highest-scoring candidates.
- Bottom two lowest-scoring candidates.
- Complete ranked candidate list.

---

## 6. Installation and Setup

### Step 1: Install Python

Install a compatible Python version and verify the installation.

```bash
python --version
```

### Step 2: Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### Step 3: Install dependencies

```bash
pip install groq python-dotenv pydantic pypdf python-docx
```

### Step 4: Configure the API key

Create a `.env` file in the project root.

```env
GROQ_API_KEY=your_groq_api_key
```

Obtain the API key from the Groq developer platform.

### Step 5: Prepare resumes

Create a directory named `resumes` and place the candidate PDF and DOCX files inside it.

### Step 6: Run the application

```bash
python main.py
```

---

## 7. Expected Output

The application displays the processing status and candidate evaluation.

Example output:

```text
Connected to LLM: True

Processing: resume1.pdf

Candidate: Candidate A
Score: 85.0
Verdict: Strong match

Processing: resume2.docx

Candidate: Candidate B
Score: 72.0
Verdict: Moderate match

========== TOP 2 CANDIDATES ==========

Candidate A - 85.0
Candidate B - 72.0

========== BOTTOM 2 CANDIDATES ==========

Candidate B - 72.0
```

*Note: The candidate names, scores and verdicts above are illustrative examples, not actual execution results.*

---

## 8. Error Handling and Validation

The application includes several basic validation and error-handling mechanisms.

| Scenario | Handling |
|---|---|
| Missing API key | Raises a ValueError |
| Missing resume directory | Raises FileNotFoundError |
| Unsupported document extension | Raises ValueError |
| Empty extracted resume text | Skips the resume |
| Invalid LLM JSON | Pydantic validation raises an error |
| Individual resume processing failure | Catches the exception and continues |
| No successfully processed resumes | Displays an appropriate message |

---

## 9. Current Limitations

The current implementation is a prototype and has the following limitations:

1. **Scanned PDF support:** PyPDF extracts embedded text but does not perform OCR on scanned documents.

2. **LLM-generated scores:** Match percentages are model-generated estimates and may vary between evaluations.

3. **Experience calculation:** Total experience depends on the information and dates available in the resume. It may not always be possible to calculate accurately.

4. **Semantic matching:** Related skills may be incorrectly classified as matching or missing.

5. **API rate limits:** Large batches may encounter API rate limits or temporary failures.

6. **No persistent database:** Candidate results are currently stored in memory and are not saved to a database.

7. **No user interface:** The application currently runs through the command line.

8. **No human review workflow:** The system generates screening recommendations but does not implement a recruiter approval interface.

---

## 10. Future Enhancements

The following features can be added to make the application more robust and production-oriented:

- OCR integration for scanned resumes.
- FastAPI backend for exposing resume parsing and matching endpoints.
- Database integration using PostgreSQL.
- Streamlit or React frontend for recruiters.
- Downloadable candidate evaluation reports.
- Configurable weighted scoring system.
- Evidence-based skill verification.
- Duplicate resume detection.
- Resume upload and management functionality.
- Asynchronous batch processing.
- Retry mechanisms and API rate-limit handling.
- Human review and candidate approval workflow.
- Authentication and role-based access control.

---

## 11. Conclusion

The AI-Powered Resume Parser and Job Matching System demonstrates how Large Language Models can be integrated into a structured document-processing and candidate-evaluation workflow.

By combining document extraction libraries, LLM-based information extraction, Pydantic validation and automated candidate ranking, the application provides a foundation for building an intelligent resume screening platform.

The system is designed to reduce repetitive manual screening work and help recruiters organize candidate information according to job requirements.

**Project Status:** Prototype / Initial Implementation

**Primary Application:** AI-powered resume parsing and job matching

**Core Technologies:** Python, Groq API, GPT-OSS-120B and Pydantic
