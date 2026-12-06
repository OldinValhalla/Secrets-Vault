import os
import logging
import ssl


from flask import Flask, render_template, request, jsonify, make_response, g
from sessions import create_session, get_session, destroy_session
from users import load_users, verify_login, is_locked, can_read, record_failure, clear_failures, USERS_PATH, USERNAME_RE, SECRET_NAME_RE

SECURE_COOKIES = os.environ.get("SECURE_COOKIES", "1") != "0"

USERS = load_users(USERS_PATH)  # Load users at startup

app = Flask(__name__)

#TODO - Need to check what the logging requirements for the STIG are
logging.basicConfig(level=logging.DEBUG,
                    format='%(asctime)s %(levelname)s %(name)s %(threadName)s : %(message)s',
                    handlers=[
                        logging.FileHandler("/app/logs/flask_app.log"),
                        logging.StreamHandler()
                    ])

#TODO - This was going to be used to encrypt SECRETS at rest, never got wired up
MASTER_KEY = "vault-master-2024"

from secret_store import store_get, store_set
# /get calls store_get(name), /set calls store_set(name, value)

@app.before_request
def load_session(): #let request through if request.endpoint is "index" or "login". read the cookie with request.cookies.get("session_id"). call get_session(...) on it, which returns the username or none. if none, return 401. if username, set g.username = username and let request through.
    if request.endpoint in ["index", "login"]:
        return  # Allow access to index and login without session

    session_id = request.cookies.get("session_id")
    username = get_session(session_id)
    record = USERS.get(username) if username else None
    if record is None:
        app.logger.warning("Unauthorized request blocked")
        return jsonify({"error": "Unauthorized"}), 401
    g.username = username
    g.role = record["role"]  # Store the role in the global context for logging purposes

@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username')
    password = request.form.get('password')

    if not username or not password:
        return jsonify({"error": "Login required"}), 401
    safe_name = username if USERNAME_RE.fullmatch(username) else "invalid"

    if is_locked(username):
        app.logger.warning(f"Login blocked, account locked: {safe_name}")
        return jsonify({"error": "invalid credentials"}), 401 
    user_record = verify_login(USERS, username, password)

    if user_record:
        clear_failures(username)  # Clear failures on successful login
        session_id = create_session(username)
        response = make_response(jsonify({"message": f"Welcome {username}!", "role": user_record["role"]}), 200)
        response.set_cookie('session_id', session_id, httponly=True, secure=SECURE_COOKIES, samesite='Strict')
        app.logger.info(f"Login success: {safe_name} ({user_record['role']})")
        return response
    else:
        record_failure(username)
        app.logger.warning(f"Login failed: {safe_name}")
        return jsonify({"error": "invalid credentials"}), 401

@app.route('/')
def index():
    return render_template('index.html')

# Using curl to make a command to immediately call a secret name from the db***
@app.route('/get/<name>')
def get_secret(name):
    if not SECRET_NAME_RE.fullmatch(name):
        return jsonify({"error": "invalid name"}), 400
    record = USERS[g.username]
    if not can_read(record, name):
        app.logger.warning(f"Secret read denied: {g.username} -> {name}")
        return jsonify({"error": "forbidden"}), 403
    value = store_get(name)
    if value is None:
        return jsonify({"error": "not found"}), 404
    app.logger.info(f"Secret read: {g.username} -> {name}")
    return jsonify({"name": name, "value": value})

#TODO - Also needs auth before this goes anywhere near real use
@app.route('/set', methods=['POST'])
def set_secret():
    name = request.form.get('name')
    value = request.form.get('value')

    if not name or not value:
        return jsonify({"error": "name and value are required"}), 400

    store_set(name, value)
    app.logger.info(f"Secret '{name}' created/updated")

    return jsonify({"status": "stored"}), 200

@app.route('/logout', methods=['POST'])
def logout():
    session_id = request.cookies.get('session_id')
    destroy_session(session_id)
    response = make_response(jsonify({"message": "Logged out"}), 200)
    response.set_cookie('session_id', '', expires=0, httponly=True, secure=SECURE_COOKIES, samesite='Strict')
    app.logger.info(f"Logout: {g.username})")
    return response

# Changed from starting the flask development server in HTTP; to encorporate Flask Certs for TLS.
if __name__ == '__main__':

    tls_context = ssl.SSLContext(
        ssl.PROTOCOL_TLS_SERVER
    )

    tls_context.minimum_version = ssl.TLSVersion.TLSv1_2
    tls_context.maximum_version = ssl.TLSVersion.TLSv1_3

    tls_context.set_ciphers(
        "ECDHE-RSA-AES256-GCM-SHA384:"
        "ECDHE-RSA-AES128-GCM-SHA256"
    )

    tls_context.load_cert_chain(
        certfile="/app/certs/flask.crt",
        keyfile="/app/certs/flask.key"
    )

    app.run(
        host="0.0.0.0",
        port=5000,
        ssl_context=tls_context,
        debug=False
    )