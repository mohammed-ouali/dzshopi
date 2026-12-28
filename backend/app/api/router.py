from fastapi import APIRouter

from app.modules.auth.router import router as auth_router
from app.modules.carts.router import router as carts_router
from app.modules.categories.router import router as categories_router
from app.modules.orders.router import router as orders_router
from app.modules.products.router import router as products_router
from app.modules.reviews.router import router as reviews_router
from app.modules.users.router import router as users_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(carts_router)
api_router.include_router(categories_router)
api_router.include_router(orders_router)
api_router.include_router(products_router)
api_router.include_router(reviews_router)
api_router.include_router(users_router)
