import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";
import {
  ShoppingBag,
  Trash2,
  Plus,
  Minus,
  ArrowRight,
  ArrowLeft,
  Tag,
  Truck,
  ShieldCheck,
  ShoppingCart,
} from "lucide-react";

import {
  removeFromCart,
  increaseQuantity,
  decreaseQuantity,
  clearCart,
  selectCartItems,
  selectCartCount,
  selectCartTotal,
  selectShippingCost,
} from "../src/redux/slace/Cart";
import { selectCategory } from "../src/redux/slace/Product";
import { showToast } from "../src/utils/toast";

const formatPrice = (price) =>
  `${Number(price || 0).toLocaleString("en-US")} DA`;

const getImage = (item) => {
  if (item?.image) return item.image;

  if (typeof item?.images === "string") {
    return item.images;
  }

  if (Array.isArray(item?.images)) {
    const firstImage = item.images[0];

    if (typeof firstImage === "string") {
      return firstImage;
    }

    return firstImage?.image_url || firstImage?.url || firstImage?.secure_url || "";
  }

  return "";
};

const getMaxStock = (item) => {
  const stockValue =
    item?.stock_quantity ?? item?.stock ?? item?.countInStock ?? item?.quantityInStock;

  const hasStockLimit =
    stockValue !== undefined &&
    stockValue !== null &&
    Number.isFinite(Number(stockValue));

  return hasStockLimit ? Math.max(0, Number(stockValue)) : Infinity;
};

function Cart() {
  const navigate = useNavigate();
  const dispatch = useDispatch();

  // Redux data
  const cart = useSelector(selectCartItems);
  const cartCount = useSelector(selectCartCount);
  const subtotal = useSelector(selectCartTotal);
  const delivery = useSelector(selectShippingCost);

  // Local state for promo code input only
  const [promoCode, setPromoCode] = useState("");
  const [promoApplied, setPromoApplied] = useState(false);
  const [promoMessage, setPromoMessage] = useState("");

  const discount =
    promoApplied && cart.length > 0 ? Math.round(subtotal * 0.1) : 0;

  const total = subtotal + delivery - discount;

  // Increase quantity
  const handleIncrease = (cartItemId) => {
    dispatch(increaseQuantity(cartItemId));
  };

  // Decrease quantity
  const handleDecrease = (cartItemId) => {
    dispatch(decreaseQuantity(cartItemId));
  };

  // Remove product
  const handleRemove = (item) => {
    dispatch(removeFromCart(item.cartItemId));
    setPromoApplied(false);
    setPromoMessage("");
    showToast(`${item.name || item.title || "Product"} removed from cart.`, "info");
  };

  // Clear cart
  const handleClearCart = () => {
    dispatch(clearCart());
    setPromoCode("");
    setPromoApplied(false);
    setPromoMessage("");
    showToast("Cart cleared.", "info");
  };

  // Apply promo code
  const applyPromo = () => {
    if (!cart.length) return;

    if (promoCode.trim().toUpperCase() === "DZSHOPI10") {
      setPromoApplied(true);
      setPromoMessage("Promo code applied successfully!");
    } else {
      setPromoApplied(false);
      setPromoMessage("Invalid promo code. Please try again.");
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 px-4 py-8 sm:px-6 lg:px-10">
      <div className="mx-auto max-w-7xl">
        {/* Page Header */}
        <div className="mb-8 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <div className="mb-2 flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-emerald-50 text-[#00A86B]">
                <ShoppingCart size={25} />
              </div>
              <h1 className="text-3xl font-bold text-[#0B2E26]">
                Shopping Cart
              </h1>
            </div>

            <p className="text-sm text-gray-500">
              You have {cartCount} {cartCount === 1 ? "item" : "items"} in your
              cart.
            </p>
          </div>

          <Link
            to="/products"
            className="flex cursor-pointer items-center gap-2 text-sm font-semibold text-[#00A86B] transition hover:text-[#0B2E26]"
          >
            <ArrowLeft size={17} />
            Continue Shopping
          </Link>
        </div>

        {cart.length > 0 ? (
          <div className="grid grid-cols-1 items-start gap-8 lg:grid-cols-3">
            {/* Cart Products */}
            <div className="space-y-4 lg:col-span-2">
              <div className="hidden grid-cols-12 rounded-xl bg-[#0B2E26] px-6 py-4 text-xs font-semibold uppercase tracking-wider text-white sm:grid">
                <div className="col-span-6">Product</div>
                <div className="col-span-2 text-center">Price</div>
                <div className="col-span-2 text-center">Quantity</div>
                <div className="col-span-2 text-right">Total</div>
              </div>

              {cart.map((item) => {
                const image = getImage(item);
                const name = item.name || item.title || "Product";
                const category =
                  typeof item.category === "object"
                    ? item.category?.name || ""
                    : item.category || "";
                const productId = item.productId ?? item._id ?? item.id;
                const productUrl =
                  productId !== undefined &&
                  productId !== null &&
                  String(productId).trim() !== ""
                    ? `/product/${encodeURIComponent(String(productId).trim())}`
                    : null;
                const color = item.selectedColor || item.color;
                const size = item.selectedSize || item.size;
                const option = item.selectedOption || item.option;
                const maxStock = getMaxStock(item);
                const itemTotal =
                  Number(item.price || 0) * Number(item.quantity || 0);

                return (
                  <div
                    key={item.cartItemId}
                    className="rounded-2xl border border-gray-100 bg-white p-4 shadow-sm transition hover:shadow-md sm:p-5"
                  >
                    <div className="grid grid-cols-1 gap-4 sm:grid-cols-12 sm:items-center">
                      {/* Product Info */}
                      <div className="flex gap-4 sm:col-span-6">
                        {productUrl ? (
                          <Link
                            to={productUrl}
                            className="flex h-24 w-24 shrink-0 cursor-pointer items-center justify-center overflow-hidden rounded-xl bg-gray-50 sm:h-28 sm:w-28"
                          >
                            {image ? (
                              <img
                                src={image}
                                alt={name}
                                className="h-full w-full object-contain mix-blend-multiply"
                              />
                            ) : (
                              <ShoppingBag
                                size={35}
                                className="text-gray-300"
                              />
                            )}
                          </Link>
                        ) : (
                          <div className="flex h-24 w-24 shrink-0 items-center justify-center overflow-hidden rounded-xl bg-gray-50 sm:h-28 sm:w-28">
                            {image ? (
                              <img
                                src={image}
                                alt={name}
                                className="h-full w-full object-contain mix-blend-multiply"
                              />
                            ) : (
                              <ShoppingBag
                                size={35}
                                className="text-gray-300"
                              />
                            )}
                          </div>
                        )}

                        <div className="flex min-w-0 flex-1 flex-col justify-center">
                          {category && (
                            <Link
                              to="/products"
                              state={{ selectedCategory: { id: item.category_id, name: category } }}
                              onClick={() => dispatch(selectCategory(category))}
                              className="mb-1 inline-block w-fit cursor-pointer text-xs font-medium text-[#00A86B] transition hover:underline"
                            >
                              {category}
                            </Link>
                          )}

                          {productUrl ? (
                            <Link to={productUrl} className="cursor-pointer">
                              <h3 className="line-clamp-2 font-bold text-[#0B2E26] transition hover:text-[#00A86B]">
                                {name}
                              </h3>
                            </Link>
                          ) : (
                            <h3 className="line-clamp-2 font-bold text-[#0B2E26]">
                              {name}
                            </h3>
                          )}

                          {color && (
                            <p className="mt-1 text-xs text-gray-500">
                              Color: {color}
                            </p>
                          )}

                          {size && (
                            <p className="mt-1 text-xs text-gray-500">
                              Size: {size}
                            </p>
                          )}

                          {option && (
                            <p className="mt-1 text-xs text-gray-500">
                              Option: {option}
                            </p>
                          )}

                          <div className="mt-3 flex items-center gap-2">
                            <span className="text-sm font-bold text-[#0B2E26] sm:hidden">
                              {formatPrice(item.price)}
                            </span>

                            <button
                              type="button"
                              onClick={() => handleRemove(item)}
                              className="flex cursor-pointer items-center gap-1 text-xs font-medium text-red-500 transition hover:text-red-700"
                            >
                              <Trash2 size={14} />
                              Remove
                            </button>
                          </div>
                        </div>
                      </div>

                      {/* Price */}
                      <div className="hidden text-center sm:col-span-2 sm:block">
                        <p className="text-sm font-semibold text-gray-700">
                          {formatPrice(item.price)}
                        </p>
                        {(item.oldPrice || item.originalPrice) && (
                          <p className="mt-1 text-xs text-gray-400 line-through">
                            {formatPrice(item.oldPrice || item.originalPrice)}
                          </p>
                        )}
                      </div>

                      {/* Quantity */}
                      <div className="flex items-center justify-between sm:col-span-2 sm:justify-center">
                        <span className="text-xs text-gray-500 sm:hidden">
                          Quantity
                        </span>

                        <div className="flex items-center rounded-lg border border-gray-200">
                          <button
                            type="button"
                            onClick={() => handleDecrease(item.cartItemId)}
                            disabled={item.quantity <= 1}
                            aria-label={`Decrease quantity of ${name}`}
                            className="cursor-pointer p-2 text-gray-500 transition hover:bg-emerald-50 hover:text-[#00A86B] disabled:cursor-not-allowed disabled:opacity-40"
                          >
                            <Minus size={14} />
                          </button>

                          <span className="min-w-8 text-center text-sm font-bold text-[#0B2E26]">
                            {item.quantity}
                          </span>

                          <button
                            type="button"
                            onClick={() => handleIncrease(item.cartItemId)}
                            disabled={item.quantity >= maxStock}
                            aria-label={`Increase quantity of ${name}`}
                            className="cursor-pointer p-2 text-gray-500 transition hover:bg-emerald-50 hover:text-[#00A86B] disabled:cursor-not-allowed disabled:opacity-40"
                          >
                            <Plus size={14} />
                          </button>
                        </div>
                      </div>

                      {/* Total */}
                      <div className="flex items-center justify-between border-t border-gray-100 pt-3 sm:col-span-2 sm:block sm:border-0 sm:pt-0 sm:text-right">
                        <span className="text-xs text-gray-500 sm:hidden">
                          Total
                        </span>

                        <span className="text-sm font-bold text-[#0B2E26]">
                          {formatPrice(itemTotal)}
                        </span>
                      </div>
                    </div>
                  </div>
                );
              })}

              {/* Clear Cart */}
              <div className="flex justify-end pt-2">
                <button
                  type="button"
                  onClick={handleClearCart}
                  className="flex cursor-pointer items-center gap-2 text-sm font-semibold text-red-500 transition hover:text-red-700"
                >
                  <Trash2 size={16} />
                  Clear Cart
                </button>
              </div>

              {/* Benefits */}
              <div className="grid grid-cols-1 gap-3 pt-2 sm:grid-cols-2">
                <div className="flex items-center gap-3 rounded-xl border border-gray-100 bg-white p-4">
                  <Truck className="text-[#00A86B]" size={23} />
                  <div>
                    <p className="text-sm font-semibold text-[#0B2E26]">
                      Fast Delivery
                    </p>
                    <p className="text-xs text-gray-500">Across Algeria</p>
                  </div>
                </div>

                <div className="flex items-center gap-3 rounded-xl border border-gray-100 bg-white p-4">
                  <ShieldCheck className="text-[#00A86B]" size={23} />
                  <div>
                    <p className="text-sm font-semibold text-[#0B2E26]">
                      Secure Payment
                    </p>
                    <p className="text-xs text-gray-500">Safe & Protected</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Order Summary */}
            <div className="lg:sticky lg:top-6">
              <div className="overflow-hidden rounded-2xl border border-gray-100 bg-white shadow-sm">
                <div className="bg-[#0B2E26] px-6 py-5 text-white">
                  <h2 className="text-lg font-bold">Order Summary</h2>
                  <p className="mt-1 text-xs text-white/60">
                    Review your order details
                  </p>
                </div>

                <div className="space-y-5 p-6">
                  {/* Promo Code */}
                  <div>
                    <label className="mb-2 block text-sm font-semibold text-gray-700">
                      Promo Code
                    </label>

                    <div className="flex gap-2">
                      <div className="flex min-w-0 flex-1 items-center gap-2 rounded-xl border border-gray-200 px-3 focus-within:border-[#00A86B]">
                        <Tag size={17} className="shrink-0 text-gray-400" />

                        <input
                          type="text"
                          value={promoCode}
                          onChange={(e) => {
                            setPromoCode(e.target.value);
                            setPromoApplied(false);
                            setPromoMessage("");
                          }}
                          placeholder="Enter code"
                          className="w-full min-w-0 py-3 text-sm outline-none"
                        />
                      </div>

                      <button
                        type="button"
                        onClick={applyPromo}
                        className="cursor-pointer rounded-xl bg-emerald-50 px-4 text-sm font-bold text-[#00A86B] transition hover:bg-[#00A86B] hover:text-white"
                      >
                        Apply
                      </button>
                    </div>

                    {promoMessage && (
                      <p
                        className={`mt-2 text-xs ${
                          promoApplied ? "text-green-600" : "text-red-500"
                        }`}
                      >
                        {promoMessage}
                      </p>
                    )}

                    <p className="mt-2 text-xs text-gray-400">
                      Try DZSHOPI10 for 10% off.
                    </p>
                  </div>

                  <div className="border-t border-gray-100" />

                  {/* Prices */}
                  <div className="space-y-3">
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-500">Subtotal</span>
                      <span className="font-semibold text-gray-800">
                        {formatPrice(subtotal)}
                      </span>
                    </div>

                    <div className="flex justify-between text-sm">
                      <span className="text-gray-500">Delivery</span>
                      <span className="font-semibold text-gray-800">
                        {formatPrice(delivery)}
                      </span>
                    </div>

                    {discount > 0 && (
                      <div className="flex justify-between text-sm">
                        <span className="text-green-600">Discount</span>
                        <span className="font-semibold text-green-600">
                          -{formatPrice(discount)}
                        </span>
                      </div>
                    )}
                  </div>

                  <div className="border-t border-dashed border-gray-200" />

                  {/* Grand Total */}
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-[#0B2E26]">Total</span>

                    <span className="text-2xl font-extrabold text-[#00A86B]">
                      {formatPrice(total)}
                    </span>
                  </div>

                  {/* Checkout */}
                  <button
                    type="button"
                    onClick={() => navigate("/checkout")}
                    className="flex w-full cursor-pointer items-center justify-center gap-2 rounded-xl bg-[#00A86B] py-4 text-sm font-bold text-white shadow-lg shadow-emerald-100 transition hover:bg-[#0B2E26] active:scale-[0.98]"
                  >
                    Proceed to Checkout
                    <ArrowRight size={18} />
                  </button>

                  <p className="text-center text-xs text-gray-400">
                    Secure checkout · Fast delivery
                  </p>

                  <Link
                    to="/products"
                    className="flex cursor-pointer items-center justify-center gap-2 text-sm font-semibold text-gray-500 transition hover:text-[#00A86B]"
                  >
                    <ArrowLeft size={15} />
                    Continue Shopping
                  </Link>
                </div>
              </div>
            </div>
          </div>
        ) : (
          /* Empty Cart */
          <div className="rounded-2xl border border-gray-100 bg-white px-5 py-16 text-center shadow-sm">
            <div className="mx-auto mb-6 flex h-24 w-24 items-center justify-center rounded-full bg-emerald-50 text-[#00A86B]">
              <ShoppingBag size={45} />
            </div>

            <h2 className="text-2xl font-bold text-[#0B2E26]">
              Your Cart is Empty
            </h2>

            <p className="mx-auto mt-3 max-w-sm text-sm leading-6 text-gray-500">
              Looks like you haven&apos;t added anything to your cart yet.
              Discover our products and find something you love!
            </p>

            <Link
              to="/"
              className="mx-auto mt-7 inline-flex cursor-pointer items-center gap-2 rounded-xl bg-[#00A86B] px-7 py-3.5 text-sm font-bold text-white transition hover:bg-[#0B2E26]"
            >
              Continue Shopping
              <ArrowRight size={18} />
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}

export default Cart;
