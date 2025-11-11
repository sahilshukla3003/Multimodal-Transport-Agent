import os
import json
from typing import TypedDict, Annotated, Sequence, Dict, Any
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, END
from langchain_community.llms import Ollama
from tools import all_tools
import operator
import re
import google.generativeai as genai
from PIL import Image
import io
import base64

# Gemini API (for vision ONLY)
GOOGLE_API_KEY = "AIzaSyAsFTtvVKoZR_vmVFQR62ECGlbv6sHiKlc"
os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY
genai.configure(api_key=GOOGLE_API_KEY)

# Text LLM - Ollama Llama 3.2 3B
text_llm = Ollama(model="llama3.2:3b", temperature=0)

# Vision model - Gemini
vision_model = genai.GenerativeModel('gemini-2.5-pro')

# Agent State
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    current_page: str
    awaiting_confirmation: bool
    pending_action: dict
    consequence_data: dict
    has_image: bool
    image_data: str
    image_query: str

# Tools mapping
tools_by_name = {tool.name: tool for tool in all_tools}

# Tool descriptions
tool_descriptions = "\n".join([
    f"- {tool.name}: {tool.description}" for tool in all_tools
])

# Global state
conversation_state = {
    "awaiting_confirmation": False,
    "pending_action": {}
}

class HybridVisionAnalyzer:
    """Vision analyzer using Gemini."""
    
    def __init__(self):
        self.model = vision_model
    
    def analyze_screenshot(self, image_base64: str, user_query: str) -> Dict[str, Any]:
        """Analyze screenshot with Gemini Vision."""
        
        try:
            if ',' in image_base64:
                image_base64 = image_base64.split(',')[1]
            
            image_bytes = base64.b64decode(image_base64)
            image = Image.open(io.BytesIO(image_bytes))
            
            print(f"[Gemini Vision] Image: {image.size}, Query: {user_query}")
            
            query_lower = user_query.lower()
            
            if any(word in query_lower for word in ['route', 'deactivate', 'activate', 'shift time']):
                return self._analyze_route_screen(image, user_query)
            elif any(word in query_lower for word in ['trip', 'remove', 'vehicle', 'driver', 'booking']):
                return self._analyze_trip_screen(image, user_query)
            else:
                return self._generic_analysis(image, user_query)
        
        except Exception as e:
            print(f"[Gemini Error] {str(e)}")
            return {
                'scene_type': 'error',
                'extracted_data': {'error': str(e)},
                'suggested_action': 'error',
                'confidence': 0.0
            }
    
    def _analyze_route_screen(self, image: Image.Image, user_query: str) -> Dict[str, Any]:
        """Analyze route table/row."""
        
        prompt = """Extract route information from this image.

Look for:
1. Route name (e.g., "Path-1 - 07:00")
2. Shift time (e.g., "07:00")
3. Direction (Pickup/Drop)
4. Start/End points
5. Status (active/deactivated based on button)

Format:
ROUTE_NAME: <name>
SHIFT_TIME: <time>
DIRECTION: <Pickup or Drop>
START_POINT: <start>
END_POINT: <end>
STATUS: <active or deactivated>

Analyze:"""

        response = self.model.generate_content([prompt, image])
        response_text = response.text
        
        print(f"[Gemini]\n{response_text}\n")
        
        route_name = self._extract_field(response_text, 'ROUTE_NAME')
        status = self._extract_field(response_text, 'STATUS')
        
        query_lower = user_query.lower()
        if 'deactivate' in query_lower:
            suggested_action = 'deactivate_route'
        elif 'activate' in query_lower:
            suggested_action = 'activate_route'
        else:
            suggested_action = 'list_routes'
        
        return {
            'scene_type': 'route_table',
            'extracted_data': {
                'route_name': route_name,
                'status': status,
                'shift_time': self._extract_field(response_text, 'SHIFT_TIME'),
                'direction': self._extract_field(response_text, 'DIRECTION'),
                'start_point': self._extract_field(response_text, 'START_POINT'),
                'end_point': self._extract_field(response_text, 'END_POINT')
            },
            'suggested_action': suggested_action,
            'confidence': 0.95 if route_name else 0.5
        }
    
    def _analyze_trip_screen(self, image: Image.Image, user_query: str) -> Dict[str, Any]:
        """Analyze trip details screen."""
        
        prompt = """Extract trip information.

Look for:
1. Trip Name
2. Live Status
3. Booking Status (%)
4. Vehicle
5. Driver
6. Remove Vehicle button

Format:
TRIP_NAME: <name>
LIVE_STATUS: <status>
BOOKING_PERCENTAGE: <percentage>
VEHICLE: <vehicle>
DRIVER: <driver>
HAS_REMOVE_BUTTON: yes/no

Analyze:"""

        response = self.model.generate_content([prompt, image])
        response_text = response.text
        
        print(f"[Gemini]\n{response_text}\n")
        
        trip_name = self._extract_field(response_text, 'TRIP_NAME')
        
        query_lower = user_query.lower()
        if 'remove' in query_lower:
            suggested_action = 'remove_vehicle'
        else:
            suggested_action = 'get_status'
        
        return {
            'scene_type': 'trip_details',
            'extracted_data': {
                'trip_name': trip_name,
                'live_status': self._extract_field(response_text, 'LIVE_STATUS'),
                'booking': self._extract_field(response_text, 'BOOKING_PERCENTAGE'),
                'vehicle': self._extract_field(response_text, 'VEHICLE'),
                'driver': self._extract_field(response_text, 'DRIVER'),
                'has_remove_button': 'yes' in self._extract_field(response_text, 'HAS_REMOVE_BUTTON').lower()
            },
            'suggested_action': suggested_action,
            'confidence': 0.95 if trip_name else 0.5
        }
    
    def _generic_analysis(self, image: Image.Image, user_query: str) -> Dict[str, Any]:
        """Generic analysis."""
        
        prompt = f"""Analyze this screenshot.

Question: {user_query}

Respond:"""

        response = self.model.generate_content([prompt, image])
        return {
            'scene_type': 'generic',
            'extracted_data': {'description': response.text},
            'suggested_action': 'describe',
            'confidence': 0.8
        }
    
    def _extract_field(self, text: str, field_name: str) -> str:
        """Extract field value."""
        pattern = rf'{field_name}:\s*(.+?)(?:\n|$)'
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            value = match.group(1).strip()
            value = re.sub(r'\*+', '', value)
            return value.strip()
        return ""

# Initialize
vision_analyzer = HybridVisionAnalyzer()

def call_model(state: AgentState):
    """Main agent function."""
    global conversation_state
    
    messages = state["messages"]
    current_page = state.get("current_page", "busDashboard")
    last_user_msg = messages[-1].content if messages else ""
    
    has_image = state.get("has_image", False)
    image_data = state.get("image_data")
    
    # VISION PROCESSING
    if has_image and image_data:
        print("\n" + "="*60)
        print("[VISION MODE] Gemini 2.0 Flash Exp")
        print("="*60)
        
        vision_result = vision_analyzer.analyze_screenshot(image_data, last_user_msg)
        
        print(f"[Vision] Scene: {vision_result['scene_type']}")
        print(f"[Vision] Confidence: {vision_result['confidence']}")
        print(f"[Vision] Action: {vision_result['suggested_action']}")
        print(f"[Vision] Data: {json.dumps(vision_result['extracted_data'], indent=2)}")
        print("="*60 + "\n")
        
        scene_type = vision_result['scene_type']
        extracted_data = vision_result['extracted_data']
        suggested_action = vision_result['suggested_action']
        
        # ROUTE TABLE
        if scene_type == 'route_table':
            route_name = extracted_data.get('route_name')
            
            if not route_name:
                return {
                    "messages": [AIMessage(content="📸 Could not extract route name.")],
                    "has_image": False
                }
            
            if suggested_action == 'deactivate_route':
                from tools import deactivate_route
                result = deactivate_route.invoke({"route_name": route_name})
                
                if "error" in result:
                    from database import Database
                    db = Database()
                    all_routes = db.get_all_routes()
                    route_names = [r['route_display_name'] for r in all_routes]
                    
                    return {
                        "messages": [AIMessage(content=f"📸 Detected: **{route_name}**\n\n{result['error']}\n\nAvailable:\n" + "\n".join([f"• {r}" for r in route_names]))],
                        "has_image": False
                    }
                
                formatted = format_tool_response("deactivate_route", result)
                return {
                    "messages": [AIMessage(content=f"📸 Route: **{route_name}**\n\n{formatted}")],
                    "has_image": False
                }
            
            elif suggested_action == 'activate_route':
                from tools import activate_route
                result = activate_route.invoke({"route_name": route_name})
                formatted = format_tool_response("activate_route", result)
                return {
                    "messages": [AIMessage(content=f"📸 Route: **{route_name}**\n\n{formatted}")],
                    "has_image": False
                }
            
            else:
                return {
                    "messages": [AIMessage(content=f"📸 Route: **{route_name}**\nStatus: {extracted_data.get('status')}\n\nWhat to do?")],
                    "has_image": False
                }
        
        # TRIP DETAILS
        elif scene_type == 'trip_details':
            trip_name = extracted_data.get('trip_name')
            
            if not trip_name:
                return {
                    "messages": [AIMessage(content="📸 Could not extract trip name.")],
                    "has_image": False
                }
            
            from tools import get_trip_status
            trip_check = get_trip_status.invoke({"trip_name": trip_name})
            
            if "error" in trip_check:
                from database import Database
                db = Database()
                all_trips = db.get_all_trips()
                trip_names = [t['display_name'] for t in all_trips]
                
                return {
                    "messages": [AIMessage(content=f"📸 Detected: **{trip_name}**\n\nNot found.\n\nAvailable:\n" + "\n".join([f"• {t}" for t in trip_names]))],
                    "has_image": False
                }
            
            if suggested_action == 'remove_vehicle':
                from tools import check_trip_consequences
                result = check_trip_consequences.invoke({"trip_name": trip_name})
                
                if result.get("has_consequences"):
                    conversation_state["awaiting_confirmation"] = True
                    conversation_state["pending_action"] = {
                        "action": "remove_vehicle",
                        "trip_name": trip_name
                    }
                    
                    return {
                        "messages": [AIMessage(content=f"📸 Trip: **{trip_name}**\n\n⚠️ {result.get('warning_message', '')}\n\nProceed? (yes/no)")],
                        "awaiting_confirmation": True,
                        "has_image": False
                    }
            
            formatted = format_tool_response("get_trip_status", trip_check)
            return {
                "messages": [AIMessage(content=f"📸 Trip: **{trip_name}**\n\n{formatted}")],
                "has_image": False
            }
        
        # GENERIC
        else:
            description = extracted_data.get('description', 'Could not analyze')
            return {
                "messages": [AIMessage(content=f"📸 {description}")],
                "has_image": False
            }
    
    # CONFIRMATION HANDLING
    if conversation_state.get("awaiting_confirmation", False):
        if "yes" in last_user_msg.lower():
            pending_action = conversation_state.get("pending_action", {})
            if pending_action.get("action") == "remove_vehicle":
                from tools import remove_vehicle_from_trip
                trip_name = pending_action.get("trip_name")
                result = remove_vehicle_from_trip.invoke({"trip_name": trip_name})
                
                conversation_state["awaiting_confirmation"] = False
                conversation_state["pending_action"] = {}
                
                return {
                    "messages": [AIMessage(content=result.get("message", "✅ Vehicle removed"))],
                    "awaiting_confirmation": False
                }
        elif "no" in last_user_msg.lower():
            conversation_state["awaiting_confirmation"] = False
            conversation_state["pending_action"] = {}
            return {
                "messages": [AIMessage(content="❌ Cancelled")],
                "awaiting_confirmation": False
            }
        else:
            return {"messages": [AIMessage(content="Reply 'yes' or 'no'")]}
    
    # TEXT PROCESSING
    print("[TEXT MODE] Ollama Llama 3.2 3B")
    
    system_prompt = f"""You are Movi, transport management AI assistant.

Current page: {current_page}

Available tools:
{tool_descriptions}

CRITICAL: Respond in this EXACT format:
TOOL: tool_name
PARAMS: {{"param": "value"}}

Examples:
User: "how many unassigned vehicles?"
Response: TOOL: get_unassigned_vehicles_count
PARAMS: {{}}

User: "show status of Bulk - 00:01"
Response: TOOL: get_trip_status
PARAMS: {{"trip_name": "Bulk - 00:01"}}

User: "list stops for Path-1"
Response: TOOL: list_stops_for_path
PARAMS: {{"path_name": "Path-1"}}

User: "show routes using Path-1"
Response: TOOL: list_routes_using_path
PARAMS: {{"path_name": "Path-1"}}

User: "show all routes" or "list routes" or "show me all routes"
Response: TOOL: list_all_routes
PARAMS: {{}}

User: "list all vehicles"
Response: TOOL: list_all_vehicles
PARAMS: {{}}

User: "remove vehicle from Bulk - 00:01"
Response: TOOL: check_trip_consequences
PARAMS: {{"trip_name": "Bulk - 00:01"}}

User: "deactivate route Path-1 - 07:00"
Response: TOOL: deactivate_route
PARAMS: {{"route_name": "Path-1 - 07:00"}}

Now respond to this user query:
{last_user_msg}"""

    try:
        response_text = text_llm.invoke(system_prompt)
        
        print(f"[LLM Response] {response_text[:200]}")
        
        # Parse for tool calls
        if "TOOL:" in response_text:
            tool_match = re.search(r'TOOL:\s*(\w+)', response_text)
            params_match = re.search(r'PARAMS:\s*(\{[^}]*\})', response_text, re.DOTALL)
            
            if tool_match:
                tool_name = tool_match.group(1)
                params = {}
                
                if params_match:
                    try:
                        params = json.loads(params_match.group(1))
                    except:
                        params = {}
                
                if tool_name in tools_by_name:
                    print(f"[Tool] {tool_name} with {params}")
                    tool = tools_by_name[tool_name]
                    result = tool.invoke(params)
                    
                    if tool_name == "check_trip_consequences" and result.get("has_consequences"):
                        conversation_state["awaiting_confirmation"] = True
                        conversation_state["pending_action"] = {
                            "action": "remove_vehicle",
                            "trip_name": params.get("trip_name")
                        }
                        return {
                            "messages": [AIMessage(content=f"⚠️ {result.get('warning_message', '')}\n\nProceed? (yes/no)")],
                            "awaiting_confirmation": True
                        }
                    
                    formatted = format_tool_response(tool_name, result)
                    return {"messages": [AIMessage(content=formatted)]}
                else:
                    return {"messages": [AIMessage(content=f"Tool '{tool_name}' not found.")]}
        
        return {"messages": [AIMessage(content=response_text)]}
    
    except Exception as e:
        print(f"[Error] {str(e)}")
        return {"messages": [AIMessage(content=f"Error: {str(e)}")]}

def format_tool_response(tool_name: str, result: dict) -> str:
    """Format tool responses."""
    if "error" in result:
        return f"❌ {result['error']}"
    if "success" in result:
        return f"✅ {result.get('message', 'Done')}"
    
    if tool_name == "get_unassigned_vehicles_count":
        response = f"📊 **Unassigned: {result['count']}**\n\n"
        for v in result.get('vehicles', []):
            response += f"• {v['license_plate']} ({v['type']}, Cap: {v['capacity']})\n"
        return response
    
    elif tool_name == "get_trip_status":
        trip = result.get('trip', {})
        deployment = result.get('deployment')
        response = f"🚌 **{trip.get('display_name')}**\n\n"
        response += f"• Status: {trip.get('live_status')}\n"
        response += f"• Booking: {trip.get('booking_status_percentage')}%\n"
        response += f"• Vehicle: {'✅ Assigned' if deployment else '❌ Not Assigned'}\n"
        return response
    
    elif tool_name == "list_stops_for_path":
        path = result.get('path', {})
        stops = result.get('stops', [])
        response = f"🗺️ **{path.get('path_name')}**\n\n"
        for i, stop in enumerate(stops, 1):
            response += f"{i}. {stop['name']}\n"
        return response
    
    elif tool_name == "list_routes_using_path":
        routes = result.get('routes', [])
        response = f"🛣️ **Routes using this path ({result.get('count')}):**\n\n"
        for route in routes:
            emoji = "✅" if route['status'] == 'active' else "⛔"
            response += f"{emoji} {route['route_display_name']} - {route['direction']}\n"
        return response
    
    elif tool_name == "list_all_routes":
        routes = result.get('routes', [])
        response = f"🛣️ **All Routes ({result.get('count')}):**\n\n"
        for route in routes:
            emoji = "✅" if route['status'] == 'active' else "⛔"
            response += f"{emoji} {route['route_display_name']} | {route['shift_time']} | {route['direction']}\n"
        return response
    
    elif tool_name == "list_all_vehicles":
        vehicles = result.get('vehicles', [])
        response = f"🚐 **All Vehicles ({result.get('count')}):**\n\n"
        for v in vehicles:
            response += f"• {v['license_plate']} - {v['type']} (Cap: {v['capacity']})\n"
        return response
    
    elif tool_name in ["deactivate_route", "activate_route", "create_new_stop", "create_new_path", "create_new_route", "assign_vehicle_to_trip", "remove_vehicle_from_trip"]:
        return f"✅ {result.get('message', 'Done')}"
    
    return json.dumps(result, indent=2)

# Build Graph
workflow = StateGraph(AgentState)
workflow.add_node("agent", call_model)
workflow.set_entry_point("agent")
workflow.add_conditional_edges("agent", lambda state: "end", {"end": END})
movi_agent = workflow.compile()
