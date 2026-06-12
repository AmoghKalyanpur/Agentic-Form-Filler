import os
import json
import time
from typing import Dict, Any, List
from bs4 import BeautifulSoup
from openai import OpenAI
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import Select
from langgraph.graph import StateGraph, END

# Security Check: Ensure key is active
XAI_API_KEY = os.getenv("XAI_API_KEY", "")
client = OpenAI(
    api_key=XAI_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

class AgentState(Dict):
    input_file_path: str
    target_url: str
    structured_rag_store: Dict[str, Any]
    scraped_form_fields: List[Dict[str, Any]]
    final_field_mappings: Dict[str, Any]

# =====================================================================
# NODE 1: In-Memory RAG Extractor (READ-ONLY)
# =====================================================================
def extract_profile_node(state: AgentState) -> Dict:
    print("\n📦 [Node 1] Syncing In-Memory RAG Store (Read-Only)...")
    
    # We open the file safely to prevent editing or corruption
    with open(state["input_file_path"], "r", encoding="utf-8") as f:
        raw_text = f.read()

    prompt = f"""
    Analyze the user profile text and extract properties like: First Name, Last Name, Full Name, Email, Phone, Address, DOB, Gender, Hobbies, State, City, Picture Path, Username, Password.
    Organize this strictly into a flat JSON object.
    
    User Profile:
    {raw_text}
    
    Return ONLY a valid JSON object. No markdown, no commentary.
    """
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}]
    )
    clean_str = response.choices[0].message.content.strip().replace("```json", "").replace("```", "")
    print("✅ Profile data safely cached in system memory state.")
    return {"structured_rag_store": json.loads(clean_str)}

# =====================================================================
# NODE 2: Form HTML Parser
# =====================================================================
def parse_html_node(state: AgentState) -> Dict:
    print("\n🌐 [Node 2] Extracting structural layout parameters...")
    options = Options()
    options.add_argument("--headless")
    driver = webdriver.Chrome(options=options)
    driver.get(state["target_url"])
    
    # Give the page 3 seconds to fully initialize the DOM before scanning
    time.sleep(3)
    html_content = driver.page_source
    driver.quit()
    
    soup = BeautifulSoup(html_content, "html.parser")
    found_inputs = []
    
    for idx, el in enumerate(soup.find_all(["input", "textarea", "select"])):
        el_type = el.get("type", "text") if el.name != "select" else "dropdown"
        element_id = el.get("id", "").strip()
        element_name = el.get("name", "").strip()
        element_placeholder = el.get("placeholder", "").strip()
        element_value = el.get("value", "").strip()
        
        if el_type in ["hidden", "submit", "button"]:
            continue
            
        # CRITICAL FILTER: If an element has absolutely no identifier tags, give it a reliable fallback index
        if not element_id and not element_name:
            element_id = f"custom_field_idx_{idx}"
            
        parent_text = el.parent.get_text(strip=True) if el.parent else ""
        
        found_inputs.append({
            "id": element_id,
            "name": element_name,
            "tag": el.name,
            "type": el_type,
            "dom_value": element_value,
            "placeholder": element_placeholder,
            "context_label": parent_text[:50]
        })
        
    print(f"✅ Discovered {len(found_inputs)} clean, interactive form fields.")
    return {"scraped_form_fields": found_inputs}

# =====================================================================
# NODE 3: Cognitive Agent Field Mapper
# =====================================================================
def map_fields_node(state: AgentState) -> Dict:
    print("\n🧠 [Node 3] Executing contextual layout alignment via Groq...")
    prompt = f"""
    Task: Map user profile records directly to HTML field keys.
    
    User Profile Context:
    {json.dumps(state["structured_rag_store"], indent=2)}
    
    Form Elements Found:
    {json.dumps(state["scraped_form_fields"], indent=2)}
    
    Instructions:
    Generate a JSON map matching the field 'id' (or 'name' if 'id' is empty) to the target string or boolean choice.
    - If a field is for day, month, or year of birth, extract just that specific segment from the DOB.
    - If no data matches, omit the field or set it to "".
    
    Return ONLY raw valid JSON. No descriptions.
    """
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}]
    )
    clean_map = response.choices[0].message.content.strip().replace("```json", "").replace("```", "")
    return {"final_field_mappings": json.loads(clean_map)}

# =====================================================================
# NODE 4: Advanced Element Automation Actuator
# =====================================================================

def execute_form_fill_node(state: AgentState) -> Dict:
    print("\n🤖 [Node 4] Powering Advanced Selenium Browser Engine...")
    print("📋 DEBUG: Groq's Mapping Decisions:")
    print(json.dumps(state["final_field_mappings"], indent=2))
    
    driver = webdriver.Chrome()
    driver.get(state["target_url"])
    driver.maximize_window()
    
    print("⏳ Giving the website 5 seconds to load...")
    time.sleep(5)
    
    mappings = state["final_field_mappings"]
    
    for field in state["scraped_form_fields"]:
        identifier = field["id"] if field["id"] else field["name"]
        
        if not identifier or identifier not in mappings:
            continue
            
        action_payload = mappings[identifier]
        
        try:
            # ADVANCED MULTI-STRATEGY TARGET LOCATOR
            web_element = None
            
            if field["name"] == "address" or "address" in identifier.lower():
                try: web_element = driver.find_element(By.NAME, "address") 
                except: pass
            elif "subject" in identifier.lower():
                try: web_element = driver.find_element(By.ID, "subjects")
                except: pass
                if not action_payload: action_payload = "Python"
            
            if not web_element and field["id"] and "custom_field_idx_" not in str(field["id"]):
                try: web_element = driver.find_element(By.ID, field["id"])
                except: pass
                
            if not web_element and field["name"]:
                try: web_element = driver.find_element(By.NAME, field["name"])
                except: pass
                
            if not web_element and field["placeholder"]:
                try: web_element = driver.find_element(By.XPATH, f"//input[@placeholder='{field['placeholder']}']|//textarea[@placeholder='{field['placeholder']}']")
                except: pass
                
            if not web_element and "custom_field_idx_" in str(identifier):
                idx_pos = int(identifier.split("_")[-1])
                try: web_element = driver.find_elements(By.TAG_NAME, field["tag"])[idx_pos]
                except: pass

            if web_element is None:
                print(f"⚠️ Element skipped [{identifier}]: DOM element unreachable.")
                continue
                
            # DISPATCH SELECTION ACTIONS
            if field["type"] in ["radio", "checkbox"]:
                if str(action_payload).lower() == "true" or action_payload is True:
                    print(f"🔘 Selecting Toggle Field [{identifier}]")
                    driver.execute_script("arguments[0].click();", web_element)
                    
            elif field["tag"] == "select" or field["type"] == "dropdown":
                print(f"🎛️  Selecting Dropdown [{identifier}] -> '{action_payload}'")
                dropdown = Select(web_element)
                target_choice = str(action_payload).strip().lower()
                for option in dropdown.options:
                    if target_choice in option.text.strip().lower() or target_choice in option.get_attribute("value").strip().lower():
                        dropdown.select_by_visible_text(option.text)
                        break
                time.sleep(1)
                    
            elif field["type"] == "file":
                absolute_path = os.path.abspath(str(action_payload))
                if os.path.exists(absolute_path):
                    print(f"📁 Injecting Upload File -> '{absolute_path}'")
                    web_element.send_keys(absolute_path)
                    
            else:
                if action_payload:
                    print(f"✍️  Writing Field Input [{identifier}] -> '{action_payload}'")
                    web_element.clear()
                    web_element.send_keys(str(action_payload))
                    
                    if "subject" in identifier.lower():
                        from selenium.webdriver.common.keys import Keys
                        time.sleep(0.5)
                        web_element.send_keys(Keys.ENTER)
                        
            time.sleep(0.4)
            
        except Exception as e:
            print(f"⚠️ Field skipped [{identifier}]: Runtime mapping exception.")
            
    print("\n🎉 Complex workflow automation loop completed successfully!")
    input("\n🛑 Review browser fields. Press [Enter] inside terminal to exit...")
    driver.quit()
    return {}

# =====================================================================
# GRAPH BUILD ENGINE
# =====================================================================
builder = StateGraph(AgentState)
builder.add_node("Extractor", extract_profile_node)
builder.add_node("Parser", parse_html_node)
builder.add_node("Mapper", map_fields_node)
builder.add_node("Actuator", execute_form_fill_node)

builder.set_entry_point("Extractor")
builder.add_edge("Extractor", "Parser")
builder.add_edge("Parser", "Mapper")
builder.add_edge("Mapper", "Actuator")
builder.add_edge("Actuator", END)

compiled_app = builder.compile()

if __name__ == "__main__":
    # Target URL selection structure block
    execution_context = {
        "input_file_path": "data/my_profile.txt",
        "target_url": "https://opencart.abstracta.us/index.php?route=account/register",
        "structured_rag_store": {},
        "scraped_form_fields": [],
        "final_field_mappings": {}
    }
    compiled_app.invoke(execution_context)


#test-sites:
# https://opencart.abstracta.us/index.php?route=account/register
# https://www.tutorialspoint.com/selenium/practice/selenium_automation_practice.php

# https://parabank.parasoft.com/parabank/register.htm