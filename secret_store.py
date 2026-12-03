# secret_store.py
_SECRETS = {"db_password": "PlaceholderPassw0rd!", "billing_api_key": "sk_test_PLACEHOLDER123"} 
def store_get(name): 
        return _SECRETS.get(name)   # returns the value, or None if the name isn't there

def store_set(name, value):
        _SECRETS[name] = value
