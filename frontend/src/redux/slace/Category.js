/* eslint-disable no-empty-pattern */
import { createSlice } from "@reduxjs/toolkit";

export const Category = createSlice({
  name: "Category",

  initialState: {
    categorys: [
      { id: 1, name: "Electronics" },
      { id: 2, name: "Phones & Tablets" },
      { id: 3, name: "Computers" },
      { id: 4, name: "Accessories" },
      { id: 5, name: "Fashion" },
      { id: 6, name: "Home & Kitchen" },
      { id: 7, name: "Food" },
      { id: 8, name: "Books" },
      { id: 9, name: "Gaming & Leisure" },
      { id: 10, name: "Sports & Outdoors" },
      { id: 11, name: "Jewelry & Watches" },
      { id: 12, name: "Toys & Games" },
    ],
  },

  reducers: {
  },
});

export const { } = Category.actions;

export default Category.reducer;