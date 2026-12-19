
import { ShoppingCart, Heart } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { useDispatch } from "react-redux";
import { selectCategory } from "../redux/slace/Product";
import { addToCart } from "../redux/slace/Cart";
import { showToast } from "../utils/toast";

const ProductCard = ({ offer }) => {
  const navigate = useNavigate();
  const dispatch = useDispatch();

  if (!offer) return null;

  const productId = offer._id ?? offer.id;
  const hasProductId =
    productId !== undefined &&
    productId !== null &&
    String(productId).trim() !== "";
  const productUrl = hasProductId
    ? `/product/${encodeURIComponent(String(productId).trim())}`
    : null;

  const handleCardClick = (e) => {
    if (!productUrl) return;
    if (e.target.closest("a, button")) return;
    navigate(productUrl);
  };

  const handleCategoryClick = (e) => {
    e.stopPropagation();
    if (!offer.category) return;
    dispatch(selectCategory(offer.category));
    navigate("/products", { state: { selectedCategory: offer.category } });
  };

  const handleAddToCart = (e) => {
    e.stopPropagation();
    const stockValue =
      offer.stock ?? offer.countInStock ?? offer.quantityInStock;
    const isOutOfStock =
      stockValue !== undefined &&
      stockValue !== null &&
      Number.isFinite(Number(stockValue)) &&
      Number(stockValue) <= 0;

    if (isOutOfStock) {
      showToast(`${offer.name || "Product"} is out of stock.`, "error");
      return;
    }

    dispatch(addToCart(offer));
    showToast(`${offer.name || "Product"} added to cart!`, "success");
  };

  return (
    <div
      onClick={handleCardClick}
      className="group cursor-pointer overflow-hidden rounded-2xl border border-gray-100 bg-white transition duration-300 hover:-translate-y-1 hover:shadow-xl"
    >
      {/* Image */}
      <div className="relative overflow-hidden">
        {productUrl ? (
          <Link to={productUrl} className="block cursor-pointer">
            <img
              src={offer.image}
              alt={offer.name}
              loading="lazy"
              className="h-40 w-full object-cover transition duration-500 group-hover:scale-105 sm:h-52"
            />
          </Link>
        ) : (
          <img
            src={offer.image}
            alt={offer.name}
            loading="lazy"
            className="h-40 w-full object-cover transition duration-500 group-hover:scale-105 sm:h-52"
          />
        )}

        <span className="pointer-events-none absolute left-2 top-2 rounded-lg bg-emerald-600 px-2.5 py-1.5 text-xs font-bold text-white sm:left-3 sm:top-3">
          -{offer.discount ?? 0}%
        </span>

        {/* Wishlist Icon */}
        <button
          type="button"
          onClick={(e) => e.stopPropagation()}
          className="absolute right-2 top-2 flex h-9 w-9 cursor-pointer items-center justify-center rounded-full bg-white shadow-md transition hover:bg-emerald-50 sm:right-3 sm:top-3"
          aria-label="Add to wishlist"
        >
          <Heart size={18} className="text-gray-600 transition hover:text-red-500" />
        </button>
      </div>

      {/* Content */}
      <div className="p-3 sm:p-4">
        {offer.category && (
          <button
            type="button"
            onClick={handleCategoryClick}
            className="mb-1 block cursor-pointer text-left text-xs font-semibold text-emerald-600 transition hover:underline"
          >
            {offer.category}
          </button>
        )}

        {productUrl ? (
          <Link to={productUrl} className="block cursor-pointer">
            <h3 className="truncate text-sm font-bold text-gray-900 sm:text-base">
              {offer.name}
            </h3>
          </Link>
        ) : (
          <h3 className="truncate text-sm font-bold text-gray-900 sm:text-base">
            {offer.name}
          </h3>
        )}

        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="text-base font-extrabold text-gray-900 sm:text-lg">
            {(offer.price ?? 0).toLocaleString()} DA
          </span>

          <span className="text-xs text-gray-400 line-through sm:text-sm">
            {(offer.oldPrice ?? 0).toLocaleString()} DA
          </span>
        </div>

        <button
          type="button"
          onClick={handleAddToCart}
          className="mt-4 flex w-full cursor-pointer items-center justify-center gap-2 rounded-xl bg-[#0B2E26] py-2.5 text-xs font-bold text-white transition hover:bg-emerald-600 sm:py-3 sm:text-sm"
        >
          <ShoppingCart size={16} />
          Add to Cart
        </button>
      </div>
    </div>
  );
};

export default ProductCard;
