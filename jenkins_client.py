import requests
from requests.auth import HTTPBasicAuth
from config import JENKINS_URL, JENKINS_ADMIN_USER, JENKINS_ADMIN_TOKEN


class JenkinsClient:
    """Client for interacting with Jenkins REST API."""
    
    def __init__(self):
        """Initialize Jenkins client with configuration."""
        self.base_url = JENKINS_URL.rstrip('/')
        self.auth = HTTPBasicAuth(JENKINS_ADMIN_USER, JENKINS_ADMIN_TOKEN)
        self.crumb = None
        self.crumb_field = None
    
    def get_crumb(self):
        """
        Get CSRF crumb token from Jenkins.
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            url = f"{self.base_url}/crumbIssuer/api/xml?xpath=concat(//crumbRequestField,%22:%22,//crumb)"
            response = requests.get(url, auth=self.auth, timeout=10)
            
            if response.status_code == 200:
                # Response format: "Jenkins-Crumb:abc123..."
                crumb_data = response.text.strip()
                if ':' in crumb_data:
                    self.crumb_field, self.crumb = crumb_data.split(':', 1)
                    return True
                else:
                    print(f"Unexpected crumb format: {crumb_data}")
                    return False
            elif response.status_code == 404:
                # CSRF protection might be disabled
                print("Warning: CSRF protection not enabled on Jenkins")
                return True
            else:
                print(f"Failed to get crumb: {response.status_code} - {response.text}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"Error connecting to Jenkins: {e}")
            return False
    
    def user_exists(self, username):
        """
        Check if a user exists in Jenkins.
        """
        try:
            url = f"{self.base_url}/user/{username}/api/json"
            response = requests.get(url, auth=self.auth, timeout=10)
            return response.status_code == 200
        except Exception:
            return False

    def create_user(self, username, password, first_name, last_name, email):
        """
        Create a new user in Jenkins.
        """
        # Get fresh crumb
        if not self.get_crumb():
            return False, "Failed to get CSRF token from Jenkins"
        
        try:
            url = f"{self.base_url}/securityRealm/createAccountByAdmin"
            
            # Prepare headers
            headers = {}
            if self.crumb and self.crumb_field:
                headers[self.crumb_field] = self.crumb
            
            # Prepare form data
            full_name = f"{first_name} {last_name}"
            data = {
                'username': username,
                'password1': password,
                'password2': password,
                'fullname': full_name,
                'email': email
            }
            
            # Make request
            print(f"[SYSTEM] POST to {url}")
            response = requests.post(
                url,
                auth=self.auth,
                headers=headers,
                data=data,
                timeout=10,
                allow_redirects=False # Stay at the 302 to check where it's going
            )
            
            print(f"[SYSTEM] Jenkins response code: {response.status_code}")
            
            # If 302, check where it redirects
            if response.status_code == 302:
                location = response.headers.get('Location', '')
                print(f"[SYSTEM] Redirected to: {location}")
                
                # Check for known error patterns in the redirect URL
                if 'error' in location.lower() or 'fail' in location.lower():
                    return False, f"Jenkins redirected to an error page: {location}"
                
                # Verify if the user actually exists now
                # Wait a tiny bit for Jenkins to commit the change if needed
                import time
                time.sleep(0.5) 
                
                if self.user_exists(username):
                    return True, f"User '{username}' created successfully!"
                else:
                    return False, f"Jenkins redirected to {location} but user '{username}' was not found. This often happens if the username is already taken or invalid."

            if response.status_code == 200:
                # 200 is suspicious for this endpoint unless it's an error page
                content_lower = response.text.lower()
                if "error" in content_lower or "failed" in content_lower:
                    # Try to extract the error message
                    import re
                    match = re.search(r'class="error">(.*?)</div>', response.text)
                    if not match:
                        match = re.search(r'class="warning">(.*?)</div>', response.text)
                    
                    error_detail = match.group(1) if match else "Check Jenkins logs for details."
                    return False, f"Jenkins returned an error page: {error_detail}"

                # Still verify existence
                if self.user_exists(username):
                    return True, f"User '{username}' created successfully!"
                else:
                    return False, "Jenkins returned 200 but user was not found. There might be a silent validation error."

            if response.status_code == 400:
                return False, f"Bad request. User '{username}' might already exist."
            elif response.status_code == 401:
                return False, "Authentication failed. Please check Jenkins credentials."
            elif response.status_code == 403:
                return False, "Permission denied. Admin privileges required."
            else:
                return False, f"Failed to create user: {response.status_code} - {response.text[:200]}"
                
        except requests.exceptions.RequestException as e:
            return False, f"Error connecting to Jenkins: {e}"
    
    def delete_user(self, username):
        """
        Delete a user from Jenkins.
        
        Args:
            username (str): Username to delete
            
        Returns:
            tuple: (success, message)
        """
        # Get fresh crumb
        if not self.get_crumb():
            return False, "Failed to get CSRF token from Jenkins"
        
        try:
            # Correct endpoint for deleting users
            url = f"{self.base_url}/user/{username}/doDelete"
            
            # Prepare headers
            headers = {}
            if self.crumb and self.crumb_field:
                headers[self.crumb_field] = self.crumb
            
            # Make request (POST with no data needed)
            print(f"[SYSTEM] POST to {url}")
            response = requests.post(
                url,
                auth=self.auth,
                headers=headers,
                timeout=10,
                allow_redirects=False
            )
            
            # Check response
            print(f"[SYSTEM] Jenkins response code: {response.status_code}")
            if response.status_code in [200, 302]:
                return True, f"User '{username}' deleted successfully!"
            elif response.status_code == 400:
                return False, f"Bad request. User '{username}' might not exist."
            elif response.status_code == 401:
                return False, "Authentication failed. Please check Jenkins credentials."
            elif response.status_code == 403:
                return False, "Permission denied. Admin privileges required."
            elif response.status_code == 404:
                return False, f"User '{username}' not found."
            else:
                return False, f"Failed to delete user: {response.status_code} - {response.text[:200]}"
                
        except requests.exceptions.RequestException as e:
            return False, f"Error connecting to Jenkins: {e}"
    
    def list_users(self):
        """
        List all users in Jenkins.
        
        Returns:
            tuple: (success, users_list or error_message)
        """
        endpoints = [
            f"{self.base_url}/asynchPeople/api/json",
            f"{self.base_url}/api/json?tree=people[user[id,fullName]]",
            f"{self.base_url}/securityRealm/api/json?tree=users[id,fullName]"
        ]
        
        for url in endpoints:
            try:
                print(f"[SYSTEM] Trying to list users via {url}")
                response = requests.get(url, auth=self.auth, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    users = []
                    
                    # Case 1: asynchPeople / people tree
                    if 'people' in url or 'asynchPeople' in url:
                        user_source = data.get('users', []) or data.get('people', [])
                        for entry in user_source:
                            user_info = entry.get('user', {})
                            if user_info:
                                users.append({
                                    'username': user_info.get('id') or user_info.get('fullName'),
                                    'fullName': user_info.get('fullName')
                                })
                    
                    # Case 2: securityRealm
                    elif 'securityRealm' in url:
                        for user_info in data.get('users', []):
                            users.append({
                                'username': user_info.get('id'),
                                'fullName': user_info.get('fullName')
                            })
                    
                    if users:
                        return True, users
            except Exception as e:
                print(f"[SYSTEM] Error with {url}: {e}")
                continue
                
        return False, "User listing is not enabled or supported on this Jenkins instance via standard API endpoints."

    def test_connection(self):
        """
        Test connection to Jenkins server.
        
        Returns:
            tuple: (success, message)
        """
        try:
            url = f"{self.base_url}/api/json"
            response = requests.get(url, auth=self.auth, timeout=10)
            
            if response.status_code == 200:
                return True, "Successfully connected to Jenkins!"
            elif response.status_code == 401:
                return False, "Authentication failed. Please check credentials."
            elif response.status_code == 403:
                return False, "Access forbidden. Please check permissions."
            else:
                return False, f"Connection failed: {response.status_code}"
                
        except requests.exceptions.ConnectionError:
            return False, f"Cannot connect to Jenkins at {self.base_url}. Is Jenkins running?"
        except requests.exceptions.RequestException as e:
            return False, f"Error connecting to Jenkins: {e}"
