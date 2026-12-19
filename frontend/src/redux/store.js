
import { configureStore } from "@reduxjs/toolkit";

import CartReducer from "./slace/Cart";
import ProductReducer from "./slace/Product";
import CategoryReducer from "./slace/Category";

export const store = configureStore({
  reducer: {
    Cart: CartReducer,
    Product: ProductReducer,
    Category: CategoryReducer,
  },
});
