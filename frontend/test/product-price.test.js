import test from "node:test";
import assert from "node:assert/strict";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { Provider } from "react-redux";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { configureStore } from "@reduxjs/toolkit";
import { createServer } from "vite";
import axios from "axios";
import productReducer, { fetchProductDetails, normalizeProduct, getSelectedVariant,
  getVariantPrice, getPrice } from "../src/redux/slace/Product.js";
import cartReducer, { addToCart, selectCartTotal } from "../src/redux/slace/Cart.js";
import wishlistReducer from "../src/redux/slace/Wishlist.js";

const variant = (id, price, stock_quantity, is_active = true) =>
  ({ id, sku: `test-${id}`, price, stock_quantity, is_active, attributes: {} });
const product = (variants) => ({ id: 42, name: "Test product", variants });
const makeStore = () => configureStore({ reducer: { Product: productReducer, Cart: cartReducer, Wishlist: wishlistReducer } });

test("active selection preserves zero and follows the selected ID", () => {
  const p = normalizeProduct(product([
    variant(1, "100", 5, false), variant(2, "0", 0), variant(3, "1200.50", 4),
  ]));
  assert.equal(getSelectedVariant(p).id, 2);
  assert.equal(getVariantPrice(getSelectedVariant(p)), 0);
  assert.equal(getVariantPrice(getSelectedVariant(p, "3")), 1200.5);
  assert.equal(getSelectedVariant(p, "missing").id, 2);
  assert.equal(getPrice(p), 0);
  assert.equal(getSelectedVariant(product([variant(1, 10, 1, false)])), null);
  assert.equal(getVariantPrice(getSelectedVariant(product([]))), null);
  assert.equal(getVariantPrice({ price: "" }), null);
  assert.equal(getVariantPrice({ price: "invalid" }), null);
});

test("cart uses the selected variant price, ID and stock", () => {
  const store = makeStore();
  const p = product([variant(1, "100", 1), variant(2, "250", 3)]);
  const selected = getSelectedVariant(p, "2");
  store.dispatch(addToCart({ ...p, productId: p.id, variantId: selected.id,
    selectedVariant: selected, price: getVariantPrice(selected),
    stock_quantity: selected.stock_quantity, cartQuantity: 5 }));
  const item = store.getState().Cart.CartItems[0];
  assert.equal(item.variantId, 2);
  assert.equal(item.quantity, 3);
  assert.equal(selectCartTotal(store.getState()), 750);
});

test("details page renders the full API variant price after a fresh load", async (t) => {
  const store = makeStore();
  t.mock.method(axios, "get", async () => ({ data: product([variant(1, "1200", 2), variant(2, "0", 1)]) }));
  await store.dispatch(fetchProductDetails(42)).unwrap();
  const server = await createServer({ server: { middlewareMode: true }, appType: "custom" });
  try {
    const { default: Page } = await server.ssrLoadModule("/pages/ProductDetailsPage.jsx");
    const html = renderToStaticMarkup(React.createElement(Provider, { store },
      React.createElement(MemoryRouter, { initialEntries: ["/product/42"] },
        React.createElement(Routes, null, React.createElement(Route, { path: "/product/:id", element: React.createElement(Page) })))));
    assert.match(html, /text-3xl font-extrabold text-\[#0B2E26\]">1,200 DA/);
    assert.match(html, /0 DA/);
  } finally { await server.close(); }
});
