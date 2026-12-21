import { fetchProductDetails, deleteProduct } from "./Product.js";
import { createSlice } from "@reduxjs/toolkit";

const slice = createSlice({
  name: "Wishlist",
  initialState: { items: [] },
  reducers: {
    toggleWishlist: (state, { payload }) => {
      if (payload?.id == null) return;
      const index = state.items.findIndex((p) => String(p.id) === String(payload.id));
      if (index >= 0) state.items.splice(index, 1);
      else state.items.push(payload);
    },
    removeWishlist: (state, { payload }) => {
      state.items = state.items.filter((p) => String(p.id) !== String(payload));
    },
    clearWishlist: (state) => { state.items = []; },
  },
  extraReducers: (builder) => {
    builder.addCase(fetchProductDetails.fulfilled, (state, { payload }) => {
      state.items = state.items.map((p) => String(p.id) === String(payload.id) ? payload : p);
    }).addCase(deleteProduct.fulfilled, (state, { payload }) => {
      state.items = state.items.filter((p) => String(p.id) !== String(payload));
    });
  },
});
export const { toggleWishlist, removeWishlist, clearWishlist } = slice.actions;
export default slice.reducer;
