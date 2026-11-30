from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.instagram.schemas import (
    InstagramProfileResponse,
    InstagramSyncResponse,
)
from app.instagram.service import InstagramService
from app.instagram.client import InstagramClient

router = APIRouter(
    prefix="/instagram",
    tags=["Instagram"],
)


instagram_service = InstagramService()


@router.get(
    "/profile",
    response_model=InstagramProfileResponse,
    summary="Get Instagram profile",
)
def get_instagram_profile():
    return instagram_service.get_profile()


@router.post(
    "/sync",
    response_model=InstagramSyncResponse,
    summary="Sync Instagram profile to database",
)
def sync_instagram_profile(
    db: Session = Depends(get_db),
):
    return instagram_service.sync_profile(db)

@router.get(
    "/media",
    summary="Get Instagram media",
)
def get_media():
    return instagram_service.get_media()

@router.get(
    "/collaborative-media",
    summary="Get Instagram collaborative media",
)
def get_collaborative_media():
    return instagram_service.get_collaborative_media()

@router.get(
    "/media/{media_id}",
    summary="Get Instagram media details",
)
def get_media_details(media_id: str):
    return instagram_service.client.get_media_details(media_id)