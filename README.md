# Jenkins User Management Agent (AI-Driven)

A robust, AI-powered conversational agent built to manage Jenkins users. It uses a **Logic-First Architecture** to ensure that while the interface is natural and conversational, the underlying operations are precise, validated, and reliable.

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.9+**
- **Groq API Key**: Get one at [console.groq.com](https://console.groq.com/)
- **Jenkins Server**: Running and accessible (default http://localhost:8080)
- **Jenkins Admin Token**: Required for API operations

### Installation & Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure credentials in config.py
# Set GROQ_API_KEY, JENKINS_URL, JENKINS_ADMIN_USER, and JENKINS_ADMIN_TOKEN

# 3. Start the agent
python3 jenkins_agent.py
```

---

## 🧠 Architecture: Logic-First AI

Unlike standard chatbots that might hallucinate status or miss data, this agent follows a **Logic-First** approach:

1. **Backend Pre-Processing**: Every user message is first processed by a Python state machine to detect intent (Create/Delete/List) and extract data.
2. **System Synchronization**: The backend adds hidden "SYSTEM" messages to the conversation history before the AI speaks.
3. **AI-Driven Interface**: The AI (using `llama-3.1-8b-instant`) acts as the user interface, reading the system's true state from the logs and communicating it naturally to the user.

---

## 🔄 End-to-End Flow

### 1. Intent Detection
When you type "create user karthik", the backend uses Regex to extract the username and switches the state to `CREATE` mode. It immediately checks if the user already exists in Jenkins.

### 2. Guided Data Collection
The agent guides you through collecting:
- Username (Verified for existence)
- First Name & Last Name
- Email (Validated format)

### 3. Verification & Correction
At the summary step, you can say things like "last name is actually Smith" or "change the email". The backend detects these corrections, updates the internal data dictionary, and resets the confirmation step.

### 4. Secure Execution
Once you say "yes" or "proceed":
- **Validation**: All fields are triple-checked against Jenkins-compatible rules.
- **Password Generation**: A secure, unique password is generated.
- **API Call**: The backend makes a POST request to the Jenkins REST API using CSRF (Crumb) protection.
- **Verification**: The agent re-checks Jenkins to ensure the user was actually created/deleted before reporting success.

---

## 📁 File Structure (Cleaned)

- `jenkins_agent.py`: The heart of the agent. Manages the Logic-First loop and AI conversation.
- `jenkins_client.py`: Handles all low-level communication with the Jenkins REST API.
- `validators.py`: Contains strict validation rules and secure password generation.
- `config.py`: Central hub for API keys, URLs, and validation constants.
- `requirements.txt`: Package dependencies (`groq`, `requests`).

---

## 🛠 Model Optimization
The agent is configured to use **`llama-3.1-8b-instant`**.
- **Speed**: Near-instant responses.
- **Optimized Tokens**: Uses a sliding history window (last 10 messages) to keep token consumption low and avoid rate limits.
- **Reliability**: Fine-tuned system prompts ensure the AI never reports success unless confirmed by a system message.

---

## ⚠️ Troubleshooting
- **Connection Errors**: Ensure Jenkins is running and your `JENKINS_URL` is correct.
- **Rate Limits**: The agent has built-in exponential backoff, but if limits are hit frequently, verify that `GROQ_API_KEY` is valid.
- **Permission Denied**: Ensure the `JENKINS_ADMIN_TOKEN` has "Admin" permissions in Jenkins.
