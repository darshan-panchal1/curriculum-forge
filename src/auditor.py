from playwright.async_api import async_playwright
from axe_playwright_python.async_playwright import Axe
from typing import Tuple
from src.config import settings

class AccessibilityAuditor:
    """
    Wraps Axe-core to provide automated accessibility testing.
    """
    
    def __init__(self):
        self.enabled = settings.enable_accessibility_audit
    
    async def audit_content(self, html_fragment: str) -> Tuple[bool, str]:
        if not self.enabled:
            return True, "Accessibility auditing is disabled."
        
        # Wrap the fragment
        full_html = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head><title>Audit</title></head>
        <body><main>{html_fragment}</main></body>
        </html>
        """
        
        report_lines = []
        passed = True
        
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                
                try:
                    await page.set_content(full_html)
                    await page.wait_for_load_state("domcontentloaded")
                    
                    axe = Axe()
                    results = await axe.run(page)
                    
                    # --- ROBUST EXTRACTION STRATEGY ---
                    violations = []
                    
                    # Strategy 1: Standard Attribute Access
                    if hasattr(results, 'violations'):
                        violations = results.violations
                        
                    # Strategy 2: Dictionary Access (if it's a dict)
                    elif isinstance(results, dict):
                        violations = results.get('violations', [])
                        
                    # Strategy 3: Internal 'response' attribute (common in wrappers)
                    elif hasattr(results, 'response') and isinstance(results.response, dict):
                        violations = results.response.get('violations', [])
                        
                    # ----------------------------------

                    if violations:
                        passed = False
                        report_lines.append(f"FAILURE: Found {len(violations)} accessibility violations.")
                        
                        for v in violations:
                            # Handle both object and dict formats for individual violations
                            if isinstance(v, dict):
                                v_id = v.get('id', 'unknown')
                                help_text = v.get('help', '')
                                nodes = v.get('nodes', [])
                            else:
                                v_id = getattr(v, 'id', 'unknown')
                                help_text = getattr(v, 'help', '')
                                nodes = getattr(v, 'nodes', [])

                            report_lines.append(f"- Rule '{v_id}': {help_text}")
                            
                            # Extract failed HTML snippet if possible
                            if nodes:
                                target_node = nodes[0]
                                if isinstance(target_node, dict):
                                    snippet = target_node.get('html', 'N/A')
                                else:
                                    snippet = getattr(target_node, 'html', 'N/A')
                                report_lines.append(f"  Code: `{snippet.strip()}`")

                    else:
                        report_lines.append("SUCCESS: No automated accessibility violations found.")
                        
                except Exception as e:
                    passed = False
                    report_lines.append(f"Error inside audit logic: {str(e)}")
                    # Debug print to server console
                    print(f"[AUDIT DEBUG] Result Type: {type(results)}")
                    print(f"[AUDIT DEBUG] Dir: {dir(results)}")
                
                await browser.close()
                
        except Exception as e:
            passed = False
            report_lines.append(f"CRITICAL ERROR during browser launch: {str(e)}")
        
        return passed, "\n".join(report_lines)