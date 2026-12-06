import { configureStore } from '@reduxjs/toolkit';
import CategoryReducer from './slace/Category.js';
import ProductReducer from './slace/Product.js';

export const store = configureStore({
  reducer: {
    Category: CategoryReducer,
    Product: ProductReducer,
  },
});
