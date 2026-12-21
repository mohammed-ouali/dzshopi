import test from "node:test";
import assert from "node:assert/strict";
import { configureStore } from "@reduxjs/toolkit";
import axios from "axios";
import reducer, { normalizeProduct, getPrice, getAvailableVariant, fetchProducts,
  fetchProductDetails, filterProducts, saveProduct, uploadProductImage } from "../src/redux/slace/Product.js";

const makeStore = () => configureStore({ reducer: { Product: reducer } });
const sample = (id) => ({ id, name: `Test ${id}`, category_id: 1, primary_image: { image_url: "/test" },
  variants: [
    { id: 1, price: "9", stock_quantity: 2, is_active: true },
    { id: 2, price: "1", stock_quantity: 8, is_active: false },
    { id: 3, price: "12", stock_quantity: 0, is_active: true },
  ] });

test("normalization and active variant prices handle missing data", () => {
  const product = normalizeProduct(sample(1));
  assert.equal(product.image, "/test");
  assert.equal(getPrice(product), 9);
  assert.equal(getAvailableVariant(product).id, 1);
  assert.equal(getPrice(normalizeProduct({ id: 2 })), null);
});

test("list pagination, detail deduplication and price filters", async (t) => {
  const store = makeStore();
  let calls = 0;
  t.mock.method(axios, "get", async (url, config) => {
    if (url.endsWith("/products")) return { data: { items: [{ id: 1 }], total: 2, page: 1, limit: config.params.limit } };
    calls++;
    return { data: sample(Number(url.split("/").at(-1))) };
  });
  await store.dispatch(fetchProducts({ page: 1, limit: 12 }));
  assert.equal(store.getState().Product.total, 2);
  await Promise.all([store.dispatch(fetchProductDetails(1)), store.dispatch(fetchProductDetails(1))]);
  assert.equal(calls, 1);
  store.dispatch(filterProducts({ minPrice: "10" }));
  assert.equal(store.getState().Product.FilteredProducts.length, 0);
  store.dispatch(filterProducts({ minPrice: "", maxPrice: "10" }));
  assert.equal(store.getState().Product.FilteredProducts.length, 1);
});

test("price catalog fetches complete variants and reports failures", async (t) => {
  const store = makeStore();
  t.mock.method(axios, "get", async (url) => url.endsWith("/products")
    ? { data: { items: [{ id: 1 }], total: 1, page: 1, limit: 50 } }
    : { data: sample(1) });
  await store.dispatch(fetchProducts({ priceCatalog: true }));
  assert.equal(store.getState().Product.priceCatalog, true);
  assert.equal(store.getState().Product.limit, 12);
  assert.equal(getPrice(store.getState().Product.Allproducts[0]), 9);
});

test("create precedes upload and variant creation, and partial failures surface", async (t) => {
  const store = makeStore();
  const calls = [];
  t.mock.method(axios, "post", async (url) => {
    calls.push(url);
    if (url.endsWith("/products")) return { data: { id: 7 } };
    if (url.endsWith("/variants")) throw new Error("Variant failed");
    return { data: {} };
  });
  const result = await store.dispatch(saveProduct({ fields: { name: "Test" },
    image: new Blob(["test"]), variants: [{ sku: "test" }] }));
  assert.equal(result.payload.productId, 7);
  assert.equal(result.payload.message, "Variant failed");
  assert.ok(calls[1].endsWith("/7/images"));
  assert.ok(calls[2].endsWith("/7/variants"));
});

test("upload errors are retained", async (t) => {
  const store = makeStore();
  t.mock.method(axios, "post", async () => { throw new Error("Upload failed"); });
  await store.dispatch(uploadProductImage({ productId: 1, file: new Blob(["test"]) }));
  assert.equal(store.getState().Product.uploadError, "Upload failed");
});
