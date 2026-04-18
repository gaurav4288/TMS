import json
import os
import webbrowser
import msal
from datetime import datetime


def generate_access_token(app_id, scopes, throw_error=True):
    """
    Generates Access token for microsoft graph api, if token is successfully generated
    then store in the ms_graph_api_token.json file  return
    the token else if throw_error is true ( production )
    print that it needs to generate the token and don't stop the code
    """
    access_token_cache = msal.SerializableTokenCache()
    token_response = None
    if os.path.exists("ms_graph_api_token.json"):
        access_token_cache.deserialize(open("ms_graph_api_token.json", "r").read())
        token_detail = json.load(
            open(
                "ms_graph_api_token.json",
            )
        )
        token_detail_key = list(token_detail["AccessToken"].keys())[0]
        token_expiration = datetime.fromtimestamp(
            int(token_detail["AccessToken"][token_detail_key]["expires_on"])
        )
        client = msal.PublicClientApplication(
            client_id=app_id, token_cache=access_token_cache
        )
        accounts = client.get_accounts()
        token_response = client.acquire_token_silent(scopes, accounts[0])
        if datetime.now() > token_expiration:
            if not accounts or not token_response:
                os.remove("ms_graph_api_token.json")
                access_token_cache = msal.SerializableTokenCache()
    if token_response is None:
        if throw_error:
            print("Please generate new refresh token")
            return token_response
        client = msal.PublicClientApplication(
            client_id=app_id, token_cache=access_token_cache
        )
        accounts = client.get_accounts()
        flow = client.initiate_device_flow(scopes=scopes)
        print("user_code: " + flow["user_code"])
        webbrowser.open("https://microsoft.com/devicelogin")
        token_response = client.acquire_token_by_device_flow(flow)

    with open("ms_graph_api_token.json", "w") as _f:
        _f.write(access_token_cache.serialize())

    return token_response
