from fastapi import APIRouter, Depends, Path, Query, status

from app.core.exception_handlers import ProblemDetails
from app.core.rate_limiter import create_rate_limiter
from app.modules.auth.dependencies import (
    get_admin,
    get_current_user,
    get_optional_user,
)
from app.modules.orders.dependencies import get_order_service
from app.modules.orders.schemas import (
    OrderCreate,
    OrderDetailResponse,
    OrderResponse,
)
from app.modules.orders.service import OrderService
from app.modules.users.models import User
from app.shared.enums import OrderStatus
from app.shared.pagination import PaginatedResponse

router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
)


create_order_limiter = create_rate_limiter(
    limit=10,
    window=60,
    identifier="create_order",
)

# Orders


@router.get(
    "",
    summary="List orders",
    description=(
        "Retrieve a paginated list of all orders with optional filtering and sorting (admin only)."
    ),
    response_model=PaginatedResponse[OrderResponse],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def get_orders(
    page: int = Query(
        default=1,
        ge=1,
        description="Page number, starting from 1.",
    ),
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
        description="Number of orders to return per page.",
    ),
    user_id: int | None = Query(
        default=None,
        description="Return only orders belonging to this user.",
    ),
    order_status: OrderStatus | None = Query(
        default=None,
        alias="status",
        description="Return only orders with this status.",
    ),
    sort_by: str | None = Query(
        default="created_at",
        description="Order field used to sort the results.",
    ),
    order: str = Query(
        default="desc",
        description="Sort direction for the results.",
    ),
    _admin: User = Depends(get_admin),
    service: OrderService = Depends(get_order_service),
):
    items, total = await service.get_all_orders(
        page=page,
        limit=limit,
        user_id=user_id,
        status=order_status,
        sort_by=sort_by,
        order=order,
    )
    return PaginatedResponse[OrderResponse](
        items=items,
        total=total,
        page=page,
        limit=limit,
    )


@router.get(
    "/me",
    summary="List current user orders",
    description="Retrieve a paginated list of the authenticated user's own orders.",
    response_model=PaginatedResponse[OrderResponse],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def get_my_orders(
    page: int = Query(
        default=1,
        ge=1,
        description="Page number, starting from 1.",
    ),
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
        description="Number of orders to return per page.",
    ),
    order_status: OrderStatus | None = Query(
        default=None,
        alias="status",
        description="Return only orders with this status.",
    ),
    sort_by: str | None = Query(
        default="created_at",
        description="Order field used to sort the results.",
    ),
    order: str = Query(
        default="desc",
        description="Sort direction for the results.",
    ),
    current_user: User = Depends(get_current_user),
    service: OrderService = Depends(get_order_service),
):
    items, total = await service.get_user_orders(
        user_id=current_user.id,
        actor=current_user,
        page=page,
        limit=limit,
        status=order_status,
        sort_by=sort_by,
        order=order,
    )
    return PaginatedResponse[OrderResponse](
        items=items,
        total=total,
        page=page,
        limit=limit,
    )


@router.get(
    "/user/{user_id}",
    summary="List user orders",
    description=("Retrieve a paginated list of orders belonging to a specific user (admin only)."),
    response_model=PaginatedResponse[OrderResponse],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
    },
)
async def get_user_orders(
    user_id: int = Path(
        description="ID of the user whose orders to retrieve.",
    ),
    page: int = Query(
        default=1,
        ge=1,
        description="Page number, starting from 1.",
    ),
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
        description="Number of orders to return per page.",
    ),
    order_status: OrderStatus | None = Query(
        default=None,
        alias="status",
        description="Return only orders with this status.",
    ),
    sort_by: str | None = Query(
        default="created_at",
        description="Order field used to sort the results.",
    ),
    order: str = Query(
        default="desc",
        description="Sort direction for the results.",
    ),
    admin: User = Depends(get_admin),
    service: OrderService = Depends(get_order_service),
):
    items, total = await service.get_user_orders(
        user_id=user_id,
        actor=admin,
        page=page,
        limit=limit,
        status=order_status,
        sort_by=sort_by,
        order=order,
    )
    return PaginatedResponse[OrderResponse](
        items=items,
        total=total,
        page=page,
        limit=limit,
    )


@router.get(
    "/{order_id}",
    summary="Get order",
    description="Retrieve an order by ID, including its items (registered users only).",
    response_model=OrderDetailResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
    },
)
async def get_order(
    order_id: int = Path(
        description="ID of the order to retrieve.",
    ),
    current_user: User = Depends(get_current_user),
    service: OrderService = Depends(get_order_service),
):
    return await service.get_order_by_id(
        order_id,
        include_items=True,
        actor=current_user,
    )


@router.post(
    "",
    summary="Create order",
    description="Create a new order. Available to both guests and registered users.",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(create_order_limiter)],
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ProblemDetails},
        status.HTTP_429_TOO_MANY_REQUESTS: {"model": ProblemDetails},
    },
)
async def create_order(
    payload: OrderCreate,
    current_user: User | None = Depends(get_optional_user),
    service: OrderService = Depends(get_order_service),
):
    return await service.create_order(
        payload,
        user=current_user,
    )


# Order Status


@router.post(
    "/{order_id}/cancel",
    summary="Cancel order",
    description=(
        "Transition a PENDING order's status to CANCELLED. "
        "Registered users can cancel only their own pending orders; "
        "guests must contact support by phone."
    ),
    response_model=OrderResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
    },
)
async def cancel_order(
    order_id: int = Path(
        description="ID of the order to cancel.",
    ),
    current_user: User | None = Depends(get_optional_user),
    service: OrderService = Depends(get_order_service),
):
    return await service.cancel_order(order_id, actor=current_user)


@router.post(
    "/{order_id}/confirm",
    summary="Confirm order",
    description="Transition an order's status to CONFIRMED (admin only).",
    response_model=OrderResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
    },
)
async def confirm_order(
    order_id: int = Path(
        description="ID of the order to confirm.",
    ),
    _admin: User = Depends(get_admin),
    service: OrderService = Depends(get_order_service),
):
    return await service.update_status(order_id, OrderStatus.CONFIRMED)


@router.post(
    "/{order_id}/deliver",
    summary="Deliver order",
    description="Transition an order's status to DELIVERED (admin only).",
    response_model=OrderResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
    },
)
async def deliver_order(
    order_id: int = Path(
        description="ID of the order to mark as delivered.",
    ),
    _admin: User = Depends(get_admin),
    service: OrderService = Depends(get_order_service),
):
    return await service.update_status(order_id, OrderStatus.DELIVERED)


@router.post(
    "/{order_id}/process",
    summary="Process order",
    description="Transition an order's status to PROCESSING (admin only).",
    response_model=OrderResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
    },
)
async def process_order(
    order_id: int = Path(
        description="ID of the order to mark as processing.",
    ),
    _admin: User = Depends(get_admin),
    service: OrderService = Depends(get_order_service),
):
    return await service.update_status(order_id, OrderStatus.PROCESSING)


@router.post(
    "/{order_id}/ship",
    summary="Ship order",
    description="Transition an order's status to SHIPPED (admin only).",
    response_model=OrderResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
    },
)
async def ship_order(
    order_id: int = Path(
        description="ID of the order to mark as shipped.",
    ),
    _admin: User = Depends(get_admin),
    service: OrderService = Depends(get_order_service),
):
    return await service.update_status(order_id, OrderStatus.SHIPPED)


@router.post(
    "/{order_id}/pend",
    summary="Pend order",
    description="Transition an order's status to PENDING (admin only).",
    response_model=OrderResponse,
    responses={
        status.HTTP_401_UNAUTHORIZED: {"model": ProblemDetails},
        status.HTTP_403_FORBIDDEN: {"model": ProblemDetails},
        status.HTTP_404_NOT_FOUND: {"model": ProblemDetails},
        status.HTTP_409_CONFLICT: {"model": ProblemDetails},
    },
)
async def pend_order(
    order_id: int = Path(
        description="ID of the order to set as pending.",
    ),
    _admin: User = Depends(get_admin),
    service: OrderService = Depends(get_order_service),
):
    return await service.update_status(order_id, OrderStatus.PENDING)
