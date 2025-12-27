#!/usr/bin/env python3
"""
Jenkins User Management Agent with Groq AI
Optimized version with token efficiency and sliding window history.
"""

import sys
import os
import re
import time
from groq import Groq
from jenkins_client import JenkinsClient
from validators import validate_all_create_user_inputs, generate_password
from config import GROQ_API_KEY, GROQ_MODEL

# Force output to flush immediately
sys.stdout.reconfigure(line_buffering=True)

class RobustJenkinsAgent:
    """Jenkins agent with reliable state management and AI interface."""
    
    def __init__(self):
        """Initialize the agent."""
        if not GROQ_API_KEY:
            print("Error: GROQ_API_KEY not found in config.py")
            sys.exit(1)
            
        self.groq_client = Groq(api_key=GROQ_API_KEY)
        self.jenkins_client = JenkinsClient()
        self.conversation_history = []
        self.model = GROQ_MODEL
        
        # Internal State
        self.operation = None  # 'create', 'delete', 'list' or None
        self.step = 0          # Current step in the flow
        self.data = {}         # Collected data
        
        self.system_prompt = """Jenkins User Management Assistant. 
Guidelines:
1. Ask 1 question at a time. 
2. Creating: collect Username, First Name, Last Name, Email. Summarize & ask confirm.
3. Deleting: verify existence, ask confirm.
4. Report status ONLY based on SYSTEM messages. Never hallucinate status.
5. If user switches task mid-flow, follow the new SYSTEM instruction.
Concise & professional."""
        
        self.conversation_history.append({
            "role": "system",
            "content": self.system_prompt
        })

    def log_system(self, message):
        """Print a system-level message to the console."""
        print(f"\n[SYSTEM] {message}")

    def add_to_history(self, content, role="user"):
        """Add a message to the history."""
        self.conversation_history.append({
            "role": role,
            "content": content
        })

    def get_ai_response(self):
        """Generate a response from Groq with history optimization."""
        try:
            # Token Optimization: Sliding window (System Prompt + Last 10 messages)
            max_history = 10
            optimized_history = [self.conversation_history[0]] # System prompt
            if len(self.conversation_history) > 1:
                optimized_history.extend(self.conversation_history[-(max_history):])

            response = self.groq_client.chat.completions.create(
                model=self.model,
                messages=optimized_history,
                temperature=0.5,
                max_tokens=250
            )
            assistant_message = response.choices[0].message.content.strip()
            self.add_to_history(assistant_message, role="assistant")
            return assistant_message
        except Exception as e:
            if "rate_limit" in str(e).lower():
                time.sleep(2)
                return "I'm experiencing a high volume of requests. One moment please..."
            return f"Error: {e}"

    def reset_state(self):
        """Reset the internal operation state."""
        self.operation = None
        self.step = 0
        self.data = {}

    def run(self):
        """Main execution loop."""
        print("\n" + "=" * 70)
        print("  Jenkins User Management Agent (Optimized Version)")
        print("=" * 70)
        
        success, message = self.jenkins_client.test_connection()
        if not success:
            print(f"✗ {message}\n")
            return
        
        print(f"✓ {message}")
        print(f"✓ AI Model: {self.model}")
        print("\n" + "-" * 70 + "\n")

        # Initial greeting
        self.add_to_history("Hello!", role="user")
        greeting = self.get_ai_response()
        print(f"Agent: {greeting}\n")

        while True:
            try:
                user_msg = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n\nGoodbye!")
                break

            if not user_msg: continue

            user_lower = user_msg.lower()
            self.add_to_history(user_msg, role="user")
            updates = [] # Consolidate system updates for this turn
            
            # 1. Intent Detection
            is_create = any(w in user_lower for w in ["create", "add", "new"])
            is_delete = any(w in user_lower for w in ["delete", "remove", "del"])
            is_list = any(w in user_lower for w in ["list", "show", "who"])
            
            if is_create and self.operation != "create":
                self.log_system("Switching to CREATE mode")
                self.reset_state()
                self.operation = "create"
                self.step = 1
                match = re.search(r'(?:create|add|new)(?:\s+user)?\s+([a-zA-Z0-9_-]+)', user_lower)
                if match: user_msg = match.group(1)
            elif is_delete and self.operation != "delete":
                self.log_system("Switching to DELETE mode")
                self.reset_state()
                self.operation = "delete"
                self.step = 1
                match = re.search(r'(?:delete|remove|del)(?:\s+user)?\s+([a-zA-Z0-9_-]+)', user_lower)
                if match: user_msg = match.group(1)
            elif is_list:
                self.log_system("Switching to LIST mode")
                self.operation = "list"

            # 2. Logic processing
            if self.operation == "create":
                if self.step == 1:
                    if user_lower in ["create", "add", "new"]: pass
                    else:
                        if not self.jenkins_client.user_exists(user_msg):
                            self.data["username"] = user_msg
                            self.step = 2
                            updates.append(f"SYSTEM: Username '{user_msg}' set. Ask for First Name.")
                        else:
                            updates.append(f"SYSTEM: Username '{user_msg}' exists. Ask for another.")
                elif self.step == 2:
                    self.data["first_name"] = user_msg
                    self.step = 3
                    updates.append(f"SYSTEM: First name set to '{user_msg}'. Ask for Last Name.")
                elif self.step == 3:
                    self.data["last_name"] = user_msg
                    self.step = 4
                    updates.append(f"SYSTEM: Last name set to '{user_msg}'. Ask for Email.")
                elif self.step == 4:
                    self.data["email"] = user_msg
                    self.step = 5
                    updates.append(f"SYSTEM: Email set. Provide summary and ask for confirmation.")
                elif self.step == 5:
                    if any(w in user_lower for w in ["yes", "y", "ok", "sure", "proceed"]):
                        self.log_system("Executing...")
                        is_valid, errors = validate_all_create_user_inputs(
                            self.data["username"], self.data["first_name"], 
                            self.data["last_name"], self.data["email"]
                        )
                        if not is_valid:
                            updates.append("SYSTEM: Validation failed: " + ", ".join(errors.values()))
                            self.step = 1 # Simple reset for now
                        else:
                            password = generate_password(self.data["first_name"], self.data["last_name"])
                            success, res = self.jenkins_client.create_user(
                                self.data["username"], password, 
                                self.data["first_name"], self.data["last_name"], 
                                self.data["email"]
                            )
                            if success: updates.append(f"SUCCESS: User created. Password: {password}")
                            else: updates.append(f"SYSTEM ERROR: {res}")
                            self.reset_state()
                    elif any(w in user_lower for w in ["no", "cancel"]):
                        updates.append("SYSTEM: Cancelled.")
                        self.reset_state()

            elif self.operation == "delete":
                if self.step == 1:
                    if user_lower in ["delete", "remove", "del"]: pass
                    else:
                        if self.jenkins_client.user_exists(user_msg):
                            self.data["username"] = user_msg
                            self.step = 2
                            updates.append(f"SYSTEM: User '{user_msg}' found. Ask for confirmation.")
                        else:
                            updates.append(f"SYSTEM: User '{user_msg}' not found.")
                            self.reset_state()
                elif self.step == 2:
                    if any(w in user_lower for w in ["yes", "y", "ok", "proceed"]):
                        self.log_system(f"Deleting {self.data['username']}...")
                        success, res = self.jenkins_client.delete_user(self.data["username"])
                        if success: updates.append(f"SUCCESS: User '{self.data['username']}' deleted.")
                        else: updates.append(f"SYSTEM ERROR: {res}")
                        self.reset_state()
                    elif any(w in user_lower for w in ["no", "cancel"]):
                        updates.append("SYSTEM: Deletion cancelled.")
                        self.reset_state()

            elif self.operation == "list":
                self.log_system("Listing users...")
                success, res = self.jenkins_client.list_users()
                if success:
                    names = [u.get('username') or u.get('id') for u in res]
                    updates.append(f"SUCCESS: Found: {', '.join(names)}")
                else:
                    updates.append(f"SYSTEM ERROR: {res}")
                self.reset_state()

            # 3. AI Turn (Consolidated)
            if updates:
                self.add_to_history("\n".join(updates), role="system")
            
            response = self.get_ai_response()
            print(f"\nAgent: {response}\n")

if __name__ == "__main__":
    agent = RobustJenkinsAgent()
    agent.run()
