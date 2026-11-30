from pydantic import BaseModel


class InstagramProfileResponse(BaseModel):
    username: str
    followers_count: int
    follows_count: int
    media_count: int


class InstagramSyncResponse(BaseModel):
    id: int
    instagram_account_id: str
    username: str