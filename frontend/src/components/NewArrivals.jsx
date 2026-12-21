
import { useRef, useEffect } from "react";
import {
  ChevronLeft,
  ChevronRight,
  ArrowRight,
  Sparkles,
} from "lucide-react";
import { useSelector, useDispatch } from "react-redux";
import { fetchNewArrivals, fetchProductDetails } from "../redux/slace/Product";
import ProductCard from "./ProductCard";

const NewArrivals = () => {
  const sliderRef = useRef(null);
  const dispatch = useDispatch();
  const status = useSelector((state) => state.Product.detailStatus);
  const { AllNewArrivals, arrivalsLoading, arrivalsError } = useSelector((state) => state.Product);
  useEffect(() => { dispatch(fetchNewArrivals()); }, [dispatch]);
  useEffect(() => {
    AllNewArrivals.forEach((p) => {
      if (!status[String(p.id)] && !p.variants.length) dispatch(fetchProductDetails(p.id));
    });
  }, [dispatch, AllNewArrivals, status]);

  const rawNewArrivals = useSelector(
    (state) => state?.Product?.NewArrivalsProducts
  );
  const newArrivals = Array.isArray(rawNewArrivals) ? rawNewArrivals : [];

  const scroll = (direction) => {
    if (sliderRef.current) {
      sliderRef.current.scrollBy({
        left: direction === "left" ? -300 : 300,
        behavior: "smooth",
      });
    }
  };

  return (
    <section className="w-full bg-white py-12">
      <div className="w-full px-4 sm:px-6 lg:px-8">

        {/* Header */}
        <div className="mb-8 flex items-end justify-between gap-4">
          <div>
            <div className="mb-2 flex items-center gap-2">
              <Sparkles size={18} className="text-emerald-600" />

              <span className="text-sm font-bold uppercase tracking-wider text-emerald-600">
                Fresh From Our Store
              </span>
            </div>

            <h2 className="text-2xl font-extrabold text-gray-900 sm:text-3xl">
              New Arrivals
            </h2>

            <p className="mt-2 text-sm text-gray-500">
              Explore our latest products and discover what's new.
            </p>
          </div>

          {/* Navigation */}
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
        </div>

        {arrivalsError && <p className="text-red-500">{arrivalsError}</p>}
        {arrivalsLoading && <p>Loading new arrivals...</p>}
        {/* Products Slider */}
        {newArrivals.length > 0 ? (
          <div
            ref={sliderRef}
            className="flex w-full snap-x snap-mandatory gap-5 overflow-x-auto scroll-smooth pb-5 scrollbar-hide"
          >
            {newArrivals.map((product) => (
              <div
                key={product.id}
                className="w-[220px] flex-none snap-start sm:w-[250px] lg:w-[270px]"
              >
                <ProductCard product={product} />
              </div>
            ))}
          </div>
        ) : (
          /* Empty State */
          <div className="rounded-xl border border-gray-200 bg-white py-16 text-center">
            <Sparkles
              size={38}
              className="mx-auto text-gray-300"
            />

            <h3 className="mt-4 text-lg font-bold text-gray-900">
              No New Arrivals
            </h3>

            <p className="mt-2 text-sm text-gray-500">
              New products will appear here soon.
            </p>
          </div>
        )}

        {/* View All */}
        <div className="mt-8 flex justify-center">
          <button className="flex cursor-pointer items-center gap-2 rounded-xl border border-[#0B2E26] px-7 py-3 text-sm font-bold text-[#0B2E26] transition hover:bg-[#0B2E26] hover:text-white">
            View All New Arrivals
            <ArrowRight size={17} />
          </button>
        </div>

      </div>
    </section>
  );
};

export default NewArrivals;
