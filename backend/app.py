from fastapi import FastAPI, HTTPException, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from database import Database
from agent import movi_agent
from langchain_core.messages import HumanMessage, AIMessage
from dotenv import load_dotenv
import base64
import os

load_dotenv()

app = FastAPI(title="Movi Transport Agent API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db = Database()

# Models
class ChatMessage(BaseModel):
    message: str
    current_page: str
    conversation_history: List[dict] = []
    image_base64: Optional[str] = None  # ADD THIS

class ChatResponse(BaseModel):
    response: str
    awaiting_confirmation: bool = False

# Routes - Data endpoints
@app.get("/api/stops")
def get_stops():
    return db.get_all_stops()

@app.get("/api/paths")
def get_paths():
    return db.get_all_paths()

@app.get("/api/routes")
def get_routes():
    return db.get_all_routes()

@app.get("/api/vehicles")
def get_vehicles():
    return db.get_all_vehicles()

@app.get("/api/drivers")
def get_drivers():
    return db.get_all_drivers()

@app.get("/api/trips")
def get_trips():
    return db.get_all_trips()

@app.get("/api/deployments")
def get_deployments():
    return db.get_all_deployments()

# Chat endpoint with image support
@app.post("/api/chat", response_model=ChatResponse)
async def chat(chat_message: ChatMessage):
    try:
        # Build message history
        messages = []
        for msg in chat_message.conversation_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            else:
                messages.append(AIMessage(content=msg["content"]))
        
        # Add current message
        messages.append(HumanMessage(content=chat_message.message))
        
        # Check if image is provided
        has_image = chat_message.image_base64 is not None
        
        # Invoke agent
        result = movi_agent.invoke({
            "messages": messages,
            "current_page": chat_message.current_page,
            "awaiting_confirmation": False,
            "pending_action": {},
            "consequence_data": {},
            "has_image": has_image,
            "image_data": chat_message.image_base64,
            "image_query": chat_message.message
        })
        
        # Get response
        last_message = result["messages"][-1]
        response_text = last_message.content if hasattr(last_message, 'content') else str(last_message)
        
        return ChatResponse(
            response=response_text,
            awaiting_confirmation=result.get("awaiting_confirmation", False)
        )
    
    except Exception as e:
        print(f"Error in chat endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
