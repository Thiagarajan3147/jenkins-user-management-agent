import os

# Jenkins User Management Agent Configuration

# Groq API Configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = "llama-3.1-8b-instant"

# Jenkins Configuration
JENKINS_URL = os.getenv("JENKINS_URL", "http://localhost:8080")
JENKINS_ADMIN_USER = os.getenv("JENKINS_ADMIN_USER", "admin")
JENKINS_ADMIN_TOKEN = os.getenv("JENKINS_ADMIN_TOKEN", "")

# Validation Rules
USERNAME_MIN_LENGTH = 3
USERNAME_MAX_LENGTH = 50
NAME_MIN_LENGTH = 1
NAME_MAX_LENGTH = 50
PASSWORD_MIN_LENGTH = 12

# Password Generation Pattern
PASSWORD_SPECIAL_CHARS = "@#$%&*"
PASSWORD_NUMBER_DIGITS = 4
