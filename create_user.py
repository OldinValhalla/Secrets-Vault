import argparse
import getpass
import sys
from users import load_users, save_users, USERS_PATH, USERNAME_RE, SECRET_NAME_RE, ROLES, MIN_PASSWORD_LENGTH, MAX_PASSWORD_LENGTH
from werkzeug.security import generate_password_hash


#1. read the username and role from command line (argparse)

def read_username_and_role():
    parser = argparse.ArgumentParser(description='Create a new user.')
    parser.add_argument('username', type=str, help='Username for the new user')
    parser.add_argument('role', type=str, choices=ROLES, help='Role for the new user (admin or reader)')
    parser.add_argument('--allow', nargs='*', default=[], help='Secret names a reader may read')
    args = parser.parse_args()
    return args.username, args.role, args.allow

#2. refuse if the username doesnt match USERNAME_RE or the role isnt in ROLES

def validate_username_and_role(username, role, allowed):
    if not USERNAME_RE.fullmatch(username):
        print(f"Error: Username '{username}' is invalid. It must be between 3-32 characters long and can only contain alphanumeric characters, and underscores.")
        sys.exit(1)
    if role not in ROLES:
        print(f"Error: Role '{role}' is invalid. It must be one of {ROLES}.")
        sys.exit(1)
    if role == "admin" and allowed:
        print(f"Error: admins can read every secret, so --allow isn't used with them.")
        sys.exit(1)
    for name in allowed:
        if not SECRET_NAME_RE.fullmatch(name):
            print(f"Error: Secret name '{name}' is invalid.")
            sys.exit(1)


def load_existing_users():
    try:
        return load_users(USERS_PATH)
    except FileNotFoundError:
        return {}

#4. refuse if username already exists

def check_username_exists(users, username):
    if username in users:
        print(f"Error: Username '{username}' already exists.")
        sys.exit(1)

#5. ask for a password (getpass) and confirm it, refuse if they dont match or are too short/long

def get_and_validate_password():
    while True:
        password = getpass.getpass("Enter password: ")
        confirm_password = getpass.getpass("Confirm password: ")

        if password != confirm_password:
            print("Error: Passwords do not match. Please try again.")
            continue

        #6. check password length, refuse if too short or too long

        if len(password) < MIN_PASSWORD_LENGTH or len(password) > MAX_PASSWORD_LENGTH:
            print(f"Error: Password must be between {MIN_PASSWORD_LENGTH} and {MAX_PASSWORD_LENGTH} characters long.")
            continue

        return password
    

#7. hash it, add the record, save

def create_user_record(users, username, role, password, allowed):
    hashed_password = generate_password_hash(password)
    users[username] = {
        "role": role,
        "password_hash": hashed_password,
        "allowed": allowed
    }
    save_users(USERS_PATH, users)
    print(f"User '{username}' with role '{role}' created successfully.")


def main():
    username, role, allowed = read_username_and_role()
    validate_username_and_role(username, role, allowed)
    users = load_existing_users()
    check_username_exists(users, username)
    password = get_and_validate_password()
    create_user_record(users, username, role, password, allowed)

if __name__ == "__main__":
    main()
    