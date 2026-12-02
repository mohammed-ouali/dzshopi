/* eslint-disable no-empty-pattern */
import { createSlice } from "@reduxjs/toolkit";

export const Category = createSlice({
  name: "Category",

  initialState: {
    categorys: [
      { id: 1, name: "Electronics" },
      { id: 2, name: "Phones & Tablets" },
      { id: 3, name: "Computers" },
      { id: 4, name: "Fashion" },
      { id: 5, name: "Home & Kitchen" },
      { id: 6, name: "Food" },
      { id: 7, name: "Books" },
      { id: 8, name: "Sports & Outdoors" },
      { id: 9, name: "Jewelry & Watches" },
      { id: 10, name: "Toys & Games" },
    ],
  },

  reducers: {
  },
});

export const { } = Category.actions;

export default Category.reducer;