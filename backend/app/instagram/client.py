import httpx

from app.config.settings import settings
from app.instagram.constants import (
    GRAPH_BASE_URL,
    PROFILE_FIELDS,
    MEDIA_FIELDS,
    MEDIA_ENDPOINT,
    COLLABORATIVE_MEDIA_ENDPOINT,
)


class InstagramClient:

    def __init__(self):
        self.base_url = f"{GRAPH_BASE_URL}/{settings.META_API_VERSION}"
        self.access_token = settings.META_ACCESS_TOKEN
        self.instagram_account_id = settings.META_INSTAGRAM_ACCOUNT_ID

    def get_profile(self) -> dict:
        url = f"{self.base_url}/{self.instagram_account_id}"

        params = {
            "fields": ",".join(PROFILE_FIELDS),
            "access_token": self.access_token,
        }

        response = httpx.get(
            url,
            params=params,
            timeout=30,
        )

        response.raise_for_status()

        return response.json()

    def get_media(self) -> dict:
        url = f"{self.base_url}/{self.instagram_account_id}/media"

        params = {
            "fields": ",".join(MEDIA_FIELDS),
            "access_token": self.access_token,
        }

        response = httpx.get(
            url,
            params=params,
            timeout=30,
        )
        if response.status_code != 200:
            print("META API ERROR:")
            print(response.status_code)
            print(response.text)


        response.raise_for_status()

        return response.json()
    
    def get_collaborative_media(self) -> dict:
        url = (
            f"{self.base_url}/"
            f"{self.instagram_account_id}"
            f"{COLLABORATIVE_MEDIA_ENDPOINT}"
        )

        params = {
            "fields": ",".join(MEDIA_FIELDS),
            "access_token": self.access_token,
        }

        response = httpx.get(
            url,
            params=params,
            timeout=30,
        )
        if response.status_code != 200:
            print("META COLLABORATIVE MEDIA API ERROR:")
            print(response.status_code)
            print(response.text)

        response.raise_for_status()

        return response.json()
    
    def get_media_details(self, media_id: str) -> dict:
        url = f"{self.base_url}/{media_id}"

        params = {
            "fields": ",".join(MEDIA_FIELDS),
            "access_token": self.access_token,
        }

        response = httpx.get(
            url,
            params=params,
            timeout=30,
        )

        if response.status_code != 200:
            print("META MEDIA DETAILS API ERROR:")
            print(response.status_code)
            print(response.text)

        response.raise_for_status()

        return response.json()