import os
import json
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# Configure Gemini API
# NOTE: User needs to provide GEMINI_API_KEY in .env file
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)
else:
    print("WARNING: GEMINI_API_KEY not found in environment variables.")

def get_matching_results(org_request, available_volunteers):
    """
    Uses Gemini API to rank volunteers based on the organization request.
    Returns a list of ranked volunteers with scores and explanations.
    """
    
    if not api_key:
        # Fallback/Mock logic if no API key is provided for the demo
        return mock_matching_logic(org_request, available_volunteers)

    model = genai.GenerativeModel('gemini-1.5-flash')
    
    prompt = f"""
    You are an AI matching engine for VolunteerLink, a platform connecting NGOs with volunteers.
    
    Organization Request:
    {json.dumps(org_request, indent=2)}
    
    Available Volunteers:
    {json.dumps(available_volunteers, indent=2)}
    
    Objective:
    1. Score each volunteer (0-100) based on:
       - Skill match (Priority 1)
       - Availability vs Urgency (Priority 2)
       - Reliability & Past experience (Priority 3)
       - Proximity (Priority 4)
    2. Provide a human-readable explanation for the Organization (why this person is a good match).
    3. Provide a human-readable message for the Volunteer (why they were notified).
    
    Return ONLY a valid JSON array of objects with the following keys:
    "volunteer_id", "score", "explanation_org", "explanation_vol"
    
    Ensure the list is sorted by score in descending order.
    """
    
    try:
        response = model.generate_content(prompt)
        # Extract JSON from response text (handling potential markdown formatting)
        content = response.text.strip()
        if content.startswith("```json"):
            content = content[7:-3].strip()
        elif content.startswith("```"):
            content = content[3:-3].strip()
            
        results = json.loads(content)
        return results
    except Exception as e:
        print(f"Error calling Gemini API: {e}")
        return mock_matching_logic(org_request, available_volunteers)

def mock_matching_logic(org_request, available_volunteers):
    """
    Primitive fallback logic for demo purposes when AI is unavailable.
    """
    results = []
    for vol in available_volunteers:
        # Simple heuristic score
        score = 50
        skill_match = any(skill.lower() in [s.lower() for s in vol['skills']] for skill in org_request['required_skills'])
        if skill_match: score += 30
        if vol['availability'] == 'today' and org_request['urgency'] == 'high': score += 10
        if vol['location_km'] <= org_request['location_km']: score += 10
        
        results.append({
            "volunteer_id": vol['id'],
            "score": min(score, 100),
            "explanation_org": f"{vol['name']} has matching skills and good proximity.",
            "explanation_vol": "This task matches your skills and is located nearby."
        })
    
    return sorted(results, key=lambda x: x['score'], reverse=True)

def load_volunteers():
    with open('data/volunteers.json', 'r') as f:
        return json.load(f)['volunteers']
