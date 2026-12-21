import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import axios from "axios";

const API_URL = "http://localhost:8000/api/v1/products";
const DEFAULT_FILTERS = {
  category: "All", categoryId: null, minPrice: "", maxPrice: "", sort: "default", search: "",
};

const errorMessage = (error) => {
  const detail = error.response?.data?.detail ?? error.response?.data;
  return typeof detail === "string" ? detail : detail ? JSON.stringify(detail) : error.message || "Request failed";
};

export const getVariantPrice = (variant) => {
  const value = variant?.price;
  if (value == null || (typeof value !== "number" && typeof value !== "string") ||
    (typeof value === "string" && !value.trim())) return null;
  const price = Number(value);
  return Number.isFinite(price) ? price : null;
};

export const activeVariants = (product) =>
  (Array.isArray(product?.variants) ? product.variants : [])
    .filter((variant) => variant && variant.is_active !== false);

export const getSelectedVariant = (product, selectedId) => {
  const variants = activeVariants(product);
  return (selectedId == null ? null : variants.find((v) => String(v.id) === String(selectedId))) ??
    variants[0] ?? null;
};

export const getPrice = (product) => {
  const prices = activeVariants(product).map(getVariantPrice).filter((price) => price !== null);
  return prices.length ? Math.min(...prices) : null;
};
export const getAvailableVariant = (product) => activeVariants(product)
  .filter((variant) => getVariantPrice(variant) !== null && Number(variant.stock_quantity) > 0)
  .sort((a, b) => getVariantPrice(a) - getVariantPrice(b))[0] ?? null;

export const normalizeProduct = (product) => {
  const images = Array.isArray(product.images) ? [...product.images].sort((a, b) => (a.position ?? 0) - (b.position ?? 0)) : [];
  const image = product.primary_image?.image_url || product.image_url ||
    (typeof product.image === "string" ? product.image : "") || images[0]?.image_url || "";
  return {
    ...product, image, images,
    category: typeof product.category === "string" ? product.category : product.category?.name || product.category_name || "",
    variants: Array.isArray(product.variants) ? product.variants : [],
  };
};

const applyFilters = (source, filters, serverSearch = false) => {
  let products = [...source];
  if (filters.categoryId != null) products = products.filter((p) => String(p.category_id) === String(filters.categoryId));
  const search = filters.search?.trim().toLowerCase();
  if (search && !serverSearch) products = products.filter((p) => `${p.name || ""} ${p.description || ""}`.toLowerCase().includes(search));
  if (filters.minPrice !== "" || filters.maxPrice !== "") {
    products = products.filter((p) => {
      const price = getPrice(p);
      return price !== null && (filters.minPrice === "" || price >= Number(filters.minPrice)) &&
        (filters.maxPrice === "" || price <= Number(filters.maxPrice));
    });
  }
  if (filters.sort === "name") products.sort((a, b) => (a.name || "").localeCompare(b.name || ""));
  if (filters.sort === "low" || filters.sort === "high") products.sort((a, b) => {
    const x = getPrice(a), y = getPrice(b);
    return x === null ? (y === null ? 0 : 1) : y === null ? -1 : filters.sort === "low" ? x - y : y - x;
  });
  return products;
};

// Share in-flight detail requests across cards, details and price filtering.
const detailRequests = new Map();
const requestDetails = (id) => {
  const key = String(id);
  if (!detailRequests.has(key)) {
    const request = axios.get(`${API_URL}/${id}`).then(({ data }) => {
      if (data?.id == null) throw new Error("Invalid product details response");
      return normalizeProduct(data);
    }).finally(() => detailRequests.delete(key));
    detailRequests.set(key, request);
  }
  return detailRequests.get(key);
};

// Price filters require variants across the matching catalog. Other views request one page.
export const fetchProducts = createAsyncThunk("products/fetchProducts", async (params = {}, { rejectWithValue, getState }) => {
  try {
    const query = { q: params.search || undefined, category_id: params.categoryId ?? undefined,
      sort_by: params.sortBy || undefined, order: params.order || undefined };
    const { data } = await axios.get(API_URL, { params: { ...query, page: params.priceCatalog ? 1 : params.page || 1,
      limit: params.priceCatalog ? 50 : params.limit || 12 } });
    if (!Array.isArray(data?.items)) throw new Error("Invalid product list response");
    if (!params.priceCatalog) return data;
    const pageSize = Number(data.limit) || 50;
    const pages = Math.ceil((Number(data.total) || data.items.length) / pageSize);
    const remaining = await Promise.all(Array.from({ length: Math.max(0, pages - 1) }, (_, i) =>
      axios.get(API_URL, { params: { ...query, page: i + 2, limit: pageSize } }).then((r) => r.data.items)));
    const seen = new Set();
    const items = [...data.items, ...remaining.flat()].filter((p) => {
      if (p.id == null || seen.has(String(p.id))) return false;
      seen.add(String(p.id)); return true;
    });
    const details = getState().Product.details;
    const complete = [];
    // Limit concurrent detail requests for large catalogs.
    for (let i = 0; i < items.length; i += 12) {
      complete.push(...await Promise.all(items.slice(i, i + 12).map((p) => details[String(p.id)] || requestDetails(p.id))));
    }
    return { ...data, items: complete, priceCatalog: true };
  } catch (error) { return rejectWithValue(errorMessage(error)); }
}, { condition: (params, { getState }) => {
  const state = getState().Product;
  return !state.loading || state.listKey !== JSON.stringify(params);
} });

export const fetchNewArrivals = createAsyncThunk("products/arrivals", async (_, { rejectWithValue }) => {
  try {
    const { data } = await axios.get(API_URL, { params: { page: 1, limit: 12, sort_by: "created_at", order: "desc" } });
    if (!Array.isArray(data?.items)) throw new Error("Invalid product list response");
    return data.items;
  } catch (error) { return rejectWithValue(errorMessage(error)); }
}, { condition: (_, { getState }) => !getState().Product.arrivalsLoading });

export const fetchProductDetails = createAsyncThunk("products/details", async (id, { rejectWithValue }) => {
  try {
    return await requestDetails(id);
  } catch (error) { return rejectWithValue(errorMessage(error)); }
}, { condition: (id, { getState }) => {
  const status = getState().Product.detailStatus[String(id)];
  return status !== "loading" && status !== "ready";
} });

export const uploadProductImage = createAsyncThunk("Product/uploadProductImage", async (
  { productId, file, alt_text = "", position = 0 }, { rejectWithValue }
) => {
  try {
    const form = new FormData();
    form.append("file", file);
    form.append("alt_text", alt_text);
    form.append("position", String(position));
    const { data } = await axios.post(`${API_URL}/${productId}/images`, form);
    return { productId, data };
  } catch (error) { return rejectWithValue(errorMessage(error)); }
});

// Product fields and variants have separate documented endpoints.
export const saveProduct = createAsyncThunk("products/save", async (
  { id, fields, image, imagePosition = 0, variants = [] }, { rejectWithValue, dispatch }
) => {
  let productId = id;
  let imageUploaded = false;
  const completedVariants = [];
  try {
    if (id == null) {
      const { data } = await axios.post(API_URL, fields);
      productId = data?.id;
      if (productId == null) throw new Error("Created product response has no ID");
    } else if (Object.keys(fields).length) {
      await axios.patch(`${API_URL}/${id}`, fields);
    }
    if (image) {
      await dispatch(uploadProductImage({ productId, file: image, position: imagePosition })).unwrap();
      imageUploaded = true;
    }
    for (const variant of variants) {
      const { id: variantId, ...body } = variant;
      const response = variantId != null
        ? await axios.patch(`${API_URL}/${productId}/variants/${variantId}`, body)
        : await axios.post(`${API_URL}/${productId}/variants`, body);
      completedVariants.push({ ...body, ...response.data, ...(variantId != null ? { id: variantId } : {}) });
    }
    return productId;
  } catch (error) {
    return rejectWithValue({ productId, imageUploaded, completedVariants, message: typeof error === "string" ? error : errorMessage(error) });
  }
});

export const deleteProductImage = createAsyncThunk("products/deleteImage", async (
  { productId, imageId }, { rejectWithValue }
) => {
  try { await axios.delete(`${API_URL}/${productId}/images/${imageId}`); return { productId, imageId }; }
  catch (error) { return rejectWithValue(errorMessage(error)); }
});

export const deleteProduct = createAsyncThunk("products/delete", async (id, { rejectWithValue }) => {
  try { await axios.delete(`${API_URL}/${id}`); return id; }
  catch (error) { return rejectWithValue(errorMessage(error)); }
});

const initialState = {
  Allproducts: [], FilteredProducts: [], productsFilters: { ...DEFAULT_FILTERS },
  AllBestDeals: [], BestDealsProducts: [], bestDealsFilters: { ...DEFAULT_FILTERS },
  AllNewArrivals: [], NewArrivalsProducts: [], newArrivalsFilters: { ...DEFAULT_FILTERS },
  priceCatalog: false, total: 0, page: 1, limit: 12, loading: false, uploading: false, error: null, uploadError: null,
  arrivalsLoading: false, arrivalsError: null, details: {}, detailStatus: {}, detailErrors: {}, listRequestId: null, listKey: null, saving: false, saveError: null,
};

const refresh = (state) => {
  state.FilteredProducts = applyFilters(state.Allproducts, state.productsFilters, true);
  state.NewArrivalsProducts = applyFilters(state.AllNewArrivals, state.newArrivalsFilters);
  // No deal indicator is documented in the product contract.
  state.BestDealsProducts = applyFilters(state.AllBestDeals, state.bestDealsFilters);
};
const setFilters = (state, key, payload) => {
  const patch = { ...payload };
  if ("category" in patch && !("categoryId" in patch)) {
    patch.categoryId = typeof patch.category === "object" ? patch.category?.id ?? null : null;
    patch.category = typeof patch.category === "object" ? patch.category?.name || "All" : patch.category;
  }
  state[key] = { ...state[key], ...patch };
  refresh(state);
};
const productSlice = createSlice({
  name: "Product", initialState,
  reducers: {
    selectCategory: (state, action) => {
      const category = action.payload;
      state.productsFilters = { ...DEFAULT_FILTERS,
        category: typeof category === "object" ? category?.name || "All" : category || "All",
        categoryId: typeof category === "object" ? category?.id ?? null : null };
      refresh(state);
    },
    filterProducts: (state, action) => setFilters(state, "productsFilters", action.payload),
    resetFilters: (state) => { state.productsFilters = { ...DEFAULT_FILTERS }; refresh(state); },
    filterBestDeals: (state, action) => setFilters(state, "bestDealsFilters", action.payload),
    resetBestDealsFilters: (state) => { state.bestDealsFilters = { ...DEFAULT_FILTERS }; refresh(state); },
    filterNewArrivals: (state, action) => setFilters(state, "newArrivalsFilters", action.payload),
    resetNewArrivalsFilters: (state) => { state.newArrivalsFilters = { ...DEFAULT_FILTERS }; refresh(state); },
    clearProductError: (state) => { state.error = null; state.uploadError = null; state.saveError = null; },
    invalidateProduct: (state, action) => {
      const id = String(action.payload);
      delete state.details[id]; delete state.detailStatus[id]; delete state.detailErrors[id];
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchProducts.pending, (state, action) => {
        state.loading = true; state.error = null; state.listRequestId = action.meta.requestId; state.listKey = JSON.stringify(action.meta.arg);
      })
      .addCase(fetchProducts.fulfilled, (state, action) => {
        if (state.listRequestId !== action.meta.requestId) return;
        state.loading = false;
        const seen = new Set();
        state.Allproducts = action.payload.items.filter((p) => {
          if (p.id == null || seen.has(String(p.id))) return false;
          seen.add(String(p.id)); return true;
        }).map((p) => normalizeProduct({ ...p, ...state.details[String(p.id)] }));
        state.priceCatalog = Boolean(action.payload.priceCatalog);
        if (state.priceCatalog) {
          state.Allproducts.forEach((p) => {
            state.details[String(p.id)] = p; state.detailStatus[String(p.id)] = "ready";
          });
        }
        state.total = action.payload.total ?? state.Allproducts.length;
        state.page = state.priceCatalog ? 1 : action.payload.page ?? 1;
        state.limit = state.priceCatalog ? 12 : action.payload.limit ?? 12;
        refresh(state);
      })
      .addCase(fetchProducts.rejected, (state, action) => {
        if (state.listRequestId !== action.meta.requestId) return;
        state.loading = false; state.error = action.payload || action.error.message;
      })
      .addCase(fetchNewArrivals.pending, (state) => { state.arrivalsLoading = true; state.arrivalsError = null; })
      .addCase(fetchNewArrivals.fulfilled, (state, action) => {
        state.arrivalsLoading = false;
        const seen = new Set();
        state.AllNewArrivals = action.payload.filter((p) => {
          if (p.id == null || seen.has(String(p.id))) return false;
          seen.add(String(p.id)); return true;
        }).map((p) => normalizeProduct({ ...p, ...state.details[String(p.id)] }));
        refresh(state);
      })
      .addCase(fetchNewArrivals.rejected, (state, action) => {
        if (action.meta.condition) return;
        state.arrivalsLoading = false; state.arrivalsError = action.payload || action.error.message;
      })
      .addCase(fetchProductDetails.pending, (state, action) => {
        state.detailStatus[String(action.meta.arg)] = "loading";
        delete state.detailErrors[String(action.meta.arg)];
      })
      .addCase(fetchProductDetails.fulfilled, (state, action) => {
        const product = action.payload, id = String(product.id);
        state.details[id] = product; state.detailStatus[id] = "ready";
        state.Allproducts = state.Allproducts.map((p) => String(p.id) === id ? product : p);
        state.AllNewArrivals = state.AllNewArrivals.map((p) => String(p.id) === id ? product : p);
        state.AllBestDeals = state.AllBestDeals.map((p) => String(p.id) === id ? product : p);
        refresh(state);
      })
      .addCase(fetchProductDetails.rejected, (state, action) => {
        if (action.meta.condition) return;
        const id = String(action.meta.arg);
        state.detailStatus[id] = "error"; state.detailErrors[id] = action.payload || action.error.message;
      })
      .addCase(uploadProductImage.pending, (state) => { state.uploading = true; state.uploadError = null; })
      .addCase(uploadProductImage.fulfilled, (state) => { state.uploading = false; })
      .addCase(uploadProductImage.rejected, (state, action) => { state.uploading = false; state.uploadError = action.payload || action.error.message; })
      .addCase(saveProduct.pending, (state) => { state.saving = true; state.saveError = null; })
      .addCase(saveProduct.fulfilled, (state, action) => {
        state.saving = false;
        const id = String(action.payload);
        delete state.details[id]; delete state.detailStatus[id];
      })
      .addCase(saveProduct.rejected, (state, action) => {
        state.saving = false; state.saveError = action.payload?.message || action.error.message;
      })
      .addCase(deleteProduct.fulfilled, (state, action) => {
        const id = String(action.payload);
        state.Allproducts = state.Allproducts.filter((p) => String(p.id) !== id);
        delete state.details[id]; delete state.detailStatus[id]; refresh(state);
      })
      .addCase(deleteProduct.rejected, (state, action) => { state.saveError = action.payload || action.error.message; });
  },
});
export const { selectCategory, filterProducts, resetFilters, filterBestDeals, resetBestDealsFilters,
  filterNewArrivals, resetNewArrivalsFilters, clearProductError, invalidateProduct } = productSlice.actions;
export default productSlice.reducer;
