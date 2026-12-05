import os
import logging
import ssl 
import sqlite3
import re

from flask import Flask, render_template, request, jsonify
from cryptography.fernet import InvalidToken
from database import verify_database


app = Flask(__name__)


#TODO - Need to check what the logging requirements for the STIG are
logging.basicConfig(level=logging.DEBUG,
                    format='%(asctime)s %(levelname)s %(name)s %(threadName)s : %(message)s',
                    handlers=[
                        logging.FileHandler("/app/logs/flask_app.log"),
                        logging.StreamHandler()
                    ])


from secret_store import (
    store_create,
    store_get,
    store_update,
    store_delete
)


# Rather than silently creating a new table if SQL table does not exist and presenting user with an empty db. 
# Instead, fail if not correctly loaded from sqlite.
try:
    verify_database()
except sqlite3.Error:
    app.logger.exception(
        "Database verification failed during startup"
    )
    raise


# Very stuck here, allowed AI to generate what was needed.
# Defines secret name len.limits
def valid_secret_name(name):
    """Validate the supplied secret identifier."""

    return (
        isinstance(name, str)
        and re.fullmatch(
            r"[A-Za-z0-9_.-]{1,128}",
            name
        ) is not None
    )

def valid_secret_value(value):
    """Validate the supplied secret value."""

    return (
        isinstance(value, str)
        and 1 <= len(value.encode("utf-8")) <= 8192
    )


# Prevent caching of sensitive responses
@app.after_request
def prevent_caching(response):

    response.headers["Cache-Control"] = "no-store"

    return response








@app.route('/')
def index():
    return render_template('index.html')

# Using curl to make a command to immediately call a secret name from the db
# Updated to distinguish missing secret and encryption failure.
# TODO Still need to introduce auth: role and allowed checks before calling function as either ADMIN or READER. 
@app.route("/get/<name>", methods=["GET"])
def get_secret(name):

    if not valid_secret_name(name):
        return jsonify({
            "error": "Invalid secret name"
        }), 400

    try:
        value = store_get(name)

    except InvalidToken:

        app.logger.error(
            "Secret decryption failed"
        )

        return jsonify({
            "error": "Unable to decrypt secret"
        }), 500

    if value is None:
        return jsonify({
            "error": "Secret not found"
        }), 404

    app.logger.info("Secret retrieved")

    return jsonify({
        "name": name,
        "value": value
    }), 200


#/set_secret replaced to prevent this function from overwritting previously stored secrets. Now create only. 
# TODO Still requires Auth to verify accounts are ADMIN before calling this function.
@app.route("/create", methods=["POST"])
def create_secret():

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
        return jsonify({
            "error": "Secret already exists"
        }), 409

    app.logger.info("Secret created")

    return jsonify({
        "status": "created"
    }), 201


# New function to allow previously stored secrets to be changed and updated
# TODO till requires Auth to verify accounts are ADMIN before calling this function.
@app.route("/update", methods=["POST"])
def update_secret():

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
        return jsonify({
            "error": "Secret not found"
        }), 404

    app.logger.info("Secret updated")

    return jsonify({
        "status": "updated"
    }), 200


# function to allow deletion of stored secrets
# TODO Still requires Auth to verify accounts are ADMIN before calling this function.
@app.route("/delete", methods=["POST"])
def delete_secret():

    name = request.form.get("name")

    if not valid_secret_name(name):
        return jsonify({
            "error": "Invalid secret name"
        }), 400

    if not store_delete(name):
        return jsonify({
            "error": "Secret not found"
        }), 404

    app.logger.info("Secret deleted")

    return jsonify({
        "status": "deleted"
    }), 200


# Prevent raw database exceptions from being returned to users
# TODO Review later for merging with LOGGING and IDENTITY of and AUTHENTICATED USER. 
@app.errorhandler(sqlite3.Error)
def handle_database_error(error):

    app.logger.error(
        "Database operation failed: %s",
        type(error).__name__
    )

    return jsonify({
        "error": "Storage operation failed"
    }), 500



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