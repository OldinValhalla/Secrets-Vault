import os
import logging
import ssl 

from flask import Flask, render_template, request, jsonify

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

#TODO - Needs to move to an actual encrypted store, this is just a PoC in-memory dict
SECRETS = {
    "db_password": "PlaceholderPassw0rd!",
    "billing_api_key": "sk_test_PLACEHOLDER123",
}


@app.route('/')
def index():
    return render_template('index.html')

# Using curl to make a command to immediately call a secret name from the db***
#TODO - No auth/authorization on this at all yet - anyone who can reach it can read any secret
@app.route('/get/<name>')
def get_secret(name):
    app.logger.info(f"Secret '{name}' retrieved")  # TODO - should record who retrieved it, not just what
    return jsonify({"name": name, "value": SECRETS[name]})  # TODO - unknown names blow up with a 500 instead of a clean 404


#TODO - Also needs auth before this goes anywhere near real use
@app.route('/set', methods=['POST'])
def set_secret():
    name = request.form.get('name')
    value = request.form.get('value')

    if not name or not value:
        return jsonify({"error": "name and value are required"}), 400

    SECRETS[name] = value
    app.logger.info(f"Secret '{name}' created/updated")

    return jsonify({"status": "stored"}), 200

# Starts the flask development server in HTTP; change to encorporate certs for TLS. 
if __name__ == '__main__':
    app.run(host='0.0.0.0')
