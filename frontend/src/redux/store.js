import { configureStore } from '@reduxjs/toolkit'
import  CategoryRduser from './slace/Category';
import ProductRduser from './slace/Product';
export const store = configureStore({
  reducer: {
    Category:CategoryRduser,
    Product:ProductRduser
  }

})
