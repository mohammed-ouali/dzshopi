
import { ShoppingCart } from "lucide-react";

const ProductCard = ({ offer }) => {
  return (
    <div
      className="group overflow-hidden rounded-2xl border border-gray-100 bg-white transition duration-300 hover:-translate-y-1 hover:shadow-xl"
    >
      {/* Image */}
      <div className="relative overflow-hidden">
        <img
          src={offer.image}
          alt={offer.name}
          loading="lazy"
          className="h-40 w-full object-cover transition duration-500 group-hover:scale-105 sm:h-52"
        />

        <span className="absolute left-2 top-2 rounded-lg bg-emerald-600 px-2.5 py-1.5 text-xs font-bold text-white sm:left-3 sm:top-3">
          -{offer.discount}%
        </span>
      </div>

      {/* Content */}
      <div className="p-3 sm:p-4">
        <p className="mb-1 text-xs font-semibold text-emerald-600">
          {offer.category}
        </p>

        <h3 className="truncate text-sm font-bold text-gray-900 sm:text-base">
          {offer.name}
        </h3>

        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="text-base font-extrabold text-gray-900 sm:text-lg">
            {offer.price.toLocaleString()} DA
          </span>

          <span className="text-xs text-gray-400 line-through sm:text-sm">
            {offer.oldPrice.toLocaleString()} DA
          </span>
        </div>

        <button className="mt-4 flex w-full cursor-pointer items-center justify-center gap-2 rounded-xl bg-[#0B2E26] py-2.5 text-xs font-bold text-white transition hover:bg-emerald-600 sm:py-3 sm:text-sm">
          <ShoppingCart size={16} />
          Add to Cart
        </button>
      </div>
    </div>
  );
};

export default ProductCard;
