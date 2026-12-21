
import { useEffect, useRef } from "react";
import { BrowserRouter, Routes, Route, useLocation } from "react-router-dom";
import { useDispatch } from "react-redux";
import { resetFilters, selectCategory, filterProducts } from "./redux/slace/Product";

import Navbar from "./components/NavBar";
import Footer from "./components/Footer";
import ScrollToTop from "./components/ScrollToTop";
import ToastContainer from "./components/ToastContainer";
import BestDeals from "../pages/BestDeals";
import Products from "../pages/Products";
import  Home  from "../pages/Home";
import AboutUs from "../pages/AboutUs";
import ContactUs from "../pages/ContactUs";
import Login from "../pages/Login";
import Wishlist from "../pages/Wishlist";
import Orders from "../pages/Orders";
import Settings from "../pages/Settings";
import Cart from "../pages/Cart";
import AdminProducts from "../pages/AdminProducts";
import ProductDetailsPage from "../pages/ProductDetailsPage";


function ProductsFilterRouteSync() {
  const location = useLocation();
  const dispatch = useDispatch();
  const prevPathnameRef = useRef(location.pathname);

  useEffect(() => {
    const prevPathname = prevPathnameRef.current;
    const currentPathname = location.pathname;
    prevPathnameRef.current = currentPathname;

    const searchParams = new URLSearchParams(location.search);
    const queryCategory = searchParams.get("category");
    const stateCategory = location.state?.selectedCategory;

    if (currentPathname === "/products") {
      if (searchParams.has("search")) {
        dispatch(resetFilters());
        dispatch(filterProducts({ search: searchParams.get("search") }));
      } else if (stateCategory) {
        dispatch(selectCategory(stateCategory));
      } else if (queryCategory) {
        dispatch(selectCategory(queryCategory));
      } else {
        dispatch(resetFilters());
      }
      return;
    }

    if (prevPathname === "/products" && currentPathname !== "/products") {
      dispatch(resetFilters());
    }
  }, [location.pathname, location.search, location.key, location.state, dispatch]);

  return null;
}

const App = () => {
  return (
    <BrowserRouter>
      <ScrollToTop />
      <ProductsFilterRouteSync />
      <ToastContainer />
      <div className="min-h-screen bg-gray-100">

        <Navbar />

        <Routes>
          <Route path="/" element={<Home/>} />
          <Route path="/admin/products" element={<AdminProducts />} />
          <Route path="/products" element={<Products />} />
          <Route path="/product/:id" element={<ProductDetailsPage />} />
          <Route path="/best-deals" element={<BestDeals />} />
          <Route path="/about" element={<AboutUs/>} />
          <Route path="/contact" element={<ContactUs/>} />
          <Route path="/login" element={<Login/>} />
          <Route path="/wishlist" element={<Wishlist/>} />
          <Route path="/orders" element={<Orders/>} />
          <Route path="/settings" element={<Settings/>} />
           <Route path="/cart" element={<Cart/>} />
        </Routes>

        <Footer />

      </div>
    </BrowserRouter>
  );
};

export default App;
