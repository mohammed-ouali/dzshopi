
import { configureStore } from "@reduxjs/toolkit";

import WishlistReducer from "./slace/Wishlist";
import CartReducer from "./slace/Cart";
import ProductReducer from "./slace/Product";
import CategoryReducer from "./slace/Category";

export const store = configureStore({
  reducer: {
    Cart: CartReducer,
    Wishlist: WishlistReducer,
    Product: ProductReducer,
    Category: CategoryReducer,
  },
});
