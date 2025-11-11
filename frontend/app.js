// Global chat state
let conversationHistory = [];
let isRecording = false;
let recognition = null;
let synthesis = window.speechSynthesis;

// Initialize Speech Recognition
if ('webkitSpeechRecognition' in window) {
    recognition = new webkitSpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = 'en-US';
    
    recognition.onresult = function(event) {
        const transcript = event.results[0][0].transcript;
        document.getElementById('chatInput').value = transcript;
        sendMessage();
    };
    
    recognition.onerror = function(event) {
        console.error('Speech recognition error:', event.error);
        stopRecording();
    };
    
    recognition.onend = function() {
        stopRecording();
    };
}

// Chat functions
function toggleChat() {
    const chatWidget = document.getElementById('chatWidget');
    chatWidget.classList.toggle('minimized');
}

function toggleVoice() {
    if (!recognition) {
        alert('Speech recognition not supported in this browser');
        return;
    }
    
    if (isRecording) {
        recognition.stop();
    } else {
        recognition.start();
        startRecording();
    }
}

function startRecording() {
    isRecording = true;
    document.getElementById('voiceBtn').classList.add('recording');
}

function stopRecording() {
    isRecording = false;
    document.getElementById('voiceBtn').classList.remove('recording');
}

function addMessageToChat(message, role) {
    const messagesEl = document.getElementById('chatMessages');
    const messageDiv = document.createElement('div');
    messageDiv.className = `message message-${role}`;
    messageDiv.innerHTML = `
        <div class="message-bubble">${message}</div>
    `;
    messagesEl.appendChild(messageDiv);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    
    // Add to conversation history
    conversationHistory.push({
        role: role,
        content: message
    });
}

function showTyping() {
    const messagesEl = document.getElementById('chatMessages');
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message message-ai';
    typingDiv.id = 'typing-indicator';
    typingDiv.innerHTML = `
        <div class="message-bubble">
            <span class="loading"></span>
            <span class="loading"></span>
            <span class="loading"></span>
        </div>
    `;
    messagesEl.appendChild(typingDiv);
    messagesEl.scrollTop = messagesEl.scrollHeight;
}

function hideTyping() {
    const typingEl = document.getElementById('typing-indicator');
    if (typingEl) {
        typingEl.remove();
    }
}

function speakResponse(text) {
    if (synthesis.speaking) {
        synthesis.cancel();
    }
    
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;
    synthesis.speak(utterance);
}

async function sendMessage() {
    const input = document.getElementById('chatInput');
    const message = input.value.trim();
    
    if (!message) return;
    
    // Add user message
    addMessageToChat(message, 'user');
    input.value = '';
    
    // Send to agent
    await sendToAgent(message);
}

async function sendToAgent(message) {
    showTyping();
    
    try {
        const response = await fetch('http://localhost:8000/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message: message,
                current_page: typeof currentPage !== 'undefined' ? currentPage : 'busDashboard',
                conversation_history: conversationHistory,
                image_base64: null
            })
        });
        
        const data = await response.json();
        hideTyping();
        
        // Add AI response
        addMessageToChat(data.response, 'ai');
        
        // Speak response
        speakResponse(data.response);
        
        // Refresh data if action was performed
        if (typeof refreshData === 'function') {
            setTimeout(refreshData, 1000);
        }
        
    } catch (error) {
        hideTyping();
        console.error('Error sending message:', error);
        addMessageToChat('Sorry, I encountered an error. Please try again.', 'ai');
    }
}

// IMAGE UPLOAD FUNCTIONS
function handleImageUpload() {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'image/*';
    
    input.onchange = async (e) => {
        const file = e.target.files[0];
        if (file) {
            // Show preview
            addMessageToChat('📸 Image uploaded, analyzing...', 'user');
            
            // Convert to base64
            const reader = new FileReader();
            reader.onload = async (event) => {
                const base64Image = event.target.result;
                
                // Show input dialog for query
                showImageQueryDialog(base64Image);
            };
            reader.readAsDataURL(file);
        }
    };
    
    input.click();
}

function showImageQueryDialog(base64Image) {
    // Create dialog overlay
    const overlay = document.createElement('div');
    overlay.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0,0,0,0.7);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 10000;
    `;
    
    const dialog = document.createElement('div');
    dialog.style.cssText = `
        background: white;
        padding: 30px;
        border-radius: 12px;
        max-width: 500px;
        width: 90%;
    `;
    
    dialog.innerHTML = `
        <h3 style="margin-top: 0;">What would you like me to do?</h3>
        <img src="${base64Image}" style="max-width: 100%; max-height: 200px; object-fit: contain; margin: 10px 0; border: 1px solid #ddd; border-radius: 4px;">
        <input type="text" id="imageQueryInput" placeholder="E.g., Remove vehicle from this trip" style="width: 100%; padding: 12px; margin: 10px 0; border: 1px solid #ddd; border-radius: 4px; font-size: 14px;">
        <div style="margin-top: 15px; display: flex; gap: 10px;">
            <button onclick="submitImageQuery('${base64Image}')" style="flex: 1; padding: 12px; background: #3498db; color: white; border: none; border-radius: 4px; cursor: pointer; font-weight: 600;">Analyze</button>
            <button onclick="closeImageDialog()" style="flex: 1; padding: 12px; background: #95a5a6; color: white; border: none; border-radius: 4px; cursor: pointer; font-weight: 600;">Cancel</button>
        </div>
    `;
    
    overlay.appendChild(dialog);
    document.body.appendChild(overlay);
    overlay.id = 'imageDialog';
    
    // Focus input and allow Enter key
    setTimeout(() => {
        const queryInput = document.getElementById('imageQueryInput');
        queryInput.focus();
        queryInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                submitImageQuery(base64Image);
            }
        });
    }, 100);
}

function closeImageDialog() {
    const dialog = document.getElementById('imageDialog');
    if (dialog) {
        dialog.remove();
    }
}

async function submitImageQuery(base64Image) {
    const queryInput = document.getElementById('imageQueryInput');
    const query = queryInput.value.trim();
    
    if (!query) {
        alert('Please enter a query about the image');
        return;
    }
    
    closeImageDialog();
    
    // Add query to chat
    addMessageToChat(`📸 ${query}`, 'user');
    
    // Send to agent with image
    await sendToAgentWithImage(query, base64Image);
}

async function sendToAgentWithImage(message, imageBase64) {
    showTyping();
    
    try {
        const response = await fetch('http://localhost:8000/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message: message,
                current_page: typeof currentPage !== 'undefined' ? currentPage : 'busDashboard',
                conversation_history: conversationHistory,
                image_base64: imageBase64
            })
        });
        
        const data = await response.json();
        hideTyping();
        
        // Add AI response
        addMessageToChat(data.response, 'ai');
        
        // Speak response
        speakResponse(data.response);
        
        // Refresh data if action was performed
        if (typeof refreshData === 'function') {
            setTimeout(refreshData, 1000);
        }
        
    } catch (error) {
        hideTyping();
        console.error('Error sending image:', error);
        addMessageToChat('Sorry, I encountered an error processing the image.', 'ai');
    }
}

// Enter key to send
document.addEventListener('DOMContentLoaded', function() {
    const chatInput = document.getElementById('chatInput');
    if (chatInput) {
        chatInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                sendMessage();
            }
        });
    }
    
    // Initial greeting
    setTimeout(() => {
        addMessageToChat('Hello! I\'m Movi, your transport management assistant. How can I help you today?', 'ai');
    }, 500);
});
