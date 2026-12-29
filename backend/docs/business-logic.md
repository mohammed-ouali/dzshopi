# Business Logic

This document summarizes the implemented domain workflows, validation rules, and side effects across the DzShopi backend modules.

## Shopping Cart (`CartService`)

- Each registered user receives an empty `Cart` automatically during registration (`UserService.create_user`).
- Guests do not have server-side persisted carts.
- `add_item`:
  - Verifies the target `ProductVariant` exists, `variant.is_active` is `True`, and `variant.product.is_active` is `True` (returns `404` otherwise).
  - If the variant is already in the cart, increments `quantity` instead of creating a duplicate row.
  - Note: `CartService` does **not** check `category.is_active` or `stock_quantity`; both are enforced at checkout time.
- `update_item`: Verifies ownership (by scoping to the user's `cart_id`), verifies the variant and parent product are still active, and replaces `quantity` (`> 0`).
- `remove_item` / `clear_cart`: Deletes one or all `CartItem` rows for the authenticated user's cart.

## Checkout (`OrderService.create_order`)

Both guest and registered checkout use `POST /api/orders` (rate-limited at `10/60s` per IP):

| Aspect | Registered User | Guest |
|---|---|---|
| Customer name | Taken from `user.first_name` / `user.last_name` | Required in request body (`first_name`, `last_name`; `422` if missing) |
| Order items | Read from user's persisted `Cart` (locked with `FOR UPDATE`); ignores `payload.items` | Required in `payload.items` (`422` if empty) |
| Post-checkout cart | All `CartItem` rows deleted in the same transaction | N/A |
| `orders.user_id` | Set to `user.id` | `NULL` |

### Transaction Steps

1. Aggregate quantities per `product_variant_id` (handles duplicate variant IDs in guest payloads).
2. Lock all referenced `ProductVariant` rows ordered by `ProductVariant.id ASC` using `SELECT ... FOR UPDATE OF product_variants` to prevent deadlocks and overselling under concurrency.
3. For each variant, require `variant.is_active`, `variant.product.is_active`, and `variant.product.category.is_active` (`404` otherwise).
4. Verify `variant.stock_quantity >= quantity` (`409 StockInsufficientException` otherwise).
5. Decrement `variant.stock_quantity`.
6. Create `OrderItem` snapshot rows capturing `product_name`, `variant_attributes`, `quantity`, `unit_price`, and `line_total = unit_price * quantity`.
7. Set `payment_method = "cash_on_delivery"`, `status = OrderStatus.PENDING`, and fixed `delivery_fee = Decimal("500.00")`.
8. Set `total = subtotal + delivery_fee`.
9. Commit atomically (or roll back on any failure).

### Phone Validation (`OrderCreate.customer_phone`)

- Pydantic enforces `min_length=10, max_length=10` **before** the field validator runs.
- `validate_dz_phone` strips whitespace/hyphens and validates `^0[2567]\d{8}$` (10 digits starting with `02`, `05`, `06`, or `07`).

## Order Lifecycle and Inventory

`OrderStatus` (`app/shared/enums.py`) defines six values:

- `PENDING` (initial status on checkout)
- `CONFIRMED`
- `PROCESSING`
- `SHIPPED`
- `DELIVERED`
- `CANCELLED`

### Cancellation (`POST /api/orders/{order_id}/cancel`)

- **Guests** (`actor is None`): Always rejected with `403 OrderCancellationNotAllowedException`.
- **Non-owner users**: Rejected with `404 OrderNotFoundException` (avoids disclosing order existence).
- **Already `CANCELLED`**: Idempotent; returns the order without restoring stock a second time.
- **Regular users**: May cancel only when `status == PENDING` (`409 InvalidOrderStatusTransitionException` otherwise).
- **Admins**: May cancel an order in any non-`CANCELLED` status.
- Restores `stock_quantity` for all `order_items` whose `product_variant_id` is not `NULL`, locking variants in ascending ID order.

### Admin Status Transitions (`OrderService.update_status`)

Admin endpoints (`/confirm`, `/process`, `/ship`, `/deliver`, `/pend`) call `update_status(order_id, target_status)`:

- **No finite state machine restriction**: Any `OrderStatus` can transition to any other `OrderStatus`.
- Transitioning **to `CANCELLED`** restores variant stock (for items with non-null `product_variant_id`).
- Transitioning **from `CANCELLED`** to any other status re-deducts variant stock (requiring variants to still exist, be active along with product & category, and have sufficient stock).
- Setting the same status is an idempotent no-op.

## Catalog Activation Cascades

| Action | Database Side Effects | Cache Invalidation |
|---|---|---|
| `CategoryService.deactivate` | Sets `category.is_active=False`, all its `products.is_active=False`, and their `product_variants.is_active=False`. | `categories:*` and `product_cards:*` |
| `CategoryService.activate` | Sets `category.is_active=True` only (does **not** reactivate products or variants). | `categories:*` and `product_cards:*` |
| `ProductService.deactivate_product` | Sets `product.is_active=False`, its `product_variants.is_active=False`, and its `reviews.is_active=False`. | `product_cards:*` |
| `ProductService.activate_product` | Requires parent category to be active; sets `product.is_active=True` and its `reviews.is_active=True` (does **not** reactivate variants). | `product_cards:*` |
| `ProductService.create_variant` / `activate_variant` | Rejects active variant creation/activation when parent product is inactive (`409 ProductInactiveException`). | `product_cards:*` |

## Product Image Upload and Deletion

Implemented in `ProductService.upload_image` and `ProductService.delete_image` using `ImageKitStorage` (`app/core/storage.py`):

- **Size limit**: `MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024` (5 MiB). Router reads `MAX_IMAGE_SIZE_BYTES + 1` bytes so oversized files are rejected with `413` without buffering unbounded uploads.
- **Format validation**: Magic-byte inspection (`_is_supported_image_content`) allows JPEG (`\xff\xd8\xff`), PNG (`\x89PNG\r\n\x1a\n`), GIF (`GIF87a`/`GIF89a`), and WebP (`RIFF....WEBP`). Rejects empty or unsupported files with `400`.
- **Upload ordering & compensation**:
  1. Upload to ImageKit folder `/products` off the event loop (`asyncio.to_thread`).
  2. Insert `ProductImage` row and commit.
  3. On DB failure, roll back and attempt compensating deletion of the uploaded ImageKit file (logging any cleanup failure).
- **Delete ordering**: Delete DB row and invalidate `product_cards:*` first; then delete the file from ImageKit as a best-effort call (storage deletion failures are logged and do not fail the HTTP response).

## Reviews (`ReviewService`)

- **Creation (`POST /api/reviews`)**:
  - Product must exist (`404`) and be active (`409 ProductInactiveException`).
  - User must have at least one `OrderItem` joined to `Order` (`Order.user_id == user_id`) and `ProductVariant` (`ProductVariant.product_id == product_id`). Note: Order status is **not** filtered — even a `PENDING` or `CANCELLED` order currently satisfies the check, and deleted variants (`order_items.product_variant_id IS NULL`) will not match.
  - One review per `(user_id, product_id)` (`409 ReviewAlreadyExistsException`, also backed by `uq_reviews_user_product`).
- **Update (`PATCH /api/reviews/{review_id}`)**: Strictly owner-only (`403` for other users **including admins**) and requires the review to be active (`404` if inactive).
- **Deactivate (`POST /api/reviews/{review_id}/deactivate`)**: Allowed for the review owner or an admin. Sets `is_active=False` (idempotent).
- **Activate (`POST /api/reviews/{review_id}/activate`)**: Admin only; requires both `review.user.is_active` and `review.product.is_active` (`404` otherwise).

## User Deactivation Cascade (`UserService`)

- `deactivate` sets `users.is_active=False` and all of that user's `reviews.is_active=False` in the same transaction.
- `activate` sets `users.is_active=True` and all of that user's `reviews.is_active=True` in the same transaction (regardless of whether a review had previously been deactivated individually or because its product was inactive).
