from fastapi import APIRouter

from app.api.auth import router as auth_router
from app.api.dashboard import router as dashboard_router
from app.api.feed import router as feed_router
from app.api.products import router as products_router
from app.api.reviews import router as reviews_router
from app.api.requests import router as requests_router
from app.api.shop_requests import router as shop_requests_router
from app.api.shops import router as shops_router
from app.api.tags import router as tags_router
from app.api.transactions import router as transactions_router
from app.api.users import router as users_router
from app.api.webhooks import router as webhooks_router


api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(dashboard_router)
api_router.include_router(feed_router)
api_router.include_router(products_router)
api_router.include_router(reviews_router)
api_router.include_router(requests_router)
api_router.include_router(shop_requests_router)
api_router.include_router(shops_router)
api_router.include_router(tags_router)
api_router.include_router(transactions_router)
api_router.include_router(users_router)
api_router.include_router(webhooks_router)
