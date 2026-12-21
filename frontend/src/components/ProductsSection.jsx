import { useState, useEffect } from "react";
import {
  Zap,
  ChevronLeft,
  ChevronRight,
  Package,
} from "lucide-react";

import ProductFilters from "./ProductFilter";
import { useDispatch, useSelector } from "react-redux";

import ProductCard from "./ProductCard";
import { fetchProducts, fetchProductDetails } from "../redux/slace/Product";

const SpecialOffers = () => {
  const dispatch = useDispatch();
  const { FilteredProducts: offers, loading, error, total, limit, priceCatalog, productsFilters, detailStatus, detailErrors, Allproducts } =
    useSelector((state) => state.Product);
  const categories = useSelector((state) => state.Category.categorys);
  const [pagination, setPagination] = useState({ key: "", page: 1 });
  const categoryId = productsFilters.categoryId ??
    categories.find((category) => category.name === productsFilters.category)?.id ?? null;
  const key = JSON.stringify([categoryId, productsFilters.search, productsFilters.sort,
    productsFilters.minPrice, productsFilters.maxPrice]);
  const currentPage = pagination.key === key ? pagination.page : 1;

  const needsPrices = productsFilters.minPrice !== "" || productsFilters.maxPrice !== "" ||
    ["low", "high"].includes(productsFilters.sort);
  const requestPage = needsPrices ? 1 : currentPage;
  const sortByName = productsFilters.sort === "name";
  useEffect(() => {
    dispatch(fetchProducts({ page: requestPage, limit: 12, categoryId,
      search: productsFilters.search, priceCatalog: needsPrices,
      sortBy: sortByName ? "name" : undefined, order: sortByName ? "asc" : undefined }));
  }, [dispatch, requestPage, categoryId, productsFilters.search, needsPrices, sortByName]);

  useEffect(() => {
    if (loading) return;
    Allproducts.forEach((product) => {
      if (!detailStatus[String(product.id)] && !product.variants.length) dispatch(fetchProductDetails(product.id));
    });
  }, [dispatch, Allproducts, loading, detailStatus]);

  const displayTotal = needsPrices && priceCatalog ? offers.length : total;
  const totalPages = Math.ceil(displayTotal / limit);
  const validPage = Math.min(currentPage, Math.max(totalPages, 1));
  const startIndex = (validPage - 1) * limit;
  const currentOffers = needsPrices && priceCatalog ? offers.slice(startIndex, startIndex + limit) : offers;
  const changePage = (nextPage) => {
    setPagination({ key, page: nextPage });
    window.scrollTo({ top: 0, behavior: "smooth" });
  };
  return (
    <section className="w-full overflow-hidden bg-white px-5 py-5 sm:px-8 lg:px-12">

      {/* Header */}
      <div className="mb-8 flex items-end justify-between gap-4">
        <div>
          <div className="mb-2 flex items-center gap-2">
            <Zap size={18} className="text-emerald-600" />

            <span className="text-sm font-bold uppercase tracking-wider text-emerald-600">
              Discover More
            </span>
          </div>

          <h2 className="text-3xl font-extrabold text-gray-900 sm:text-4xl">
            Explore Our Collection
          </h2>

          <p className="mt-2 text-sm text-gray-500">
            Discover a wide range of products for your everyday needs.
          </p>
        </div>
      </div>

      {/* Filters */}
      <ProductFilters mode="products" />

      {Object.values(detailErrors).length > 0 && offers.some((p) => detailErrors[String(p.id)]) && (
        <p className="text-center text-red-500">Some product details could not be loaded.</p>
      )}
      {/* LOADING */}
      {loading ? (
        <div className="py-20 text-center text-gray-500">
          Loading products...
        </div>
      ) : error ? (
        <div className="py-20 text-center text-red-500">
          {error}
        </div>
      ) : offers.length > 0 ? (
        <>
          {/* Products Grid */}
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 sm:gap-5 lg:grid-cols-6">

            {currentOffers.map((product) => (
              <ProductCard
                key={product.id}
                product={product}
              />
            ))}

          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="mt-12 flex flex-wrap items-center justify-center gap-2">

              <button
                onClick={() => changePage(validPage - 1)}
                disabled={validPage === 1}
                className="flex h-10 cursor-pointer items-center gap-1 rounded-xl border border-gray-200 px-3 text-sm font-semibold text-gray-700 transition hover:border-emerald-600 hover:bg-emerald-600 hover:text-white disabled:cursor-not-allowed disabled:opacity-40"
              >
                <ChevronLeft size={17} />
                <span className="hidden sm:inline">Previous</span>
              </button>

              {Array.from(
                { length: totalPages },
                (_, index) => index + 1
              ).map((page) => (
                <button
                  key={page}
                  onClick={() => changePage(page)}
                  className={`h-10 w-10 cursor-pointer rounded-xl text-sm font-bold transition ${
                    validPage === page
                      ? "bg-[#0B2E26] text-white shadow-md"
                      : "border border-gray-200 text-gray-700 hover:border-emerald-600 hover:text-emerald-600"
                  }`}
                >
                  {page}
                </button>
              ))}

              <button
                onClick={() => changePage(validPage + 1)}
                disabled={validPage === totalPages}
                className="flex h-10 cursor-pointer items-center gap-1 rounded-xl border border-gray-200 px-3 text-sm font-semibold text-gray-700 transition hover:border-emerald-600 hover:bg-emerald-600 hover:text-white disabled:cursor-not-allowed disabled:opacity-40"
              >
                <span className="hidden sm:inline">Next</span>
                <ChevronRight size={17} />
              </button>

            </div>
          )}

          {/* Products Count */}
          <p className="mt-4 text-center text-sm text-gray-400">
            Showing {startIndex + 1} -{" "}
            {Math.min(
              startIndex + limit,
              displayTotal
            )}{" "}
            of {displayTotal} products
          </p>
        </>
      ) : (

        /* EMPTY STATE */
        <div className="mx-3 rounded-xl border border-gray-200 bg-white py-20 text-center sm:mx-5 lg:mx-10">

          <Package
            size={38}
            className="mx-auto text-gray-300"
          />

          <h3 className="mt-4 text-lg font-bold text-gray-900">
            No Products Found
          </h3>

          <p className="mt-2 text-sm text-gray-500">
            Try changing your filters to find more products.
          </p>

        </div>
      )}

    </section>
  );
};

export default SpecialOffers;