# Movi - The Multimodal Transport Agent 🚌🤖

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-orange.svg)](https://github.com/langchain-ai/langgraph)
[![MongoDB](https://img.shields.io/badge/MongoDB-6.0+-green.svg)](https://www.mongodb.com/)
[![Gemini](https://img.shields.io/badge/Gemini-2.0_Flash-blue.svg)](https://ai.google.dev/)

> A next-generation AI-powered transport management assistant featuring multimodal capabilities (text, voice, and vision) built with LangGraph and powered entirely by Gemini 2.0 Flash.

---

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [LangGraph Design](#langgraph-design)
- [Multimodal Capabilities](#multimodal-capabilities)
- [Setup Instructions](#setup-instructions)
- [Usage Guide](#usage-guide)
- [API Documentation](#api-documentation)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)

---

## 🎯 Overview

Movi is a knowledge-aware AI assistant for MoveInSync's transport management platform. It helps transport managers perform complex operations through natural language, supporting text, voice, and image inputs - all powered by a single AI model: **Gemini 2.0 Flash**.

### Key Features

✨ **Multimodal AI**
- **Text Input**: Natural language queries
- **Voice Input**: Speech-to-text commands  
- **Voice Output**: Text-to-speech responses
- **Image Input**: Screenshot analysis and understanding

🧠 **Intelligent Agent**
- **14 Agent Tools**: Query, create, update operations
- **Tribal Knowledge**: Consequence checking before critical actions
- **Context Awareness**: Adapts to current page (Dashboard vs Routes)
- **Confirmation Flow**: Two-stage approval for critical operations

🚌 **Transport Management**
- Monitor trip status and bookings
- Assign/remove vehicles from trips
- Manage routes (activate/deactivate)
- Create stops, paths, and routes
- Query unassigned vehicles and drivers

### Business Logic

The system operates on a layered architecture:

**Layer 1: Static Assets (Planning Phase)**
```
Stops → Paths → Routes
```
- **Stops**: Physical locations (e.g., Gavipuram, Temple)
- **Paths**: Ordered sequence of stops (e.g., Path-1: Gavipuram → Temple → Peenya)
- **Routes**: Path + Schedule (e.g., Path-1 - 07:00 Pickup)

**Layer 2: Dynamic Operations (Daily Execution)**
```
Routes → Trips → Deployments (Vehicle + Driver)
```
- **Trips**: Daily instances of routes (e.g., "Bulk - 00:01")
- **Deployments**: Vehicle + Driver assigned to trip
- **Bookings**: Employee reservations (impacts vehicle removal)

Movi understands these dependencies and implements **Tribal Knowledge** - checking consequences before critical actions (e.g., removing a vehicle from a trip with 80% bookings).

---

## 🏗 Architecture

### High-Level System Architecture

```
┌───────────────────────────────────────────────────────────────┐
│                        Frontend Layer                         │
├───────────────────────────────────────────────────────────────┤
│  busDashboard.html  │  manageRoute.html  │  app.js (Chat UI) │
│  (Trip Monitoring)  │  (Route Mgmt)      │  (Multimodal I/O) │
└─────────┬─────────────────────┬──────────────────┬────────────┘
          │                     │                  │
          └─────────────────────┼──────────────────┘
                                │ HTTP REST API
          ┌─────────────────────┴───────────────────┐
          │       FastAPI Server (app.py)           │
          │   - REST endpoints                      │
          │   - Chat endpoint (/api/chat)           │
          │   - Data endpoints                      │
          └─────────────────────┬───────────────────┘
                                │
          ┌─────────────────────┴───────────────────┐
          │     LangGraph Agent (agent.py)          │
          │                                         │
          │  ┌───────────────────────────────────┐ │
          │  │       AgentState (TypedDict)      │ │
          │  │  - messages: List[BaseMessage]    │ │
          │  │  - current_page: str              │ │
          │  │  - awaiting_confirmation: bool    │ │
          │  │  - pending_action: dict           │ │
          │  │  - has_image: bool                │ │
          │  │  - image_data: str (base64)       │ │
          │  └───────────────────────────────────┘ │
          │                                         │
          │  ┌───────────────────────────────────┐ │
          │  │    Main Node: call_model()        │ │
          │  │                                   │ │
          │  │  1. Input routing:                │ │
          │  │     - Has image? → Vision         │ │
          │  │     - Text only? → Text           │ │
          │  │                                   │ │
          │  │  2. Vision processing:            │ │
          │  │     - Analyze screenshot          │ │
          │  │     - Extract trip/route info     │ │
          │  │                                   │ │
          │  │  3. Text processing:              │ │
          │  │     - Parse query intent          │ │
          │  │     - Select tool                 │ │
          │  │                                   │ │
          │  │  4. Tribal knowledge:             │ │
          │  │     - Check consequences          │ │
          │  │     - Request confirmation        │ │
          │  │                                   │ │
          │  │  5. Tool execution:               │ │
          │  │     - Invoke selected tool        │ │
          │  │     - Format response             │ │
          │  └───────────────────────────────────┘ │
          └─────────────┬────────────┬─────────────┘
                        │            │
               ┌────────┴───┐   ┌───┴──────────┐
               │ Gemini 2.0 │   │  Tools (14)  │
               │   Flash    │   ├──────────────┤
               ├────────────┤   │ get_trip_*   │
               │ Text/Voice │   │ list_*       │
               │   +        │   │ create_*     │
               │  Vision    │   │ remove_*     │
               │            │   │ activate_*   │
               └────────────┘   └───┬──────────┘
                                    │
          ┌─────────────────────────┴──────────────┐
          │         MongoDB Database               │
          ├────────────────────────────────────────┤
          │ Collections:                           │
          │  • stops         (stop_id, name, lat)  │
          │  • paths         (path_id, stop_ids)   │
          │  • routes        (route_id, schedule)  │
          │  • vehicles      (vehicle_id, type)    │
          │  • drivers       (driver_id, name)     │
          │  • daily_trips   (trip_id, status)     │
          │  • deployments   (trip→vehicle→driver) │
          └────────────────────────────────────────┘
```

### Technology Stack

| Layer | Component | Technology | Purpose |
|-------|-----------|------------|---------|
| **Frontend** | UI Pages | HTML5/CSS3/JS | User interface |
| | Chat Widget | JavaScript | Multimodal input handling |
| | Voice I/O | Web Speech API | STT/TTS |
| **Backend** | API Server | FastAPI 0.104+ | REST endpoints |
| | Agent | LangGraph 0.2+ | Orchestration |
| | Tools | LangChain | 14 function tools |
| | Database | PyMongo | MongoDB interface |
| **AI** | All Tasks | **Gemini 2.0 Flash** | Text, voice, vision |
| **Data** | Storage | MongoDB 6.0+ | NoSQL database |

### Why Single Model (Gemini 2.0 Flash)?

**Benefits:**
- ✅ **Unified API**: Single endpoint for all modalities
- ✅ **Consistent quality**: Same model for text and vision
- ✅ **Cost effective**: Free tier: 1500 requests/day
- ✅ **Low latency**: ~1-2s response time
- ✅ **Simpler architecture**: No local LLM setup needed
- ✅ **Better vision**: Superior screenshot understanding

**Performance:**
- Text queries: ~1-2 seconds
- Vision analysis: ~2-3 seconds
- Tool execution: ~0.5 seconds

---

## 🔄 LangGraph Design

### Agent State Definition

The `AgentState` maintains conversation context and flow state:

```python
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage
import operator

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    # Conversation history - accumulates with each interaction
    # Uses operator.add to append new messages

    current_page: str
    # UI context: 'busDashboard' or 'manageRoute'
    # Allows context-aware responses

    awaiting_confirmation: bool
    # True when agent needs user's yes/no for critical action
    # Part of tribal knowledge flow

    pending_action: dict
    # Stores action details during confirmation
    # Format: {"action": "remove_vehicle", "trip_name": "Bulk - 00:01"}

    consequence_data: dict
    # Impact analysis results from check_trip_consequences
    # Contains warning messages and affected data

    has_image: bool
    # Flag indicating image input present
    # Triggers vision processing path

    image_data: str
    # Base64 encoded image from user
    # Sent to Gemini Vision for analysis

    image_query: str
    # User's question about the image
    # Combined with vision analysis
```

### Graph Structure

**Simple Single-Node Design:**

```
     ┌─────────┐
     │  START  │
     └────┬────┘
          │
          ▼
┌──────────────────────────────────────────────┐
│         Node: call_model()                   │
│                                              │
│  ┌────────────────────────────────────────┐ │
│  │  Step 1: Input Type Detection          │ │
│  │  ─────────────────────────────────────  │ │
│  │  if state.has_image:                   │ │
│  │      → Vision Processing Branch        │ │
│  │  else:                                 │ │
│  │      → Text Processing Branch          │ │
│  └────────────────────────────────────────┘ │
│                                              │
│  ┌────────────────────────────────────────┐ │
│  │  Step 2: Vision Processing (if image)  │ │
│  │  ─────────────────────────────────────  │ │
│  │  • Convert base64 to PIL Image         │ │
│  │  • Analyze with Gemini Vision          │ │
│  │  • Extract trip/route name             │ │
│  │  • Determine action from query         │ │
│  │  • Validate against database           │ │
│  └────────────────────────────────────────┘ │
│                                              │
│  ┌────────────────────────────────────────┐ │
│  │  Step 3: Text Processing (if no image) │ │
│  │  ─────────────────────────────────────  │ │
│  │  • Build system prompt with tools      │ │
│  │  • Send to Gemini Text                 │ │
│  │  • Parse response for:                 │ │
│  │    TOOL: tool_name                     │ │
│  │    PARAMS: {"param": "value"}          │ │
│  └────────────────────────────────────────┘ │
│                                              │
│  ┌────────────────────────────────────────┐ │
│  │  Step 4: Confirmation Flow             │ │
│  │  (Tribal Knowledge Implementation)      │ │
│  │  ─────────────────────────────────────  │ │
│  │  if awaiting_confirmation:             │ │
│  │      if "yes" in message:              │ │
│  │          → Execute pending_action      │ │
│  │      if "no" in message:               │ │
│  │          → Cancel action               │ │
│  │                                        │ │
│  │  if critical_action:                   │ │
│  │      → call check_trip_consequences()  │ │
│  │      if has_consequences:              │ │
│  │          → Set awaiting_confirmation   │ │
│  │          → Store pending_action        │ │
│  │          → Return warning message      │ │
│  └────────────────────────────────────────┘ │
│                                              │
│  ┌────────────────────────────────────────┐ │
│  │  Step 5: Tool Execution                │ │
│  │  ─────────────────────────────────────  │ │
│  │  • Get tool from tools_by_name dict    │ │
│  │  • Invoke with parsed parameters       │ │
│  │  • Handle result (success/error)       │ │
│  │  • Format response for user            │ │
│  └────────────────────────────────────────┘ │
│                                              │
│  Returns: Updated AgentState with response  │
└──────────────────┬───────────────────────────┘
                   │
                   ▼
          ┌────────────────┐
          │ Conditional    │
          │ Edge           │
          │ (lambda: "end")│
          └────────┬───────┘
                   │
                   ▼
          ┌────────────────┐
          │      END       │
          └────────────────┘
```

**Why Single Node?**

1. **Sequential Processing**: All logic flows linearly
2. **No Complex Branching**: No parallel paths or loops needed
3. **Simpler Debugging**: All processing in one place
4. **State Preservation**: Global `conversation_state` handles multi-turn confirmations

### Conditional Edge Implementation

```python
workflow = StateGraph(AgentState)
workflow.add_node("agent", call_model)
workflow.set_entry_point("agent")

# Simple unconditional edge - always goes to END
workflow.add_conditional_edges(
    "agent",
    lambda state: "end",  # Always returns "end"
    {"end": END}
)

movi_agent = workflow.compile()
```

**Why Always "end"?**
- Each user message is a separate graph execution
- No need for loops or complex routing
- State persists in global `conversation_state` dictionary

### Tribal Knowledge: Consequence Checking Flow

**Problem:** How to prevent destructive actions without checking impact?

**Solution:** Two-stage confirmation process

**Implementation:**

```
User Input: "Remove vehicle from Bulk - 00:01"
                    │
                    ▼
         ┌──────────────────────┐
         │  Detect Critical     │
         │  Action (remove)     │
         └──────────┬───────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │  Call Tool:          │
         │  check_trip_         │
         │  consequences()      │
         └──────────┬───────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │  Query Database:     │
         │  - Trip bookings     │
         │  - Affected routes   │
         └──────────┬───────────┘
                    │
            ┌───────┴────────┐
            │                │
      Has Impact?       No Impact?
            │                │
            ▼                ▼
   ┌─────────────────┐   ┌──────────────┐
   │ Set State:      │   │ Execute      │
   │ • awaiting_     │   │ Immediately  │
   │   confirmation  │   └──────────────┘
   │   = True        │
   │ • pending_      │
   │   action = {...}│
   │                 │
   │ Return Warning: │
   │ "⚠️ Trip is 25% │
   │ booked. Proceed?│
   │ (yes/no)"       │
   └────────┬────────┘
            │
            ▼
   ┌─────────────────┐
   │ User Response   │
   └────────┬────────┘
            │
     ┌──────┴──────┐
     │             │
   "yes"         "no"
     │             │
     ▼             ▼
┌─────────┐   ┌──────────┐
│ Execute │   │ Cancel   │
│ Pending │   │ Action   │
│ Action  │   │          │
│         │   │ Reset    │
│ Reset   │   │ State    │
│ State   │   └──────────┘
└─────────┘
```

**Code Implementation:**

```python
# Stage 1: Initial Request
if "remove" in user_query:
    result = check_trip_consequences.invoke({"trip_name": trip_name})

    if result["has_consequences"]:
        # Store state globally (persists across requests)
        conversation_state["awaiting_confirmation"] = True
        conversation_state["pending_action"] = {
            "action": "remove_vehicle",
            "trip_name": trip_name
        }

        return {
            "messages": [AIMessage(
                content=f"⚠️ {result['warning_message']}\n\nProceed? (yes/no)"
            )],
            "awaiting_confirmation": True
        }

# Stage 2: Confirmation Response
if conversation_state.get("awaiting_confirmation"):
    if "yes" in user_message.lower():
        # Execute the stored action
        pending = conversation_state["pending_action"]
        result = remove_vehicle_from_trip.invoke({
            "trip_name": pending["trip_name"]
        })

        # Clean up state
        conversation_state["awaiting_confirmation"] = False
        conversation_state["pending_action"] = {}

        return {
            "messages": [AIMessage(content="✅ Vehicle removed")],
            "awaiting_confirmation": False
        }

    elif "no" in user_message.lower():
        # Cancel action
        conversation_state["awaiting_confirmation"] = False
        conversation_state["pending_action"] = {}

        return {
            "messages": [AIMessage(content="❌ Cancelled")],
            "awaiting_confirmation": False
        }
```

### Multimodal Processing Flow

**Text/Voice Input Flow:**

```
User Query (Text/Voice)
        │
        ▼
┌───────────────────┐
│ Build System      │
│ Prompt:           │
│ • Current page    │
│ • Available tools │
│ • User query      │
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│ Send to Gemini    │
│ 2.0 Flash (Text)  │
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│ Parse Response:   │
│ TOOL: tool_name   │
│ PARAMS: {...}     │
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│ Validate Tool     │
│ • Exists?         │
│ • Params valid?   │
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│ Invoke Tool       │
│ Get Result        │
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│ Format Response   │
│ Return to User    │
└───────────────────┘
```

**Image Input Flow:**

```
User Uploads Screenshot + Query
        │
        ▼
┌───────────────────────┐
│ Convert to Base64     │
│ Store in image_data   │
└─────────┬─────────────┘
          │
          ▼
┌───────────────────────┐
│ Decode to PIL Image   │
└─────────┬─────────────┘
          │
          ▼
┌───────────────────────┐
│ Determine Scene Type: │
│ • Route table?        │
│ • Trip details?       │
│ • Dashboard?          │
└─────────┬─────────────┘
          │
          ▼
┌───────────────────────┐
│ Build Vision Prompt:  │
│ "Extract route name   │
│ from this screenshot" │
└─────────┬─────────────┘
          │
          ▼
┌───────────────────────┐
│ Send to Gemini Vision │
│ [prompt, image]       │
└─────────┬─────────────┘
          │
          ▼
┌───────────────────────┐
│ Parse Response:       │
│ ROUTE_NAME: Path-1    │
│ STATUS: active        │
└─────────┬─────────────┘
          │
          ▼
┌───────────────────────┐
│ Validate with DB:     │
│ • Route exists?       │
│ • Correct format?     │
└─────────┬─────────────┘
          │
     ┌────┴─────┐
     │          │
  Valid?     Invalid?
     │          │
     ▼          ▼
┌─────────┐  ┌──────────┐
│ Execute │  │ Show     │
│ Action  │  │ Available│
│         │  │ Options  │
└─────────┘  └──────────┘
```

---

## 🎨 Multimodal Capabilities

### 1. Text Input

Natural language processing with Gemini 2.0 Flash:

**Examples:**
```
User: "How many unassigned vehicles?"
Movi: 📊 Unassigned Vehicles: 3
      • MH-12-3456 (Cab, Capacity: 7)
      • KA-05-9876 (Bus, Capacity: 45)
      • KA-03-1111 (Cab, Capacity: 4)

User: "List all routes"
Movi: 🛣️ All Routes (3):
      ✅ Path-1 - 07:00 | 07:00 | Pickup
      ✅ Path-2 - 19:45 | 19:45 | Drop
      ⛔ Path-1 - 08:30 | 08:30 | Pickup
```

### 2. Voice Input (Speech-to-Text)

Web Speech API integration:

```javascript
recognition = new webkitSpeechRecognition();
recognition.onresult = function(event) {
    const transcript = event.results[0][0].transcript;
    sendMessage(transcript);  // Process as text
};
```

**Usage:**
1. Click 🎤 microphone button
2. Speak: "List all vehicles"
3. System converts to text
4. Processes with Gemini

### 3. Voice Output (Text-to-Speech)

```javascript
const utterance = new SpeechSynthesisUtterance(response);
synthesis.speak(utterance);
```

### 4. Image Input (Vision)

Gemini Vision analyzes screenshots:

**Process:**
```python
# User uploads screenshot
image = PIL.Image.open(base64_data)

# Build vision prompt
prompt = '''Extract trip information:
TRIP_NAME: [exact name]
LIVE_STATUS: [status]
BOOKING_PERCENTAGE: [%]
VEHICLE: [vehicle info]'''

# Analyze with Gemini Vision
response = gemini_model.generate_content([prompt, image])

# Parse structured response
trip_name = extract_field(response.text, "TRIP_NAME")
# "Morning Shift - 07:00"
```

**Supported Screenshots:**
- Trip details pages
- Route management tables
- Dashboard views

---

## 🚀 Setup Instructions

### Prerequisites

✅ **Python 3.10+**
✅ **MongoDB 6.0+**
✅ **Gemini API Key** (Free tier: 1500 req/day)

### Step-by-Step Installation

#### 1. Clone Repository

```bash
git clone <your-repo-url>
cd movi-transport-agent
```

#### 2. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

**requirements.txt:**
```txt
fastapi==0.104.1
uvicorn==0.24.0
pymongo==4.6.0
python-dotenv==1.0.0
google-generativeai==0.8.3
langchain==0.3.0
langchain-google-genai==2.0.5
langchain-core==0.3.0
langgraph==0.2.28
python-multipart==0.0.6
pydantic==2.5.0
requests==2.31.0
pillow==10.1.0
```

#### 3. Setup MongoDB

**Option A: Local Installation**

```bash
# macOS
brew install mongodb-community@6.0
brew services start mongodb-community

# Ubuntu
sudo apt-get install mongodb
sudo systemctl start mongod

# Windows
# Download from https://www.mongodb.com/try/download/community
```

**Option B: Docker**

```bash
docker run -d -p 27017:27017 --name mongodb mongo:6.0
```

**Verify:**
```bash
mongosh
# Should connect successfully
```

#### 4. Get Gemini API Key

1. Visit https://ai.google.dev/
2. Click "Get API Key"
3. Create new project (or select existing)
4. Click "Create API Key"
5. Copy the key (starts with "AIza...")

**Free Tier Limits:**
- 1,500 requests per day
- Rate limit: 15 requests per minute
- Sufficient for development and demos

#### 5. Configure API Key

Edit `backend/agent.py` (line ~15):

```python
GOOGLE_API_KEY = "AIzaSy..."  # Replace with your key
```

**Security Note:** For production, use environment variables:
```python
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
```

#### 6. Seed Database

```bash
cd backend
python seed_data.py
```

**Expected Output:**
```
Seeding database...
✓ Created 3 stops
✓ Created 2 paths
✓ Created 3 routes
✓ Created 4 vehicles
✓ Created 4 drivers
✓ Created 3 trips
✓ Created 2 deployments
Database seeded successfully!
```

**Verify:**
```bash
mongosh
use moveinsync_db
db.trips.find().pretty()
# Should show 3 trips
```

#### 7. Start Backend Server

```bash
python app.py
```

**Expected Output:**
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

**Test:**
```bash
curl http://localhost:8000/api/trips
# Should return JSON with trips
```

#### 8. Launch Frontend

**Option A: Direct File**
```bash
cd ../frontend
open busDashboard.html
# Or double-click the file in Explorer/Finder
```

**Option B: Local Server (Recommended)**
```bash
cd frontend
python -m http.server 3000
# Visit http://localhost:3000/busDashboard.html
```

### Verification Checklist

- [ ] MongoDB running (`mongod --version`)
- [ ] Database seeded (3 trips, 3 routes visible)
- [ ] Backend server running (http://localhost:8000)
- [ ] Frontend accessible (busDashboard.html opens)
- [ ] Gemini API key configured
- [ ] Chat widget visible on page

---

## 📖 Usage Guide

### Basic Queries

**Trip Status:**
```
User: "Show status of Bulk - 00:01"
Movi: 🚌 Bulk - 00:01
      • Live Status: 00:01 IN
      • Booking: 25%
      • Vehicle: ✅ Assigned
```

**Vehicle Queries:**
```
User: "How many unassigned vehicles?"
Movi: 📊 Unassigned: 3
      • MH-12-3456 (Cab)
      • KA-05-9876 (Bus)
      • KA-03-1111 (Cab)
```

**List Operations:**
```
User: "List all routes"
Movi: 🛣️ All Routes (3):
      ✅ Path-1 - 07:00 | Pickup
      ✅ Path-2 - 19:45 | Drop
      ⛔ Path-1 - 08:30 | Pickup

User: "List stops for Path-1"
Movi: 🗺️ Path-1 Stops:
      1. Gavipuram
      2. Temple
      3. Peenya
```

### Critical Actions with Tribal Knowledge

**Example: Remove Vehicle**

```
Step 1: User Request
User: "Remove vehicle from Bulk - 00:01"

Step 2: Consequence Check
Movi: ⚠️ The trip 'Bulk - 00:01' is 25% booked.
      Removing the vehicle will:
      • Cancel existing bookings
      • Fail trip-sheet generation

      Do you want to proceed? (yes/no)

Step 3: User Confirmation
User: "yes"

Step 4: Execution
Movi: ✅ Vehicle removed from trip 'Bulk - 00:01'

Step 5: Verify
User: "Show status of Bulk - 00:01"
Movi: 🚌 Bulk - 00:01
      • Vehicle: ❌ Not Assigned
```

**Cancellation Example:**
```
User: "Remove vehicle from Morning Shift - 07:00"
Movi: ⚠️ Trip is 80% booked. Proceed? (yes/no)
User: "no"
Movi: ❌ Action cancelled. Vehicle not removed.
```

### Voice Commands

**Setup:**
1. Click 🎤 button
2. Allow microphone access
3. Speak clearly

**Examples:**
```
Speak: "List all vehicles"
Movi: [Shows list + reads response aloud]

Speak: "Remove vehicle from Bulk dash zero zero colon zero one"
Movi: [Consequence warning + awaits confirmation]
```

**Voice Tips:**
- Say "dash" for "-": "Path dash one"
- Say "colon" for ":": "zero seven colon zero zero"
- Speak numbers clearly: "zero one" not "one"

### Image Upload

**Scenario: Remove Vehicle from Screenshot**

```
Step 1: Upload Trip Screenshot
[Shows: Morning Shift - 07:00 | Completed | 80% | Vehicle: KA-02-5678]

Step 2: Type Query
User: "Remove vehicle from this trip"

Step 3: Vision Analysis
Movi: 📸 Analyzing screenshot...
      Detected trip: Morning Shift - 07:00

Step 4: Consequence Check
Movi: ⚠️ Trip is 80% booked. Proceed? (yes/no)

Step 5: Confirm & Execute
User: "yes"
Movi: ✅ Vehicle removed successfully
```

**Supported Queries:**
- "Remove vehicle from this trip"
- "Show status of this trip"
- "Deactivate this route"
- "What trip is this?"

---

## 🔌 API Documentation

### Base URL
```
http://localhost:8000
```

### Endpoints

#### POST /api/chat

Main agent interaction endpoint.

**Request:**
```json
{
  "message": "How many unassigned vehicles?",
  "current_page": "busDashboard",
  "conversation_history": [],
  "image_base64": null
}
```

**Response:**
```json
{
  "response": "📊 **Unassigned Vehicles: 3**\n\n• MH-12-3456 (Cab)\n• KA-05-9876 (Bus)",
  "awaiting_confirmation": false
}
```

**With Image:**
```json
{
  "message": "Remove vehicle from this trip",
  "current_page": "busDashboard",
  "conversation_history": [],
  "image_base64": "data:image/png;base64,iVBORw0KGgo..."
}
```

#### GET /api/trips

Returns all daily trips.

**Response:**
```json
[
  {
    "trip_id": "T001",
    "route_id": "R001",
    "display_name": "Bulk - 00:01",
    "booking_status_percentage": 25,
    "live_status": "00:01 IN"
  }
]
```

#### GET /api/routes

Returns all routes.

**Response:**
```json
[
  {
    "route_id": "R001",
    "path_id": "P001",
    "route_display_name": "Path-1 - 07:00",
    "shift_time": "07:00",
    "direction": "Pickup",
    "start_point": "Gavipuram",
    "end_point": "Peenya",
    "status": "active"
  }
]
```

#### GET /api/vehicles

Returns all vehicles.

**Response:**
```json
[
  {
    "vehicle_id": "V001",
    "license_plate": "KA-01-1234",
    "type": "Bus",
    "capacity": 45
  }
]
```

#### Other Endpoints

- `GET /api/drivers` - All drivers
- `GET /api/stops` - All stops
- `GET /api/paths` - All paths
- `GET /api/deployments` - All deployments

---

## 🧪 Testing

### Test Case 1: Basic Text Query

**Input:**
```
"List all routes"
```

**Expected Output:**
```
🛣️ All Routes (3):
✅ Path-1 - 07:00 | 07:00 | Pickup
✅ Path-2 - 19:45 | 19:45 | Drop
⛔ Path-1 - 08:30 | 08:30 | Pickup
```

**Verify:**
- Shows 3 routes
- Correct status icons
- Includes time and direction

### Test Case 2: Tribal Knowledge Flow

**Input:**
```
Step 1: "Remove vehicle from Bulk - 00:01"
Step 2: "yes"
```

**Expected Flow:**
```
Movi: ⚠️ Trip is 25% booked. Removing will cancel bookings. Proceed? (yes/no)
[awaiting_confirmation = True]

User: yes

Movi: ✅ Vehicle removed from trip 'Bulk - 00:01'
[awaiting_confirmation = False]
```

**Verify:**
- Warning shown before action
- Confirmation required
- Action executed only after "yes"
- State reset after completion

### Test Case 3: Image Analysis

**Input:**
```
Upload: Screenshot of trip details (Morning Shift - 07:00)
Query: "Remove vehicle from this trip"
```

**Expected Flow:**
```
1. Vision analysis: Extract "Morning Shift - 07:00"
2. Database validation: Trip exists
3. Consequence check: 80% booked
4. Warning: Shown to user
5. Await confirmation
```

**Verify:**
- Correct trip name extracted
- Consequence check triggered
- Proper formatting

### Test Case 4: Voice Input

**Input:**
```
Speak: "List all vehicles"
```

**Expected:**
- Transcript appears in input box
- Query processed as text
- Response shown and spoken aloud

### Test Case 5: Route Management

**Input:**
```
"Deactivate route Path-1 - 08:30"
```

**Expected:**
```
✅ Route 'Path-1 - 08:30' deactivated successfully
```

**Verify:**
- Route status changed in database
- Confirmation message shown
- Refresh shows updated status

---

## 🔧 Troubleshooting

### Issue: "Module not found" Error

**Error:**
```
ModuleNotFoundError: No module named 'langchain'
```

**Solution:**
```bash
pip install -r requirements.txt
```

### Issue: MongoDB Connection Failed

**Error:**
```
ServerSelectionTimeoutError: localhost:27017: [Errno 61] Connection refused
```

**Solution:**
```bash
# Check MongoDB status
brew services list | grep mongodb

# Start MongoDB
brew services start mongodb-community

# Or manually
mongod --dbpath /path/to/data
```

### Issue: Gemini API Error

**Error:**
```
google.api_core.exceptions.PermissionDenied: 403 API key not valid
```

**Solution:**
1. Check API key in `agent.py`
2. Verify key is active in Google Cloud Console
3. Check quota hasn't exceeded 1500 req/day
4. Ensure Gemini API is enabled

### Issue: Refresh Button Not Working

**Symptom:** Click refresh, nothing happens

**Solution:**
1. Open browser console (F12)
2. Check for JavaScript errors
3. Verify `refreshData()` function exists
4. Check backend server is running

### Issue: Voice Input Not Working

**Symptom:** Microphone button doesn't respond

**Solution:**
1. Use Chrome or Edge (best Web Speech API support)
2. Check microphone permissions
3. Must use HTTPS or localhost
4. Verify microphone is not used by another app

### Issue: Image Upload Fails

**Symptom:** Upload button opens file picker, but nothing happens

**Solution:**
1. Check image size < 4MB
2. Supported formats: PNG, JPG, JPEG
3. Verify `handleImageUpload()` function in `app.js`
4. Check browser console for errors

---

## 📊 Agent Tools Reference

Movi has 14 built-in tools:

| Tool | Description | Example Query |
|------|-------------|---------------|
| `get_unassigned_vehicles_count` | Count free vehicles | "How many unassigned vehicles?" |
| `get_trip_status` | Get trip details | "Status of Bulk - 00:01" |
| `list_stops_for_path` | List path stops | "Stops for Path-1" |
| `list_routes_using_path` | Routes for path | "Routes using Path-1" |
| `list_all_routes` | All routes | "List all routes" |
| `list_all_vehicles` | All vehicles | "List vehicles" |
| `check_trip_consequences` | Impact analysis | (Internal: before removal) |
| `remove_vehicle_from_trip` | Unassign vehicle | (After confirmation) |
| `assign_vehicle_to_trip` | Assign vehicle | "Assign KA-01 to trip" |
| `create_new_stop` | Add stop | "Create stop Whitefield" |
| `create_new_path` | Add path | "Create path Tech-Loop" |
| `create_new_route` | Add route | "Create route Path-1 08:00" |
| `deactivate_route` | Disable route | "Deactivate Path-1 - 08:30" |
| `activate_route` | Enable route | "Activate Path-1 - 08:30" |

---

## 🎯 Project Statistics

- **Total Lines of Code**: ~2,800
- **Python Files**: 5 (app.py, agent.py, tools.py, database.py, seed_data.py)
- **Frontend Files**: 4 (2 HTML pages, 1 JS, 1 CSS)
- **Agent Tools**: 14
- **API Endpoints**: 9
- **Database Collections**: 7
- **AI Model**: 1 (Gemini 2.0 Flash for all tasks)

---

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Open a pull request

---

## 📄 License

Built for MoveInSync Shuttle platform.

---

## 🙏 Acknowledgments

- **Google AI** for Gemini 2.0 Flash API
- **LangChain Team** for LangGraph framework
- **FastAPI** for excellent web framework
- **MongoDB** for flexible data storage

---

**Built with ❤️ by Sahil**

*Last Updated: November 11, 2025*
