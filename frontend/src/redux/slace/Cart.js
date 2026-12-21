import { createSlice } from "@reduxjs/toolkit";

export const SHIPPING_COST = 500;

// Get product ID whether it comes from MongoDB or local data
const getProductId = (product) =>
  String(product?.productId ?? product?.id ?? product?._id ?? "").trim();

const normalizeOption = (value) =>
  value === undefined || value === null ? "" : String(value).trim();

const createCartItemId = (product) => {
  const productId = getProductId(product);
  const color = normalizeOption(product?.selectedColor ?? product?.color);
  const size = normalizeOption(product?.selectedSize ?? product?.size);
  const option = normalizeOption(product?.selectedOption ?? product?.option);

  if (product?.variantId != null) return `${productId}_${product.variantId}`;

  return option
    ? `${productId}_${color}_${size}_${option}`
    : `${productId}_${color}_${size}`;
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

const initialState = {
  CartItems: [],
};

// Add a real product object to the cart
const CartSlice = createSlice({
  name: "Cart",

  initialState,

  reducers: {
    addToCart: (state, action) => {
      const product = action.payload;

      if (!product) return;

      const productId = getProductId(product);

      if (!productId) {
        console.error("Cannot add product without an id:", product);
        return;
      }

      const maxStock = getMaxStock(product);
      if (maxStock <= 0) return;

      const cartItemId = createCartItemId(product);

      const existingItem = state.CartItems.find(
        (item) => item.cartItemId === cartItemId
      );

      const requestedQuantity = Math.max(
        1,
        Math.floor(Number(product.cartQuantity ?? 1)) || 1
      );

      if (existingItem) {
        existingItem.quantity = Math.min(
          existingItem.quantity + requestedQuantity,
          getMaxStock(existingItem)
        );
      } else {
        state.CartItems.push({
          ...product,
          cartItemId,
          productId,
          quantity: Math.min(requestedQuantity, maxStock),
        });
      }
    },

    removeFromCart: (state, action) => {
      state.CartItems = state.CartItems.filter(
        (item) => item.cartItemId !== action.payload
      );
    },

    increaseQuantity: (state, action) => {
      const item = state.CartItems.find(
        (item) => item.cartItemId === action.payload
      );

      if (!item) return;

      const maxStock = getMaxStock(item);

      if (item.quantity < maxStock) {
        item.quantity += 1;
      }
    },

    decreaseQuantity: (state, action) => {
      const item = state.CartItems.find(
        (item) => item.cartItemId === action.payload
      );

      if (!item) return;

      if (item.quantity > 1) {
        item.quantity -= 1;
      }
    },

    updateQuantity: (state, action) => {
      const { cartItemId, quantity } = action.payload || {};
      const item = state.CartItems.find(
        (entry) => entry.cartItemId === cartItemId
      );

      if (!item) return;

      const parsedQuantity = Math.floor(Number(quantity));
      if (!Number.isFinite(parsedQuantity)) return;

      if (parsedQuantity <= 0) {
        state.CartItems = state.CartItems.filter(
          (entry) => entry.cartItemId !== cartItemId
        );
        return;
      }

      const maxStock = getMaxStock(item);
      item.quantity = Math.min(parsedQuantity, maxStock);
    },

    clearCart: (state) => {
      state.CartItems = [];
    },
  },
});

export const {
  addToCart,
  removeFromCart,
  increaseQuantity,
  decreaseQuantity,
  updateQuantity,
  clearCart,
} = CartSlice.actions;

// Selectors
export const selectCartItems = (state) => state.Cart?.CartItems ?? [];

export const selectCartCount = (state) =>
  selectCartItems(state).reduce(
    (total, item) => total + Number(item.quantity || 0),
    0
  );

export const selectCartTotal = (state) =>
  selectCartItems(state).reduce(
    (total, item) =>
      total + Number(item.price || 0) * Number(item.quantity || 0),
    0
  );

export const selectCartSubtotal = selectCartTotal;

export const selectShippingCost = (state) =>
  selectCartItems(state).length > 0 ? SHIPPING_COST : 0;

export const selectCartFinalTotal = (state) =>
  selectCartTotal(state) + selectShippingCost(state);

export default CartSlice.reducer;
