
import { useState, useEffect, useRef } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "motion/react";

import WilcomBaner from "./WilcomBaner";
import logo from "../../assets/Logo.png";

import {
  ShoppingCart,
  Search,
  UserRound,
  Menu,
  X,
  ChevronDown,
  Package,
  Heart,
} from "lucide-react";

import { useSelector, useDispatch } from "react-redux";
import axios from "axios";
import { selectCategory, normalizeProduct, getPrice } from "../redux/slace/Product";
import { selectCartCount } from "../redux/slace/Cart";
import { getCategories } from "../redux/slace/Category";

const MAX_SEARCH_RESULTS = 8;

function SearchResultsDropdown({
  show,
  results,
  totalCount,
  loading,
  error,
  onSelect,
}) {
  return (
    <AnimatePresence>
      {show && (
        <motion.div
          initial={{ opacity: 0, y: -6, scale: 0.98 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: -6, scale: 0.98 }}
          transition={{ duration: 0.16, ease: "easeOut" }}
          role="listbox"
          aria-label="Search results"
          className="absolute left-0 right-0 top-full z-50 mt-2 overflow-hidden rounded-xl border border-gray-100 bg-white shadow-xl"
        >
          {loading || error ? (
            <p className={`px-4 py-6 text-center text-sm ${error ? "text-red-600" : "text-gray-500"}`}>
              {error || "Searching products..."}
            </p>
          ) : results.length > 0 ? (
            <>
              <div className="border-b border-gray-100 bg-gray-50/80 px-4 py-2 text-[11px] font-semibold uppercase tracking-wider text-gray-400">
                {totalCount > results.length
                  ? `Showing ${results.length} of ${totalCount} products`
                  : `${totalCount} ${totalCount === 1 ? "product" : "products"} found`}
              </div>

              <ul className="max-h-72 divide-y divide-gray-100 overflow-y-auto sm:max-h-80">
                {results.map((product) => {
                  const productId = product._id ?? product.id;
                  const productName =
                    product.name || product.title || "Product";

                  const productImage =
                    product.image ||
                    product.images?.[0]?.image_url ||
                    "https://placehold.co/100";

                  const price = getPrice(product);
                  const formattedPrice = price === null ? "" : `${price.toLocaleString("en-US")} DA`;

                  return (
                    <li key={productId}>
                      <Link
                        to={`/product/${productId}`}
                        onClick={onSelect}
                        className="group flex cursor-pointer items-center gap-3 px-4 py-2.5 transition hover:bg-emerald-50/70"
                      >
                        <img
                          src={productImage}
                          alt={productName}
                          className="h-12 w-12 shrink-0 rounded-lg bg-gray-100 object-cover"
                        />

                        <div className="min-w-0 flex-1">
                          <p className="truncate text-sm font-semibold text-gray-800 transition group-hover:text-[#00A86B]">
                            {productName}
                          </p>

                          {product.category && (
                            <p className="truncate text-xs text-gray-400">
                              {product.category?.name ||
                                product.category}
                            </p>
                          )}
                        </div>

                        <span className="shrink-0 text-sm font-bold text-[#0B2E26]">
                          {formattedPrice}
                        </span>
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </>
          ) : (
            <div className="px-4 py-6 text-center">
              <Search size={22} className="mx-auto text-gray-300" />

              <p className="mt-2 text-sm font-semibold text-gray-700">
                No products found
              </p>

              <p className="mt-1 text-xs text-gray-400">
                Try searching with a different product name.
              </p>
            </div>
          )}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

export default function Navbar() {
  const [search, setSearch] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [categoriesOpen, setCategoriesOpen] = useState(false);

  const categoriesRef = useRef(null);
  const mobileCategoriesRef = useRef(null);
  const desktopSearchRef = useRef(null);
  const mobileSearchRef = useRef(null);

  const navigate = useNavigate();
  const dispatch = useDispatch();

  // Cart
  const cartCount = useSelector(selectCartCount);

  // Categories from Backend
  const {
    categorys,
    loading: categoriesLoading,
    error: categoriesError,
  } = useSelector((state) => state.Category);

  const categories = Array.isArray(categorys)
    ? categorys
    : [];

  const [searchResult, setSearchResult] = useState({ query: "", items: [], total: 0, error: null });
  useEffect(() => { dispatch(getCategories()); }, [dispatch]);
  const trimmedSearch = search.trim();
  useEffect(() => {
    if (!trimmedSearch) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const { data } = await axios.get("http://localhost:8000/api/v1/products", {
          params: { q: trimmedSearch, page: 1, limit: MAX_SEARCH_RESULTS }, signal: controller.signal,
        });
        if (!Array.isArray(data?.items)) throw new Error("Invalid product search response");
        if (!controller.signal.aborted) setSearchResult({ query: trimmedSearch, items: data.items.map(normalizeProduct), total: data.total ?? data.items.length, error: null });
      } catch (error) {
        if (!controller.signal.aborted) {
          const detail = error.response?.data?.detail;
          setSearchResult({ query: trimmedSearch, items: [], total: 0,
            error: typeof detail === "string" ? detail : error.message || "Search failed" });
        }
      }
    }, 250);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [trimmedSearch]);
  const visibleSearchResults = trimmedSearch === searchResult.query ? searchResult.items : [];
  const searchLoading = Boolean(trimmedSearch && trimmedSearch !== searchResult.query);
  const showSearchDropdown = searchOpen && trimmedSearch.length > 0;

  // Close dropdowns when clicking outside or pressing Escape
  useEffect(() => {
    function handleClickOutside(event) {
      const clickedDesktop =
        categoriesRef.current?.contains(event.target);

      const clickedMobile =
        mobileCategoriesRef.current?.contains(event.target);

      if (!clickedDesktop && !clickedMobile) {
        setCategoriesOpen(false);
      }

      const clickedDesktopSearch =
        desktopSearchRef.current?.contains(event.target);

      const clickedMobileSearch =
        mobileSearchRef.current?.contains(event.target);

      if (!clickedDesktopSearch && !clickedMobileSearch) {
        setSearchOpen(false);
      }
    }

    function handleKeyDown(event) {
      if (event.key === "Escape") {
        setSearchOpen(false);
        setCategoriesOpen(false);
      }
    }

    document.addEventListener("mousedown", handleClickOutside);
    document.addEventListener("keydown", handleKeyDown);

    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, []);

  const links = [
    { label: "Home", href: "/" },
    { label: "Best Deals", href: "/best-deals" },
    { label: "All Products", href: "/products" },
    { label: "About Us", href: "/about" },
    { label: "Contact Us", href: "/contact" },
  ];

  function handleSelectProduct() {
    setSearch("");
    setSearchOpen(false);
    setMobileOpen(false);
  }

  function handleSearch(e) {
    e.preventDefault();

    if (!trimmedSearch) {
      setSearchOpen(false);
      return;
    }

    navigate(`/products?search=${encodeURIComponent(trimmedSearch)}`);
    handleSelectProduct();
  }

  function handleCategorySelect(category) {
    dispatch(selectCategory(category));

    setCategoriesOpen(false);
    setMobileOpen(false);
    setSearchOpen(false);
  }

  function closeMobileMenu() {
    setMobileOpen(false);
    setCategoriesOpen(false);
    setSearchOpen(false);
  }

  // Reusable categories list for Desktop and Mobile
  const renderCategories = () => {
    if (categoriesLoading) {
      return (
        <p className="px-3 py-3 text-sm text-gray-400">
          Loading categories...
        </p>
      );
    }

    if (categoriesError) {
      return (
        <p className="px-3 py-3 text-sm text-red-500">
          {typeof categoriesError === "string"
            ? categoriesError
            : "Failed to load categories."}
        </p>
      );
    }

    if (categories.length === 0) {
      return (
        <p className="px-3 py-3 text-sm text-gray-400">
          No categories available.
        </p>
      );
    }

    return categories.map((category) => (
      <Link
        key={category.id ?? category._id}
        to="/products"
        state={{ selectedCategory: category }}
        onClick={() => handleCategorySelect(category)}
        className="block cursor-pointer rounded-lg px-3 py-2.5 text-sm text-gray-700 transition hover:bg-emerald-50 hover:text-[#008F5B]"
      >
        {category.name}
      </Link>
    ));
  };

  return (
    <header className="sticky top-0 z-50 w-full bg-white shadow-sm">

      <WilcomBaner />

      {/* Main navbar */}
      <div className="mx-auto flex max-w-7xl items-center gap-4 px-4 py-4 lg:px-8">

        {/* Logo */}
        <Link
          to="/"
          aria-label="DzShopi - Home"
          className="flex shrink-0 cursor-pointer items-center gap-2 transition hover:opacity-90"
        >
          <img src={logo} alt="DzShopi" className="w-40" />
        </Link>

        {/* Desktop search */}
        <div
          ref={desktopSearchRef}
          className="relative hidden flex-1 md:block"
        >
          <form onSubmit={handleSearch}>
            <div className="flex items-center rounded-xl border border-gray-200 bg-gray-50 focus-within:border-[#00A86B] focus-within:ring-2 focus-within:ring-[#00A86B]/15">

              <input
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setSearchOpen(true);
                }}
                onFocus={() => {
                  if (trimmedSearch) setSearchOpen(true);
                }}
                placeholder="Search for a product..."
                aria-label="Search for a product"
                aria-expanded={showSearchDropdown}
                autoComplete="off"
                className="w-full bg-transparent px-4 py-3 text-sm text-gray-800 outline-none"
              />

              {search && (
                <button
                  type="button"
                  onClick={() => {
                    setSearch("");
                    setSearchOpen(false);
                  }}
                  aria-label="Clear search"
                  className="mr-1 cursor-pointer rounded-full p-1 text-gray-400 transition hover:bg-gray-200/70 hover:text-gray-600"
                >
                  <X size={16} />
                </button>
              )}

              <button
                type="submit"
                aria-label="Search"
                className="m-1 flex cursor-pointer items-center justify-center self-stretch rounded-lg bg-[#00A86B] px-4 text-white transition hover:bg-[#008F5B]"
              >
                <Search size={19} />
              </button>
            </div>
          </form>

          <SearchResultsDropdown
            show={showSearchDropdown}
            results={visibleSearchResults}
            totalCount={searchResult.total}
            loading={searchLoading}
            error={searchLoading ? null : searchResult.error}
            onSelect={handleSelectProduct}
          />
        </div>

        {/* Actions */}
        <div className="ml-auto flex shrink-0 items-center gap-2 sm:gap-4">

          {/* My Account Dropdown */}
          <div className="relative hidden sm:block group">
            <Link
              to="/account"
              className="flex cursor-pointer items-center gap-2 text-gray-700 transition hover:text-[#00A86B]"
            >
              <UserRound size={22} />
              <ChevronDown
                size={15}
                className="transition-transform duration-300 group-hover:rotate-180"
              />
            </Link>

            <div className="invisible absolute right-0 top-full z-50 w-48 translate-y-2 pt-3 opacity-0 transition-all duration-200 group-hover:visible group-hover:translate-y-0 group-hover:opacity-100 group-focus-within:visible group-focus-within:translate-y-0 group-focus-within:opacity-100">
              <div className="overflow-hidden rounded-xl border border-gray-100 bg-white p-2 shadow-xl">

                <Link
                  to="/orders"
                  className="block cursor-pointer rounded-lg px-4 py-3 text-sm font-medium text-gray-700 transition hover:bg-emerald-50 hover:text-[#00A86B]"
                >
                  My Orders
                </Link>

                <Link
                  to="/login"
                  className="block cursor-pointer rounded-lg px-4 py-3 text-sm font-medium text-gray-700 transition hover:bg-emerald-50 hover:text-[#00A86B]"
                >
                  Login
                </Link>

                <Link
                  to="/settings"
                  className="block cursor-pointer rounded-lg px-4 py-3 text-sm font-medium text-gray-700 transition hover:bg-emerald-50 hover:text-[#00A86B]"
                >
                  Settings
                </Link>

              </div>
            </div>
          </div>

          <Link
            to="/wishlist"
            aria-label="Wishlist"
            className="hidden cursor-pointer text-gray-700 transition hover:text-[#00A86B] sm:block"
          >
            <Heart size={22} />
          </Link>

          <Link
            to="/cart"
            aria-label={`Shopping cart, ${cartCount} items`}
            className="relative flex cursor-pointer items-center gap-2 rounded-xl bg-[#0B2E26] px-3 py-3 text-white transition hover:bg-[#17483B]"
          >
            <ShoppingCart size={21} />

            <span className="hidden text-sm font-medium lg:block">
              Cart
            </span>

            {cartCount > 0 && (
              <span className="absolute -right-2 -top-2 flex h-5 min-w-5 items-center justify-center rounded-full bg-[#00A86B] px-1 text-xs font-bold text-white">
                {cartCount}
              </span>
            )}
          </Link>

          {/* Mobile menu button */}
          <button
            type="button"
            aria-label={mobileOpen ? "Close menu" : "Open menu"}
            aria-expanded={mobileOpen}
            onClick={() => {
              setMobileOpen(!mobileOpen);
              setCategoriesOpen(false);
            }}
            className="cursor-pointer rounded-lg p-2 text-[#0B2E26] transition hover:bg-gray-100 md:hidden"
          >
            {mobileOpen ? <X size={25} /> : <Menu size={25} />}
          </button>

        </div>
      </div>

      {/* Desktop navigation */}
      <nav className="hidden border-t border-gray-100 md:block">
        <div className="mx-auto flex max-w-7xl items-center gap-8 px-8">

          {/* Categories dropdown */}
          <div className="relative" ref={categoriesRef}>
            <button
              type="button"
              onClick={() => setCategoriesOpen(!categoriesOpen)}
              aria-expanded={categoriesOpen}
              className="flex cursor-pointer items-center gap-2 py-4 text-sm font-semibold text-[#0B2E26] transition hover:text-[#00A86B]"
            >
              <Package size={18} />
              All Categories
              <ChevronDown size={16} />
            </button>

            {categoriesOpen && (
              <div className="absolute left-0 top-full z-50 w-60 rounded-xl border border-gray-100 bg-white p-2 shadow-xl">
                {renderCategories()}
              </div>
            )}
          </div>

          {/* Navigation links */}
          {links.map((link) => (
            <Link
              key={link.href}
              to={link.href}
              className="cursor-pointer py-4 text-sm font-medium text-gray-600 transition hover:text-[#00A86B]"
            >
              {link.label}
            </Link>
          ))}

        </div>
      </nav>

      {/* Mobile menu */}
      {mobileOpen && (
        <div className="border-t border-gray-100 bg-white p-4 md:hidden">

          {/* Mobile search */}
          <div
            ref={mobileSearchRef}
            className="relative mb-4"
          >
            <form onSubmit={handleSearch} className="flex gap-2">

              <div className="flex min-w-0 flex-1 items-center rounded-xl border border-gray-200 focus-within:border-[#00A86B]">
                <input
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value);
                    setSearchOpen(true);
                  }}
                  onFocus={() => {
                    if (trimmedSearch) setSearchOpen(true);
                  }}
                  placeholder="Search..."
                  aria-label="Search for a product"
                  aria-expanded={showSearchDropdown}
                  autoComplete="off"
                  className="min-w-0 flex-1 bg-transparent px-3 py-3 text-sm outline-none"
                />

                {search && (
                  <button
                    type="button"
                    onClick={() => {
                      setSearch("");
                      setSearchOpen(false);
                    }}
                    aria-label="Clear search"
                    className="mr-2 cursor-pointer rounded-full p-1 text-gray-400 transition hover:bg-gray-100 hover:text-gray-600"
                  >
                    <X size={16} />
                  </button>
                )}
              </div>

              <button
                type="submit"
                aria-label="Search"
                className="cursor-pointer rounded-xl bg-[#00A86B] px-4 text-white transition hover:bg-[#008F5B]"
              >
                <Search size={20} />
              </button>

            </form>

            <SearchResultsDropdown
              show={showSearchDropdown}
              results={visibleSearchResults}
              totalCount={searchResult.total}
            loading={searchLoading}
            error={searchLoading ? null : searchResult.error}
              onSelect={handleSelectProduct}
            />
          </div>

          <div className="flex flex-col">

            <Link
              to="/"
              onClick={closeMobileMenu}
              className="cursor-pointer border-b border-gray-100 py-3 text-sm transition hover:text-[#00A86B]"
            >
              Home
            </Link>

            {/* Mobile categories */}
            <div ref={mobileCategoriesRef}>
              <button
                type="button"
                onClick={() => setCategoriesOpen(!categoriesOpen)}
                aria-expanded={categoriesOpen}
                className="flex w-full cursor-pointer items-center justify-between border-b border-gray-100 py-3 text-left text-sm transition hover:text-[#00A86B]"
              >
                All Categories

                <ChevronDown
                  size={17}
                  className={`transition-transform ${
                    categoriesOpen ? "rotate-180" : ""
                  }`}
                />
              </button>

              {categoriesOpen && (
                <div className="py-1">
                  {renderCategories()}
                </div>
              )}
            </div>

            {/* Other links */}
            {links.slice(1).map((link) => (
              <Link
                key={link.href}
                to={link.href}
                onClick={closeMobileMenu}
                className="cursor-pointer border-b border-gray-100 py-3 text-sm transition hover:text-[#00A86B]"
              >
                {link.label}
              </Link>
            ))}

            <Link
              to="/account"
              onClick={closeMobileMenu}
              className="cursor-pointer py-3 text-sm transition hover:text-[#00A86B]"
            >
              My Account
            </Link>

            <Link
              to="/wishlist"
              onClick={closeMobileMenu}
              className="cursor-pointer py-3 text-sm transition hover:text-[#00A86B]"
            >
              My Wishlist
            </Link>

          </div>
        </div>
      )}

    </header>
  );
}
