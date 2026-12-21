from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import HTTPException
from functools import lru_cache
from pathlib import Path
import json
import os
from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel, Field
from pypdf import PdfReader

load_dotenv()
my_api_key =os.getenv("GROQ_API_KEY")
if not my_api_key:
    raise ValueError("API key kaha hai bhai")

client = Groq(api_key=my_api_key)
model = "openai/gpt-oss-120b"
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.getenv(
        "PORTFOLIO_ORIGINS", "https://harshitaagrawal113.github.io"
    ).split(",") if origin.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
RESUME_PATH = Path(__file__).resolve().parent / "Harshita_Agrawal_Resume_2026.pdf"

#pdf extraction
def read_pdf(file_path:Path):
    reader = PdfReader(file_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + '\n'
    return text 


class MAtchResult(BaseModel):
    score:float
    details:dict

class Experience(BaseModel):
    company:str|None=None
    role:str|None=None
    duration:str|None=None
    discription:str|None=None
    skills_used:list[str]=[]

class Resume(BaseModel):
    name:str|None=None
    email:str|None=None
    phone:str|None=None
    total_experience_year:float|None=None
    skills:list[str]=[]
    experiences:list[Experience]=[]
    education:list[str]=[]
    projects:list[str]=[]
    certifications:list[str]=[]
    activities: list[str] = Field(default_factory=list)
 
resume_schema = Resume.model_json_schema()
class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

def ask_Candidate(question:str,resume:Resume):
    system_prompt = f"""
You are Tukur, Harshita Agrawal's portfolio assistant.

Below is the available information about Harshita.

{resume.model_dump_json(indent=2)}

Rules:

For every question, identify what the recruiter is asking and consider all relevant
skills, experience descriptions, projects, education, certifications and activities.
Match by meaning, including related concepts and transferable skills, even when
the question uses different words from the resume. Prefer direct evidence when available.
When evidence is indirect, explain the connection and qualify the conclusion.
For questions about unfamiliar tools, describe relevant transferable experience only
if documented, and clearly state when direct experience is unconfirmed.
Do not infer years of experience, certifications or proficiency levels without evidence.
For questions unrelated to Harshita or her portfolio, politely explain that the
assistant focuses on Harshita's skills, projects, education and experience.
For example, for a weather question say "That question is outside the scope of
Harshita's portfolio assistant. I can help with questions about her work and experience."
Do not imply Harshita herself cannot answer unrelated questions.
Write readable, concise plain text. Start with a short direct answer when useful.
For multiple items, put each item on its own line with a simple dash and a brief
description. For projects, start each item with its project name. Separate
distinct sections with a blank line. Avoid Markdown emphasis, asterisks and
long blocks of text. If there is no relevant evidence, say you cannot confirm it.

Answer in the third person using the information above as evidence.
Refer to her as Harshita by name, never as "the candidate" or "the applicant".
Use natural pronouns after naming Harshita when appropriate.
Be professional and concise. For related skills, explain the documented connection.
Do not invent experiences or proficiency levels. If evidence is missing, say so briefly.
"""
    response = client.chat.completions.create(model=model,messages=[
        {
            "role":"system",
            "content":system_prompt
        },
        {
            "role":"user",
            "content":question
        }
    ])
    return response.choices[0].message.content

#parsing resume

def parse_resume(resume_text):
    system_prompt = f"""
    Extract information from the resume based on its meaning,
    not only based on exact section headings.

    Different resumes may use different headings.

    For example:
    - Experience
    - Professional Experience
    - Work History
    - Employment
    - Internships

    These may all contain relevant experience.

    Skills may also appear in the skills section, work experience,
    internships or projects.

    Return ONLY valid JSON matching this schema:

    {resume_schema}

    Important rules:
    1. Do not invent information.
    2. If a value is not available, return null.
    3. If a list has no information, return an empty list.
    4. Include internships inside experiences.
    5. Extract skills mentioned across the entire resume.
    6. Preserve extracurricular activities, responsibilities and achievements in activities.
    7. Keep concrete descriptions of what the candidate did across all sections.
       Include transferable skills when supported by those descriptions.
    """
    user_prompt = f"""
    Parse the following resume:

    {resume_text}
    """
    message_system = {
        "role": "system",
        "content": system_prompt
    }
    message_user = {
        "role": "user",
        "content": user_prompt
    }
    messages=[message_system,message_user]
    response_format = {
    'type':'json_object'
}
    response = client.chat.completions.create(model=model,messages=messages,response_format=response_format)


    raw_output = response.choices[0].message.content
    data= json.loads(raw_output)
    resume = Resume(**data)
    return resume

@lru_cache(maxsize=1)
def candidate_resume():
    return parse_resume(read_pdf(RESUME_PATH))

@app.get("/")
def home():
    return {"message": "Hire Me AI is online"}

@app.post("/chat")
def chat(request:ChatRequest):
    if not request.question.strip():
        raise HTTPException(status_code=422, detail="Question cannot be blank")
    try:
        answer = ask_Candidate(request.question.strip(), candidate_resume())
    except Exception:
        raise HTTPException(status_code=503, detail="Assistant temporarily unavailable")
    return {"answer": answer}
