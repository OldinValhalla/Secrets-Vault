# ==================================================
# 1. IMPORTS AND APPLICATION CONFIGURATION
# ==================================================

import os
import logging
import ssl
import sqlite3
import ipaddress
import hmac

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    make_response,
    g,
    redirect,
    has_request_context
)

from cryptography.fernet import InvalidToken
from database import verify_database

from sessions import (
    create_session,
    get_session,
    destroy_session,
    get_csrf_token
)

from users import (
    load_users,
    verify_login,
    is_locked,
    can_read,
    record_failure,
    clear_failures,
    USERS_PATH,
    USERNAME_RE,
    SECRET_NAME_RE
)

SECURE_COOKIES = os.environ.get(
    "SECURE_COOKIES", "1"
) != "0"


app = Flask(__name__)

class AuditContextFilter(logging.Filter):
    def filter(self, record):
        if has_request_context():
            record.user = g.get("username", "-")
            record.ip = client_ip()
        else:
            record.user = "-"
            record.ip = "-"
        return True

file_handler = logging.FileHandler("/app/logs/flask_app.log")
stream_handler = logging.StreamHandler()
for handler in (file_handler, stream_handler):
    handler.addFilter(AuditContextFilter())

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s user=%(user)s ip=%(ip)s : %(message)s',
    handlers=[file_handler, stream_handler],
)

from secret_store import (
    store_create,
    store_get,
    store_update,
    store_delete
)


# ==================================================
# 2. STARTUP VERIFICATION
# ==================================================

# Rather than silently creating a new table if SQL table does not exist and presenting user with an empty db. 
# Instead, fail if not correctly loaded from sqlite.
try:
    verify_database()
except sqlite3.Error:
    app.logger.exception(
        "Database verification failed during startup"
    )
    raise

# Load provisioned user accounts at startup
try:
    USERS = load_users(USERS_PATH)
except (OSError, ValueError):
    app.logger.exception(
        "User account loading failed during startup"
    )
    raise


# ==================================================
# 3. SECURITY MIDDLEWARE
# ==================================================

def client_ip():
    raw = request.headers.get("X-Real-IP", "")
    try:
        return str(ipaddress.ip_address(raw))
    except ValueError: 
        return "unknown"

@app.before_request #every route except /login requires a valid session
def load_session(): 
    if request.endpoint in ["login"]:
        return  # Allow access to index and login without session

    session_id = request.cookies.get("session_id")
    username = get_session(session_id)
    record = USERS.get(username) if username else None
    if record is None:
        app.logger.warning(f"Unauthorized request blocked from {client_ip()}")
        if request.accept_mimetypes.best_match(["application/json", "text/html"]) == "text/html":
            return redirect("/login")
        return jsonify({"error": "Unauthorized"}), 401
    g.username = username
    g.role = record["role"]  # Store the role in the global context for logging purposes
    g.csrf_token = get_csrf_token(session_id)

    if request.method == "POST":
        sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
        if not hmac.compare_digest(sent.encode(), g.csrf_token.encode()):
            app.logger.warning(f"CRSF token rejected: {g.username} from {client_ip()}")
            return jsonify({"error": "invalid csrf token"}), 403


# Prevent caching of sensitive responses
@app.after_request
def prevent_caching(response):

    response.headers["Cache-Control"] = "no-store"

    return response


# ==================================================
# 4. AUTHENTICATION ROUTES
# ==================================================

def login_error(wants_html):
    if wants_html:
        return render_template("login.html", error ="Invalid credentials"), 401
    return jsonify({"error": "invalid credentials"}), 401


@app.route('/login', methods=['GET','POST'])
def login():
    if request.method =="GET":
        return render_template("login.html")
    wants_html = request.accept_mimetypes.best_match(["application/json", "text/html"]) == "text/html"
    username = request.form.get('username')
    password = request.form.get('password')

    if not username or not password:
        return login_error(wants_html)
    safe_name = username if USERNAME_RE.fullmatch(username) else "invalid"

    if is_locked(username):
        app.logger.warning(f"Login blocked, account locked: {safe_name} from {client_ip()}")
        return login_error(wants_html)
    user_record = verify_login(USERS, username, password)

    if user_record:
        clear_failures(username)  # Clear failures on successful login
        session_id = create_session(username)
        if wants_html:
            response = redirect("/", code=303)
        else:
            response = make_response(jsonify({"message": f"Welcome {username}!", "role": user_record["role"], "csrf_token": get_csrf_token(session_id)}), 200)
        response.set_cookie('session_id', session_id, httponly=True, secure=SECURE_COOKIES, samesite='Strict')
        app.logger.info(f"Login success: {safe_name} ({user_record['role']}) from {client_ip()}")
        return response
    else:
        record_failure(username)
        app.logger.warning(f"Login failed: {safe_name} from {client_ip()}")
        return login_error(wants_html)


@app.route('/logout', methods=['POST'])
def logout():
    wants_html = request.accept_mimetypes.best_match(["application/json", "text/html"]) == "text/html"
    session_id = request.cookies.get('session_id')
    destroy_session(session_id)
    if wants_html:
        response = redirect("/login", code=303)
    else:
        response = make_response(jsonify({"message": "Logged out"}), 200)
    response.set_cookie('session_id', '', expires=0, httponly=True, secure=SECURE_COOKIES, samesite='Strict')
    app.logger.info(f"Logout: {g.username}")
    return response


# ==================================================
# 5. FRONTEND ROUTES
# ==================================================


@app.route('/')
def index():
    return render_template('index.html', username=g.username, role=g.role, csrf_token=g.csrf_token)


# ==================================================
# 6. SECRET MANAGEMENT
# ==================================================

# Input validation
# Defines secret name len.limits
def valid_secret_name(name):
    return isinstance(name, str) and SECRET_NAME_RE.fullmatch(name) is not None

def valid_secret_value(value):
    return (
        isinstance(value, str)
        and 1 <= len(value.encode("utf-8")) <= 8192
    )


# Create secret
# Create only, preventing overwriting existing secrets.
@app.route("/create", methods=["POST"])
def create_secret():

    # Auth Account for creating
    if g.role != "admin":
        app.logger.warning(
            f"Secret creation denied: {g.username}"
        )
        return jsonify({
            "error": "forbidden"
        }), 403

    name = request.form.get("name")
    value = request.form.get("value")

    if not valid_secret_name(name):
        return jsonify({
            "error": "Invalid secret name"
        }), 400

    if not valid_secret_value(value):
        return jsonify({
            "error": "Invalid secret value"
        }), 400

    try:
        store_create(name, value)

    except sqlite3.IntegrityError:
        if request.accept_mimetypes.best_match(
            ["application/json", "text/html"]
        ) == "text/html":
            return render_template(
                "error.html",
                message="A secret with this name already exists."
            ), 409
        
        return jsonify({
            "error": "Secret already exists"
        }), 409

    app.logger.info(f"Secret created: {g.username} -> {name}")

    # Display successful creation in the browser
    if request.accept_mimetypes.best_match(
        ["application/json", "text/html"]
    ) == "text/html":
        return render_template(
            "result.html",
            operation="Create Secret",
            message="Secret successfully created.",
            name=name
        ), 201

    # Retain JSON response for API requests
    return jsonify({
        "status": "created"
    }), 201

#lookup secret for html
@app.route("/lookup", methods=["GET"])
def lookup_secret():
    name =request.args.get("name")
    if not valid_secret_name(name):
        return jsonify({"error": "invalid secret name"}), 400
    return redirect(f"/get/{name}", code=303)


# Read secret
# Retrieve a secret following authentication
# and secret-specific authorisation.
@app.route("/get/<name>", methods=["GET"])
def get_secret(name):

    if not valid_secret_name(name):
        return jsonify({
            "error": "Invalid secret name"
        }), 400

    record = USERS[g.username]

    if not can_read(record, name):
        app.logger.warning(
            f"Secret read denied: {g.username} -> {name}"
        )
        return jsonify({
            "error": "forbidden"
        }), 403

    try:
        value = store_get(name)

    except InvalidToken:

        app.logger.error(
            f"Secret decryption failed: {g.username} -> {name}"
        )

        return jsonify({
            "error": "Unable to decrypt secret"
        }), 500

    if value is None:
        if request.accept_mimetypes.best_match(
            ["application/json", "text/html"]
        ) == "text/html":
            return render_template(
                "error.html",
                message="Secret not found."
            ), 404

        return jsonify({
            "error": "Secret not found"
        }), 404

    app.logger.info(
        f"Secret read: {g.username} -> {name}"
    )

    # Display retrieved secret in the browser
    if request.accept_mimetypes.best_match(
        ["application/json", "text/html"]
    ) == "text/html":

        return render_template(
            "secret.html",
            name=name,
            value=value
        ), 200

    # Retain JSON response for API requests
    return jsonify({
        "name": name,
        "value": value
    }), 200


# Update secret
# New function to allow previously stored secrets to be changed and updated
@app.route("/update", methods=["POST"])
def update_secret():

    #Auth Account for creating
    if g.role != "admin":
        app.logger.warning(
            f"Secret update denied: {g.username}"
        )
        return jsonify({
            "error": "forbidden"
        }), 403

    name = request.form.get("name")
    value = request.form.get("value")

    if not valid_secret_name(name):
        return jsonify({
            "error": "Invalid secret name"
        }), 400

    if not valid_secret_value(value):
        return jsonify({
            "error": "Invalid secret value"
        }), 400

    if not store_update(name, value):
        if request.accept_mimetypes.best_match(
            ["application/json", "text/html"]
        ) == "text/html":
            return render_template(
                "error.html",
                message="Secret not found."
            ), 404

        return jsonify({
            "error": "Secret not found"
        }), 404

    app.logger.info(f"Secret updated: {g.username} -> {name}")


    if request.accept_mimetypes.best_match(
        ["application/json", "text/html"]
    ) == "text/html":
        return render_template(
            "result.html",
            operation="Update Secret",
            message="Secret successfully updated.",
            name=name
        ), 200

    return jsonify({
        "status": "updated"
    }), 200


# Delete secret
# function to allow deletion of stored secrets
@app.route("/delete", methods=["POST"])
def delete_secret():

    #Auth Account for creating
    if g.role != "admin":
        app.logger.warning(
            f"Secret deletion denied: {g.username}"
        )
        return jsonify({
            "error": "forbidden"
        }), 403

    name = request.form.get("name")

    if not valid_secret_name(name):
        return jsonify({
            "error": "Invalid secret name"
        }), 400

    if not store_delete(name):
        if request.accept_mimetypes.best_match(
            ["application/json", "text/html"]
        ) == "text/html":
            return render_template(
                "error.html",
                message="Secret not found."
            ), 404

        return jsonify({
            "error": "Secret not found"
        }), 404

    app.logger.info(f"Secret deleted: {g.username} -> {name}")

    if request.accept_mimetypes.best_match(
        ["application/json", "text/html"]
    ) == "text/html":
        return render_template(
            "result.html",
            operation="Delete Secret",
            message="Secret successfully deleted.",
            name=name
        ), 200

    return jsonify({
        "status": "deleted"
    }), 200


# ==================================================
# 7. ERROR HANDLING
# ==================================================

# Prevent raw database exceptions from being returned to users
@app.errorhandler(sqlite3.Error)
def handle_database_error(error):

    app.logger.error(
        "Database operation failed: %s",
        type(error).__name__
    )

    return jsonify({
        "error": "Storage operation failed"
    }), 500


# ==================================================
# 8. TLS AND APPLICATION EXECUTION
# ==================================================

#TLS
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
