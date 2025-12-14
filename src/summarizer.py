import os
import json
import requests
from dotenv import load_dotenv
import sqlite3
from datetime import datetime

# Load environment variables
load_dotenv()

# API configuration
OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY')
OPENROUTER_MODEL_NAME = os.getenv('OPENROUTER_MODEL_NAME', 'openai/gpt-oss-120b:free')
OPENROUTER_URL = 'https://openrouter.ai/api/v1/chat/completions'

def get_resumes_without_summary():
    """Get resumes that don't have structured summary yet"""
    conn = sqlite3.connect('db/resumes.db')
    c = conn.cursor()
    c.execute('SELECT id, filename, name, email, phone, markdown FROM resumes WHERE structured_summary IS NULL OR structured_summary = ""')
    resumes = c.fetchall()
    conn.close()
    return resumes

def create_prompt_template(name, email, phone, markdown):
    """Create comprehensive prompt template with role-play instructions"""

    prompt = f"""
You are an expert Senior Technical Recruiter and HR Professional with 15+ years of experience in candidate evaluation, resume analysis, and talent acquisition across technology sectors. Your expertise includes:

- Analyzing resume structures and extracting precise information
- Identifying technical skills, soft skills, and competencies from various resume formats
- Evaluating work experience and quantifying achievements
- Understanding different educational systems and company naming conventions
- Creating standardized candidate profiles for recruitment databases
- Ensuring accuracy and completeness in structured data extraction

When analyzing resumes, you are meticulous, objective, and focused on both hard skills and demonstrated achievements. You never assume information not explicitly stated in the resume.

TASK: Analyze the provided resume markdown content and extract structured information in the exact JSON format specified below.

CONTEXT INFORMATION (pre-extracted, use for verification and enhancement):
- Extracted Name: {name}
- Extracted Email: {email}
- Extracted Phone: {phone}

RESUME CONTENT TO ANALYZE:
{markdown}

INSTRUCTIONS FOR ANALYSIS:

1. **Personal Information**:
   - Use accurate name as appears in resume (enhance if abbreviated)
   - Standardize email to lowercase, ensure it's valid
   - Format phone number to +91XXXXXXX for Indian numbers
   - Extract current location from resume

2. **Professional Summary**:
   - Create a 3-4 sentence professional summary
   - Highlight career focus, years of experience, key strengths
   - Use achievement-oriented language

3. **Work Experience**:
   - Parse chronologically (newest first if not specified)
   - Extract company names accurately (no assumptions)
   - Include job titles, exact dates, and detailed descriptions
   - Focus on responsibilities, technologies used, impacts
   - Group related experiences under proper company headers

4. **Education**:
   - Extract institution names, degrees, fields of study
   - Include completion dates, grades if mentioned
   - Prioritize recent/highest qualifications

5. **Skills**:
   - Extract ALL technical and soft skills
   - Categorize by type: Programming Languages, Frameworks, Databases, Cloud, Tools
   - Include certifications as separate section if present
   - Remove duplicates, use consistent naming

6. **Projects**:
   - Extract projects with descriptions, technologies used, your role
   - Include achievements/outcomes if mentioned

7. **Quality Assurance**:
   - Ensure all information comes from resume text
   - Validate dates and logical progression
   - Check for completeness in each section
   - Return only valid, parseable JSON

REQUIRED OUTPUT FORMAT (return ONLY this JSON, no additional text):

{{
  "personalInformation": {{
    "name": "Full Name",
    "email": "valid-email@domain.com",
    "phone": "+91XXXXXXXXXX or international format",
    "location": "City, Country"
  }},
  "professionalSummary": "3-4 sentence summary of career and strengths",
  "workExperience": [
    {{
      "company": "Company Name",
      "title": "Job Title",
      "dates": "MMM YYYY - MMM YYYY or Present",
      "location": "City, Country (if mentioned)",
      "description": "Detailed responsibilities and achievements"
    }}
  ],
  "education": [
    {{
      "institution": "University/College Name",
      "degree": "Degree and Field",
      "dates": "MMM YYYY - MMM YYYY",
      "gpa": "GPA if mentioned (e.g., 3.8/4.0)"
    }}
  ],
  "skills": ["Skill1", "Skill2", "Skill3"],
  "projects": [
    {{
      "name": "Project Name",
      "description": "Project description and your contributions",
      "technologies": ["Tech1", "Tech2"],
      "role": "Your role/responsibility"
    }}
  ],
  "certifications": ["Certification1", "Certification2"]
}}

REMINDERS:
- Change phone to Indian format (+91XXXXXXXXXX) if it's a 10-digit Indian number
- Use achievement-focused descriptions in work experience
- Extract ALL skills mentioned anywhere in the resume
- Return ONLY the JSON object, no markdown formatting or explanations
- Ensure dates are in consistent format
- Validate all extracted information against resume content
"""

    return prompt.strip()

def call_openrouter_api(prompt):
    """Call OpenRouter API with reasoning enabled"""

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": OPENROUTER_MODEL_NAME,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "reasoning": {"enabled": True}
    }

    try:
        response = requests.post(OPENROUTER_URL, headers=headers, json=payload)

        if response.status_code == 200:
            result = response.json()

            if 'choices' in result and result['choices']:
                assistant_message = result['choices'][0]['message']
                content = assistant_message.get('content', '')

                # Clean JSON response (remove markdown formatting if present)
                if content.startswith('```json'):
                    content = content.replace('```json', '').replace('```', '').strip()
                elif content.startswith('```'):
                    content = content.replace('```', '').strip()

                # Validate JSON
                try:
                    structured_data = json.loads(content)
                    return structured_data
                except json.JSONDecodeError as e:
                    print(f"JSON parsing error: {e}")
                    return None
            else:
                print("No choices in API response")
                return None
        else:
            print(f"API call failed: {response.status_code} - {response.text}")
            return None

    except Exception as e:
        print(f"Error calling OpenRouter API: {str(e)}")
        return None

def update_resume_summary(resume_id, structured_summary):
    """Update resume record with structured summary"""
    conn = sqlite3.connect('db/resumes.db')
    c = conn.cursor()

    json_summary = json.dumps(structured_summary, indent=2)

    c.execute('''UPDATE resumes
                 SET structured_summary = ?, summary_generated_at = ?
                 WHERE id = ?''',
              (json_summary, datetime.now().isoformat(), resume_id))

    conn.commit()
    conn.close()

    print(f"✓ Updated resume {resume_id} with structured summary")

def summarize_resumes():
    """Main function to generate structured summaries for all resumes"""

    if not OPENROUTER_API_KEY:
        print("❌ OPENROUTER_API_KEY not found in .env file")
        return

    resumes = get_resumes_without_summary()

    if not resumes:
        print("✅ All resumes already have structured summaries")
        return

    print(f"📝 Processing {len(resumes)} resume(s) for AI summarization...\n")

    for resume_data in resumes:
        resume_id, filename, name, email, phone, markdown = resume_data

        print(f"🔄 Summarizing: {filename}")
        print(f"   Name: {name}, Email: {email}, Phone: {phone}")

        # Create prompt
        prompt = create_prompt_template(name, email, phone, markdown)

        # Call API
        structured_summary = call_openrouter_api(prompt)

        if structured_summary:
            # Update database
            update_resume_summary(resume_id, structured_summary)
            print(f"   ✅ Success\n")
        else:
            print(f"   ❌ Failed to generate summary\n")

    print("🎉 AI summarization complete!")

if __name__ == "__main__":
    summarize_resumes()
