
import { useEffect } from "react";
import { useDispatch } from "react-redux";
import {
  ShoppingBag,

  Package,
} from "lucide-react";

import ProductsSection from "../src/components/ProductsSection";
import { resetFilters } from "../src/redux/slace/Product";

export default function Products() {
  const dispatch = useDispatch();

  useEffect(() => {
    dispatch(resetFilters());

    return () => {
      dispatch(resetFilters());
    };
  }, [dispatch]);

  return (
    <main className="min-h-screen w-full bg-white">

      {/* HERO SECTION */}
      <section className="relative w-full overflow-hidden bg-[#002d22] text-white">

        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_75%_50%,rgba(0,180,110,0.25),transparent_55%)]" />

        <div className="absolute right-[-60px] top-[-80px] h-[250px] w-[250px] rounded-full border-[20px] border-emerald-500/10 sm:right-[5%] sm:h-[350px] sm:w-[350px] lg:right-[10%] lg:top-[-100px] lg:h-[450px] lg:w-[450px] lg:border-[30px]" />

        <div className="absolute bottom-[-120px] left-[-20%] h-[220px] w-[450px] rounded-full bg-emerald-500/10 blur-3xl sm:left-[10%] lg:bottom-[-180px] lg:left-[20%] lg:h-[300px] lg:w-[700px]" />

        <div className="relative flex min-h-[480px] w-full flex-col items-center justify-center gap-8 px-5 py-12 sm:px-8 md:flex-row md:gap-28 md:px-10 md:py-10">

          {/* LEFT CONTENT */}
          <div className="z-10 w-full text-center md:w-[60%] md:text-left">

            <div className="mb-4 inline-flex items-center gap-2 rounded-full bg-emerald-600/40 px-3 py-1.5 text-xs font-semibold sm:px-4 sm:py-2 sm:text-sm">
              <ShoppingBag size={16} />
              Explore Our Collection
            </div>

            <h1 className="text-3xl font-extrabold leading-[1.1] tracking-tight min-[400px]:text-4xl sm:text-5xl xl:text-6xl">
              Discover All Our
              <span className="block text-[#50e65e]">
                Products!
              </span>
            </h1>

            <p className="mx-auto mt-4 max-w-[460px] text-sm leading-6 text-gray-300 sm:text-base md:mx-0">
              Explore our complete collection of quality products.
              Find everything you need at DzShopi and enjoy
              a simple shopping experience.
            </p>

            <div className="mt-6 inline-flex items-center gap-2 rounded-full border border-emerald-400/20 bg-emerald-500/10 px-4 py-2 text-sm font-semibold text-emerald-300">
              <Package size={17} />
              Quality Products & Best Prices
            </div>

          </div>

          {/* RIGHT CONTENT */}
          <div className="relative z-10 flex h-48 w-48 shrink-0 items-center justify-center rounded-full border border-emerald-400/20 bg-emerald-500/10 sm:h-56 sm:w-56 lg:h-64 lg:w-64">

            <div className="absolute inset-3 rounded-full border border-dashed border-emerald-400/30" />

            <div className="text-center">
              <ShoppingBag
                size={45}
                className="mx-auto text-[#50e65e]"
              />

              <p className="mt-3 text-4xl font-black text-white sm:text-5xl">
                SHOP
              </p>

              <p className="mt-1 text-sm font-semibold text-emerald-300">
                Everything You Need
              </p>
            </div>

            <div className="absolute -right-2 top-5 rounded-full bg-[#50e65e] px-3 py-2 text-xs font-black text-[#002d22] shadow-lg">
              NEW
            </div>

          </div>
        </div>
      </section>

      {/* PRODUCTS SECTION */}
      <section className="w-full bg-white py-12">


        <ProductsSection/>

      </section>
    </main>
  );
}
