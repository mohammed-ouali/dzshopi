
import { useRef } from "react";
import {
  ChevronLeft,
  ChevronRight,
  ArrowRight,
  Zap,
} from "lucide-react";
import { useSelector } from "react-redux";
import ProductCard from "./ProductCard";

const SpecialOffers = () => {
  const sliderRef = useRef(null);

  const rawOffers = useSelector(
    (state) => state?.Product?.AllBestDeals
  );
  const offers = Array.isArray(rawOffers) ? rawOffers : [];

  const scroll = (direction) => {
    if (sliderRef.current) {
      sliderRef.current.scrollBy({
        left: direction === "left" ? -300 : 300,
        behavior: "smooth",
      });
    }
  };

  return (
    <section className="w-full bg-white pt-10">
      <div className="w-full px-4 sm:px-6 lg:px-8">

        {/* Header */}
        <div className="mb-8 flex items-end justify-between gap-4">
          <div>
            <div className="mb-2 flex items-center gap-2">
              <Zap size={18} className="text-emerald-600" />

              <span className="text-sm font-bold uppercase tracking-wider text-emerald-600">
                Don't Miss Out
              </span>
            </div>

            <h2 className="text-2xl font-extrabold text-gray-900 sm:text-3xl">
              Special Offers
            </h2>

            <p className="mt-2 text-sm text-gray-500">
              Discover amazing deals and save more on your favorite products.
            </p>
          </div>

          {/* Navigation */}
          {offers.length > 0 && (
            <div className="flex shrink-0 items-center gap-2">
              <button
                onClick={() => scroll("left")}
                className="flex h-10 w-10 cursor-pointer items-center justify-center rounded-xl border border-gray-200 text-gray-700 transition hover:bg-[#0B2E26] hover:text-white"
              >
                <ChevronLeft size={20} />
              </button>

              <button
                onClick={() => scroll("right")}
                className="flex h-10 w-10 cursor-pointer items-center justify-center rounded-xl border border-gray-200 text-gray-700 transition hover:bg-[#0B2E26] hover:text-white"
              >
                <ChevronRight size={20} />
              </button>
            </div>
          )}
        </div>

        {/* Products Slider OR Empty State */}
        {offers.length > 0 ? (
          <div
            ref={sliderRef}
            className="flex w-full snap-x snap-mandatory gap-5 overflow-x-auto scroll-smooth pb-5 scrollbar-hide"
          >
            {offers.map((product) => (
              <div
                key={product.id}
                className="w-[80%] min-w-[80%] flex-none snap-start sm:w-[45%] sm:min-w-[45%] lg:w-[31%] lg:min-w-[31%] xl:w-[calc((100%-100px)/6)] xl:min-w-[calc((100%-100px)/6)]"
              >
                <ProductCard product={product} />
              </div>
            ))}
          </div>
        ) : (
          /* Empty State */
          <div className="rounded-xl border border-gray-200 bg-white py-16 text-center">
            <Zap
              size={38}
              className="mx-auto text-gray-300"
            />

            <h3 className="mt-4 text-lg font-bold text-gray-900">
              No Special Offers
            </h3>

            <p className="mt-2 text-sm text-gray-500">
              There are no special offers available right now.
            </p>
          </div>
        )}

        {/* View All */}
        <div className="mt-8 flex justify-center">
          <button className="flex cursor-pointer items-center gap-2 rounded-xl border border-[#0B2E26] px-7 py-3 text-sm font-bold text-[#0B2E26] transition hover:bg-[#0B2E26] hover:text-white">
            View All Offers
            <ArrowRight size={17} />
          </button>
        </div>

      </div>
    </section>
  );
};

export default SpecialOffers;
