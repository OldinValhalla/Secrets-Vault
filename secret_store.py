# secret_store.py
_SECRETS = {"db_password": ..., "billing_api_key": ...} 
def store_get(name): ...    # returns the value, or None if the name isn't there
def store_set(name, value): ...
