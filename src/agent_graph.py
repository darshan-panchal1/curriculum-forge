from typing import TypedDict, Optional, Literal
from langgraph.graph import StateGraph, END
from groq import AsyncGroq
from src.config import settings
from src.standards_loader import StandardsDatabase
from src.auditor import AccessibilityAuditor

# Initialize AsyncGroq client for non-blocking operations
groq_client = AsyncGroq(api_key=settings.groq_api_key)

# Initialize helper classes
standards_db = StandardsDatabase()
auditor = AccessibilityAuditor()

# --- State Definition ---
class ForgeState(TypedDict):
    """Represents the internal state of the curriculum generation workflow."""
    topic: str
    target_standard_id: Optional[str]
    standard_description: str
    current_draft: str
    critique_feedback: str
    iteration: int
    quality_check_passed: bool

# --- Node Functions ---

async def retrieve_standard_node(state: ForgeState) -> dict:
    """
    Node 1: RAG Retrieval
    Look up the standard details. If no ID is provided, search by topic.
    """
    print(f"[RETRIEVE] Searching for standards: {state['topic']}")
    
    if state.get('target_standard_id'):
        # Precise lookup
        doc = await standards_db.get_standard_by_id(state['target_standard_id'])
        if doc:
            return {
                "standard_description": f"{doc.metadata['id']}: {doc.page_content}",
                "target_standard_id": doc.metadata['id']
            }
    
    # Fuzzy lookup
    results = await standards_db.query_standards(state['topic'], n_results=1)
    if results:
        best_match = results[0]
        return {
            "standard_description": best_match.page_content,
            "target_standard_id": best_match.metadata.get('id', 'General')
        }
    
    return {
        "standard_description": "General alignment only (No specific standard found).",
        "target_standard_id": "General"
    }

async def draft_node(state: ForgeState) -> dict:
    """
    Node 2: The Generator
    Drafts the initial content based on the standard.
    """
    print(f"[DRAFT] Creating content (Iteration {state.get('iteration', 0) + 1})...")
    
    # Handle revision case
    revision_context = ""
    if state.get('critique_feedback') and state.get('iteration', 0) > 0:
        revision_context = f"""
        
PREVIOUS DRAFT:
{state['current_draft']}

FEEDBACK TO ADDRESS:
{state['critique_feedback']}

Please revise the draft to address ALL feedback points.
"""
    
    prompt = f"""You are an expert inclusive curriculum developer.

Task: Create a short HTML lesson module.
Topic: {state['topic']}
Standard: {state['standard_description']}

Requirements:
1. Use semantic HTML (h2, p, ul, strong, etc.).
2. Do NOT include <html>, <head>, or <body> tags - just the module content.
3. Ensure the language is simple, clear, and inclusive.
4. Include a 'Check for Understanding' section.
5. NO IMAGES: Do not include any <img> tags. Instead, use vivid, descriptive text to explain concepts.
6. Use proper heading hierarchy (h2, h3, etc.).
7. Ensure sufficient color contrast for readability (if using colored text).
{revision_context}

Output ONLY the HTML."""
    
    try:
        response = await groq_client.chat.completions.create(
            model=settings.groq_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=settings.groq_temperature,
            max_tokens=settings.groq_max_tokens
        )
        
        content = response.choices[0].message.content
        
        return {
            "current_draft": content,
            "iteration": state.get("iteration", 0) + 1
        }
    except Exception as e:
        print(f"[DRAFT] Error: {e}")
        return {
            "current_draft": f"<p>Error generating content: {str(e)}</p>",
            "iteration": state.get("iteration", 0) + 1
        }

async def critique_node(state: ForgeState) -> dict:
    """
    Node 3: The Auditor (Reflexion)
    Runs Axe audit and performs LLM-based inclusivity check.
    """
    draft = state['current_draft']
    print(f"[CRITIQUE] Auditing draft (Iteration {state['iteration']})...")
    
    # 1. Automated Accessibility Check (Hard Constraint)
    a11y_pass, a11y_report = await auditor.audit_content(draft)
    
    # 2. LLM Inclusivity & Alignment Check (Soft Constraint)
    # --- FIX: ADDED THE DRAFT CONTENT TO THE PROMPT BELOW ---
    prompt = f"""You are a strict QA auditor for educational content.

Review the following curriculum draft:
=========================================
{draft}
=========================================

Standard to align with: {state['standard_description']}

Automated accessibility report:
{a11y_report}

Check for:
1. Bias: Are examples diverse? Is language gender-neutral?
2. Alignment: Does it actually teach the standard?
3. Accessibility: Are there automated violations? Is the reading level appropriate?
4. Completeness: Does it include learning objectives and assessments?

If the draft is acceptable (No critical bias, well-aligned, passed accessibility), 
reply with EXACTLY "APPROVED" on the first line.

Be pragmatic. Do not flag cultural examples (like food or traditions) as bias unless they are offensive. 
Focus primarily on: 1. Accuracy to the standard. 2. Accessibility errors."""
    
    try:
        response = await groq_client.chat.completions.create(
            model=settings.groq_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=2000
        )
        
        feedback = response.choices[0].message.content
        
        # Logic: Pass only if LLM approves AND automated tool found no violations
        passed = "APPROVED" in feedback.split('\n')[0] and a11y_pass
        
        # If Axe failed but LLM missed it, force the feedback
        if not a11y_pass and "APPROVED" in feedback:
            feedback = f"Automated Accessibility Failure:\n{a11y_report}\n\nPlease fix these technical issues."
            passed = False
        
        return {
            "critique_feedback": feedback,
            "quality_check_passed": passed
        }
    except Exception as e:
        print(f"[CRITIQUE] Error: {e}")
        return {
            "critique_feedback": f"Error during critique: {str(e)}",
            "quality_check_passed": False
        }

# --- Graph Construction ---

def route_decision(state: ForgeState) -> Literal["end", "draft"]:
    """Determines the next step: End or Revise?"""
    if state['quality_check_passed']:
        print("[ROUTER] ✓ Quality check passed - Ending workflow")
        return "end"
    
    if state['iteration'] >= settings.max_iterations:
        print(f"[ROUTER] ⚠ Max iterations ({settings.max_iterations}) reached - Ending workflow")
        return "end"
    
    print("[ROUTER] → Routing back to draft for revision")
    return "draft"

# Initialize StateGraph
workflow = StateGraph(ForgeState)

# Add Nodes
workflow.add_node("retrieve", retrieve_standard_node)
workflow.add_node("draft", draft_node)
workflow.add_node("critique", critique_node)

# Define Control Flow
workflow.set_entry_point("retrieve")
workflow.add_edge("retrieve", "draft")
workflow.add_edge("draft", "critique")

# Conditional Edge from Critique (The Reflexion Loop)
workflow.add_conditional_edges(
    "critique",
    route_decision,
    {
        "draft": "draft",  # Loop back for revision
        "end": END
    }
)

# Compile the application
forge_app = workflow.compile()