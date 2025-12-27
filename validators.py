import re
import random
import string
from config import (
    USERNAME_MIN_LENGTH,
    USERNAME_MAX_LENGTH,
    NAME_MIN_LENGTH,
    NAME_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    PASSWORD_SPECIAL_CHARS,
    PASSWORD_NUMBER_DIGITS
)


def validate_username(username):
    """
    Validate username according to Jenkins requirements.
    
    Args:
        username (str): Username to validate
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not username:
        return False, "Username cannot be empty"
    
    if len(username) < USERNAME_MIN_LENGTH:
        return False, f"Username must be at least {USERNAME_MIN_LENGTH} characters long"
    
    if len(username) > USERNAME_MAX_LENGTH:
        return False, f"Username must not exceed {USERNAME_MAX_LENGTH} characters"
    
    if not username[0].isalpha():
        return False, "Username must start with a letter"
    
    # Allow alphanumeric, hyphens, and underscores
    if not re.match(r'^[a-zA-Z][a-zA-Z0-9_-]*$', username):
        return False, "Username can only contain letters, numbers, hyphens, and underscores"
    
    return True, ""


def validate_name(name, field_name="Name"):
    """
    Validate first name or last name.
    
    Args:
        name (str): Name to validate
        field_name (str): Field name for error messages
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not name:
        return False, f"{field_name} cannot be empty"
    
    if len(name) < NAME_MIN_LENGTH:
        return False, f"{field_name} must be at least {NAME_MIN_LENGTH} character long"
    
    if len(name) > NAME_MAX_LENGTH:
        return False, f"{field_name} must not exceed {NAME_MAX_LENGTH} characters"
    
    # Allow letters, spaces, hyphens, and apostrophes
    if not re.match(r"^[a-zA-Z\s\-']+$", name):
        return False, f"{field_name} can only contain letters, spaces, hyphens, and apostrophes"
    
    return True, ""


def validate_email(email):
    """
    Validate email address format.
    
    Args:
        email (str): Email to validate
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not email:
        return False, "Email cannot be empty"
    
    # RFC 5322 compliant email regex (simplified)
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    if not re.match(email_pattern, email):
        return False, "Invalid email format. Please use format: user@example.com"
    
    return True, ""


def generate_password(first_name, last_name):
    """
    Generate a strong password based on first and last name.
    
    Pattern: <FirstName><LastName><SpecialChar><4-digit-number>!
    Example: JohnDoe@2847!
    
    Args:
        first_name (str): User's first name
        last_name (str): User's last name
        
    Returns:
        str: Generated password
    """
    # Capitalize first letter of each name
    first_part = first_name.strip().capitalize()
    last_part = last_name.strip().capitalize()
    
    # Random special character
    special_char = random.choice(PASSWORD_SPECIAL_CHARS)
    
    # Random 4-digit number
    random_number = ''.join(random.choices(string.digits, k=PASSWORD_NUMBER_DIGITS))
    
    # Combine all parts
    password = f"{first_part}{last_part}{special_char}{random_number}!"
    
    return password


def validate_all_create_user_inputs(username, first_name, last_name, email):
    """
    Validate all inputs for user creation.
    
    Args:
        username (str): Username
        first_name (str): First name
        last_name (str): Last name
        email (str): Email address
        
    Returns:
        tuple: (is_valid, dict of errors)
    """
    errors = {}
    
    # Validate username
    valid, error = validate_username(username)
    if not valid:
        errors['username'] = error
    
    # Validate first name
    valid, error = validate_name(first_name, "First name")
    if not valid:
        errors['first_name'] = error
    
    # Validate last name
    valid, error = validate_name(last_name, "Last name")
    if not valid:
        errors['last_name'] = error
    
    # Validate email
    valid, error = validate_email(email)
    if not valid:
        errors['email'] = error
    
    is_valid = len(errors) == 0
    return is_valid, errors
