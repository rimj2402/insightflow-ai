from sqlalchemy.orm import Session

from app.instagram.client import InstagramClient
from app.instagram.schemas import (
    InstagramProfileResponse,
    InstagramSyncResponse,
)
from app.models.instagram_account import InstagramAccount


class InstagramService:

    def __init__(self):
        self.client = InstagramClient()

    def get_profile(self) -> InstagramProfileResponse:
        profile_data = self.client.get_profile()

        return InstagramProfileResponse(**profile_data)

    def sync_profile(self, db: Session) -> InstagramSyncResponse:
        profile_data = self.client.get_profile()

        instagram_account_id = self.client.instagram_account_id

        existing_account = (
            db.query(InstagramAccount)
            .filter(
                InstagramAccount.instagram_account_id
                == instagram_account_id
            )
            .first()
        )

        if existing_account:
            existing_account.username = profile_data["username"]

            db.commit()
            db.refresh(existing_account)

            return InstagramSyncResponse(
                id=existing_account.id,
                instagram_account_id=existing_account.instagram_account_id,
                username=existing_account.username,
            )

        else:
            new_account = InstagramAccount(
                instagram_account_id=instagram_account_id,
                username=profile_data["username"],
            )

            db.add(new_account)
            db.commit()
            db.refresh(new_account)

            return InstagramSyncResponse(
                id=new_account.id,
                instagram_account_id=new_account.instagram_account_id,
                username=new_account.username,
            )
    def get_media(self) -> dict:
        own_media = self.client.get_media()
        collaborative_media = self.client.get_collaborative_media()

        combined_media = (
            own_media.get("data", [])
            + collaborative_media.get("data", [])
        )
        

        unique_media = {}

        for media in combined_media:
            unique_media[media["id"]] = media

        return {
            "data": list(unique_media.values())
        }
        
    def get_collaborative_media(self) -> dict:
        return self.client.get_collaborative_media()
    
    
    # def get_media(self) -> dict:
    #     url = f"{self.base_url}/{self.instagram_account_id}{MEDIA_ENDPOINT}"

    #     params = {
    #         "fields": ",".join(MEDIA_FIELDS),
    #         "access_token": self.access_token,
    #     }

    #     response = httpx.get(
    #         url,
    #         params=params,
    #         timeout=30,
    #     )

    #     response.raise_for_status()

    #     return response.json()


    # def get_collaborative_media(self) -> dict:
    #     url = (
    #         f"{self.base_url}/"
    #         f"{self.instagram_account_id}"
    #         f"{COLLABORATIVE_MEDIA_ENDPOINT}"
    #     )

    #     params = {
    #         "fields": ",".join(MEDIA_FIELDS),
    #         "access_token": self.access_token,
    #     }

    #     response = httpx.get(
    #         url,
    #         params=params,
    #         timeout=30,
    #     )

    #     response.raise_for_status()

    #     return response.json()