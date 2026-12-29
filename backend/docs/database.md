# Database Overview

DzShopi uses **PostgreSQL 16** with **SQLAlchemy 2.0 (async)** via `asyncpg` and manages schema changes through **Alembic**.

## Entity–Relationship Diagram

```mermaid
erDiagram
	users {
		int id PK
		varchar(100) first_name
		varchar(100) last_name
		varchar(254) email UK
		varchar(255) password_hash
		boolean is_active
		boolean is_admin
		timestamptz created_at
		timestamptz updated_at
	}
	categories {
		int id PK
		varchar(100) name
		text description "nullable"
		boolean is_active
		timestamptz created_at
		timestamptz updated_at
	}
	products {
		int id PK
		int category_id FK
		varchar(200) name
		text description "nullable"
		boolean is_active
		timestamptz created_at
		timestamptz updated_at
	}
	product_variants {
		int id PK
		int product_id FK
		varchar(100) sku UK
		numeric price
		int stock_quantity
		jsonb attributes
		boolean is_active
		timestamptz created_at
		timestamptz updated_at
	}
	product_images {
		int id PK
		int product_id FK
		text image_url
		varchar(255) imagekit_file_id UK
		varchar(255) alt_text "nullable"
		int position
		timestamptz created_at
	}
	carts {
		int id PK
		int user_id FK, UK
		timestamptz created_at
		timestamptz updated_at
	}
	cart_items {
		int id PK
		int cart_id FK
		int product_variant_id FK
		int quantity
		timestamptz created_at
		timestamptz updated_at
	}
	orders {
		int id PK
		int user_id FK "nullable"
		varchar(150) first_name
		varchar(150) last_name
		varchar(30) customer_phone
		varchar(100) wilaya
		varchar(200) delivery_desk
		varchar(10) status
		varchar(30) payment_method
		numeric subtotal
		numeric delivery_fee
		numeric total
		timestamptz created_at
		timestamptz updated_at
	}
	order_items {
		int id PK
		int order_id FK
		int product_variant_id FK "nullable"
		varchar(200) product_name
		jsonb variant_attributes
		int quantity
		numeric unit_price
		numeric line_total
	}
	reviews {
		int id PK
		int user_id FK
		int product_id FK
		smallint rating
		text comment "nullable"
		boolean is_active
		timestamptz created_at
		timestamptz updated_at
	}

	users ||--o| carts : owns
	users o|--o{ orders : places
	users ||--o{ reviews : writes
	categories ||--o{ products : categorizes
	products ||--o{ product_variants : has
	products ||--o{ product_images : displays
	products ||--o{ reviews : receives
	carts ||--o{ cart_items : contains
	product_variants ||--o{ cart_items : selected_as
	orders ||--o{ order_items : includes
	product_variants o|--o{ order_items : referenced_by
```

`||` denotes exactly one, `o|` zero or one, and `o{` zero or more. Each `order_items` row references one order; the database schema itself permits orders without items (enforced instead at the service layer). `users.is_admin` has `server_default='false'`. `reviews.is_active` defaults to `True` in the ORM model only.

## Entity Responsibilities

| Table | ORM Model | Responsibility |
|---|---|---|
| `users` | `app/modules/users/models.py` | Registered account identity, Argon2 password hash, `is_active`, `is_admin`, timestamps. |
| `categories` | `app/modules/categories/models.py` | Product classification and `is_active` flag. |
| `products` | `app/modules/products/models.py` | Catalog item identity, category reference, description, `is_active`. |
| `product_variants` | `app/modules/products/models.py` | SKU-specific price (`Numeric(12, 2)`), `stock_quantity`, JSONB `attributes`, `is_active`. |
| `product_images` | `app/modules/products/models.py` | ImageKit URL, unique `imagekit_file_id`, optional `alt_text`, display `position`, `created_at`. |
| `carts` | `app/modules/carts/models.py` | At most one persisted cart per registered user (auto-created on registration). |
| `cart_items` | `app/modules/carts/models.py` | Product variant and quantity entries inside a user's cart. |
| `orders` | `app/modules/orders/models.py` | Customer/delivery snapshot, status enum, payment method, subtotal, delivery fee, and total. |
| `order_items` | `app/modules/orders/models.py` | Historical snapshots (`product_name`, `variant_attributes`, `unit_price`, `line_total`) and optional variant link. |
| `reviews` | `app/modules/reviews/models.py` | One rating (`1..5`) and optional comment per user/product, with `is_active` soft-visibility flag. |

## Relationships and Deletion Policy

| Parent | Child | Foreign key | Nullable? | `ON DELETE` |
|---|---|---|---|---|
| `users` | `carts` | `carts.user_id` | No | `CASCADE` |
| `users` | `orders` | `orders.user_id` | Yes | `SET NULL` |
| `users` | `reviews` | `reviews.user_id` | No | `CASCADE` |
| `categories` | `products` | `products.category_id` | No | `RESTRICT` |
| `products` | `product_variants` | `product_variants.product_id` | No | `RESTRICT` |
| `products` | `product_images` | `product_images.product_id` | No | `CASCADE` |
| `products` | `reviews` | `reviews.product_id` | No | `RESTRICT` |
| `carts` | `cart_items` | `cart_items.cart_id` | No | `CASCADE` |
| `product_variants` | `cart_items` | `cart_items.product_variant_id` | No | `RESTRICT` |
| `orders` | `order_items` | `order_items.order_id` | No | `RESTRICT` |
| `product_variants` | `order_items` | `order_items.product_variant_id` | Yes | `SET NULL` |

## Constraints and Indexes

| Table | Unique constraints / indexes | Check constraints |
|---|---|---|
| `users` | Unique index `ix_users_email` on `email` (case-sensitive) | — |
| `categories` | — | — |
| `products` | Index `ix_products_category_id` on `category_id` | — |
| `product_variants` | Unique `sku`; index `ix_product_variants_product_id` | `ck_variant_price_nonnegative` (`price >= 0`); `ck_variant_stock_nonnegative` (`stock_quantity >= 0`) |
| `product_images` | Unique `imagekit_file_id`; index `ix_product_images_product_position` on `(product_id, position)` | `ck_image_position_nonnegative` (`position >= 0`) |
| `carts` | Unique `user_id` | — |
| `cart_items` | Unique `uq_cart_items_cart_variant` on `(cart_id, product_variant_id)`; index `ix_cart_items_product_variant_id` | `ck_cart_items_quantity_positive` (`quantity > 0`) |
| `orders` | Indexes `ix_orders_user_created` on `(user_id, created_at)` and `ix_orders_status_created` on `(status, created_at)` | `ck_orders_payment_method` (`payment_method = 'cash_on_delivery'`); `ck_orders_amounts_nonnegative`; `ck_orders_total` (`total = subtotal + delivery_fee`); non-native `Enum` check constraint for the 6 `OrderStatus` values |
| `order_items` | Indexes `ix_order_items_order_id`, `ix_order_items_product_variant_id` | `ck_order_items_quantity_positive` (`quantity > 0`); `ck_order_items_amounts_nonnegative`; `ck_order_items_line_total` (`line_total = quantity * unit_price`) |
| `reviews` | Unique `uq_reviews_user_product` on `(user_id, product_id)`; index `ix_reviews_product_id` | `ck_reviews_rating_range` (`rating BETWEEN 1 AND 5`) |

Note: `categories.name` uniqueness is enforced only at the application layer (`CategoryService._get_by_name`), not by a database `UNIQUE` constraint.

## Transaction Boundaries and Locking

- **Engine configuration (`app/core/database.py`)**: `pool_pre_ping=True`, `expire_on_commit=False`, and `echo=settings.debug`.
- **User creation (`UserService.create_user`)**: Inserts `User`, calls `flush()` to obtain `user.id`, inserts the user's `Cart`, and commits both atomically.
- **Checkout (`OrderService.create_order`)**: Locks the registered user's `Cart` (`SELECT ... FOR UPDATE`), locks all referenced `ProductVariant` rows ordered by `ProductVariant.id ASC` (`with_for_update(of=ProductVariant)`) to avoid deadlocks, verifies active status and stock, decrements `stock_quantity`, inserts `Order` + `OrderItem` rows, deletes `CartItem` rows for registered checkout, and commits in one transaction.
- **Order cancellation & status transitions (`OrderService.cancel_order`, `OrderService.update_status`)**: Lock the `Order` row with `FOR UPDATE`, lock referenced variants in ascending ID order when restoring or deducting stock, update `status`, and commit atomically.
- **Cascading activation/deactivation**:
  - `UserService.deactivate` / `activate` updates `users.is_active` and the user's `reviews.is_active` in one transaction.
  - `CategoryService.deactivate` updates `categories.is_active`, its `products.is_active`, and those products' `product_variants.is_active` in one transaction.
  - `ProductService.deactivate_product` updates `products.is_active`, its `product_variants.is_active`, and its `reviews.is_active` in one transaction.

## Migration Workflow (Alembic)

`alembic/env.py` runs migrations asynchronously using `async_engine_from_config` with `NullPool`, reads `settings.database_url`, converts `postgresql://` to `postgresql+asyncpg://` if needed, imports all ORM models, and enables `compare_type=True` and `compare_server_default=True`.

### Existing Migration History

| Revision | Down Revision | Summary |
|---|---|---|
| `2063062caafd` | `None` | Initial schema (including `wishlists`, `wishlist_items`, and `orders.notes`). |
| `d7949a269f2e` | `2063062caafd` | Empty no-op revision named "Drop the wishlist table". |
| `237677d45104` | `d7949a269f2e` | Actually drops `wishlist_items`, `wishlists`, and `orders.notes`. |
| `3173663f9ff8` | `237677d45104` | Adds `users.is_admin` (`BOOLEAN NOT NULL DEFAULT false`). |
| `8a06f453ebdb` | `3173663f9ff8` | Adds `reviews.is_active` (`BOOLEAN NOT NULL` without `server_default`). |

> **Migration caveat:** Because revision `8a06f453ebdb` adds a `NOT NULL` column without a `server_default`, upgrading a database that already contains rows in `reviews` will fail unless populated or altered manually. Upgrading an empty database succeeds.

### Common Commands

Run from `backend/`:

```bash
# Apply all migrations
uv run alembic upgrade head

# View current revision
uv run alembic current

# View migration history
uv run alembic history

# Generate a new migration
uv run alembic revision --autogenerate -m "describe_change"

# Downgrade one revision
uv run alembic downgrade -1
```
