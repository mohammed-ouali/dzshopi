
import {
  Tag,
  Zap,
} from "lucide-react";

import { useSelector } from "react-redux";
import ProductFilter from "../src/components/ProductFilter";
import ProductCard from "../src/components/ProductCard";

export default function BestDeals() {


  const filteredProducts =  useSelector(
    (state) => state.Product.BestDealsProducts
  );

  return (
    <main className="min-h-screen w-full bg-white">

      {/* ================= HERO SECTION ================= */}
      <section className="relative w-full overflow-hidden bg-[#002d22] text-white">

        {/* Background Effects */}
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_75%_50%,rgba(0,180,110,0.25),transparent_55%)]" />

        <div className="absolute right-[-60px] top-[-80px] h-[250px] w-[250px] rounded-full border-[20px] border-emerald-500/10 sm:right-[5%] sm:h-[350px] sm:w-[350px] lg:right-[10%] lg:top-[-100px] lg:h-[450px] lg:w-[450px] lg:border-[30px]" />

        <div className="absolute bottom-[-120px] left-[-20%] h-[220px] w-[450px] rotate-[-10deg] rounded-full bg-emerald-500/10 blur-3xl sm:left-[10%] lg:bottom-[-180px] lg:left-[20%] lg:h-[300px] lg:w-[700px]" />

        {/* Main Container */}
        <div className="relative flex min-h-[380px] w-full flex-col items-center justify-center gap-8 px-5 py-12 sm:px-8 md:flex-row md:gap-30 md:px-10 md:py-10">

          {/* Left Content */}
          <div className="z-10 w-full text-center md:w-[60%] md:text-left">

            <div className="mb-4 inline-flex items-center gap-2 rounded-full bg-emerald-600/40 px-3 py-1.5 text-xs font-semibold sm:mb-5 sm:px-4 sm:py-2 sm:text-sm">
              <Tag size={16} />
              Special Offers
            </div>

            <h1 className="text-3xl font-extrabold leading-[1.1] tracking-tight min-[400px]:text-4xl sm:text-5xl xl:text-6xl">
              Discover Our
              <span className="block text-[#50e65e]">
                Best Deals!
              </span>
            </h1>

            <p className="mx-auto mt-4 max-w-[460px] text-sm leading-6 text-gray-300 sm:mt-5 sm:text-base md:mx-0">
              Discover amazing deals and exclusive discounts on
              your favorite products. Shop smarter and save more
              with DzShopi!
            </p>

            <div className="mt-6 inline-flex items-center gap-2 rounded-full border border-emerald-400/20 bg-emerald-500/10 px-4 py-2 text-sm font-semibold text-emerald-300">
              <Zap size={17} />
              Unbeatable Prices & Exclusive Offers
            </div>

          </div>

          {/* Right Content */}
          <div className="relative z-10 flex h-48 w-48 shrink-0 items-center justify-center rounded-full border border-emerald-400/20 bg-emerald-500/10 sm:h-56 sm:w-56 lg:h-64 lg:w-64">

            <div className="absolute inset-3 rounded-full border border-dashed border-emerald-400/30" />

            <div className="text-center">
              <Tag
                size={42}
                className="mx-auto text-[#50e65e]"
              />

              <p className="mt-3 text-4xl font-black text-white sm:text-5xl">
                DEALS
              </p>

              <p className="mt-1 text-sm font-semibold text-emerald-300">
                Special Prices
              </p>
            </div>

            <div className="absolute -right-2 top-5 rounded-full bg-[#50e65e] px-3 py-2 text-xs font-black text-[#002d22] shadow-lg">
              HOT
            </div>

          </div>
        </div>
      </section>

      {/* ================= PRODUCTS SECTION ================= */}
      <section className="w-full bg-white px-0 py-12">

        {/* Section Header */}
        <div className="mb-7 flex flex-col justify-between gap-4 px-4 sm:px-6 lg:flex-row lg:items-end lg:px-10">

          <div>
            <p className="mb-2 text-sm font-bold uppercase tracking-wider text-[#00A86B]">
              Don't Miss Out
            </p>

            <h2 className="text-2xl font-extrabold text-gray-900 md:text-3xl">
              Exclusive Deals
            </h2>

            <p className="mt-2 text-sm text-gray-500">
              Find your favorite products at special prices.
            </p>
          </div>

          <p className="text-sm font-medium text-gray-500">
            {filteredProducts.length} Products Found
          </p>

        </div>

        {/* Filters */}
        <div className="px-3 sm:px-5 lg:px-10">
          <ProductFilter mode="bestDeals" />
        </div>

        {/* PRODUCTS GRID OR EMPTY STATE */}
        {filteredProducts.length > 0 ? (

          <div className="grid w-full grid-cols-2 gap-3 px-3 sm:grid-cols-3 sm:px-5 md:grid-cols-4 lg:grid-cols-5 lg:px-10 xl:grid-cols-7 xl:gap-4">

            {filteredProducts.map((product) => (
              <ProductCard
                key={product.id}
                product={product}
              />
            ))}

          </div>

        ) : (

          /* Empty State */
          <div className="mx-3 rounded-xl border border-gray-200 bg-white py-20 text-center sm:mx-5 lg:mx-10">

            <Tag
              size={38}
              className="mx-auto text-gray-300"
            />

            <h3 className="mt-4 text-lg font-bold text-gray-900">
              No Deals Found
            </h3>

            <p className="mt-2 text-sm text-gray-500">
              Try changing your filters to find more products.
            </p>

          </div>

        )}

      </section>

    </main>
  );
}
