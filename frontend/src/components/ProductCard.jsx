
import { ShoppingCart, Heart, Package } from "lucide-react";
import { Link } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";

import { addToCart } from "../redux/slace/Cart";
import { getAvailableVariant, getPrice } from "../redux/slace/Product";
import { toggleWishlist } from "../redux/slace/Wishlist";
import { showToast } from "../utils/toast";

const ProductCard = ({ product }) => {
  const dispatch = useDispatch();
  const wishlist = useSelector((state) => state.Wishlist.items);

  if (!product) return null;

  const productId = product.id;

  // IMAGE
  const image =
    product.primary_image?.image_url ||
    [...(product.images || [])]
      .sort((a, b) => a.position - b.position)[0]?.image_url ||
    product.image || "";

  // CATEGORY
  const category =
    product.category?.name ||
    product.category ||
    "Uncategorized";

  const availableVariant = getAvailableVariant(product);
  const price = getPrice(product);
  const totalStock = (product.variants || []).filter((v) => v.is_active !== false)
    .reduce((sum, v) => sum + Math.max(0, Number(v.stock_quantity) || 0), 0);
  const saved = wishlist.some((p) => String(p.id) === String(productId));
  const handleAddToCart = () => {
    if (product.is_active === false || !availableVariant) return;
    dispatch(addToCart({ ...product, productId, variantId: availableVariant.id,
      selectedVariant: availableVariant, price: Number(availableVariant.price),
      stock_quantity: availableVariant.stock_quantity, cartQuantity: 1 }));
    showToast("Product added to cart", "success");
  };
  const handleWishlist = () => {
    dispatch(toggleWishlist(product));
    showToast(saved ? "Removed from wishlist" : "Added to wishlist", "info");
  };

  return (
    <div className="group relative overflow-hidden rounded-2xl border border-gray-100 bg-white transition-all duration-300 hover:-translate-y-1 hover:shadow-xl">

      {/* PRODUCT IMAGE */}
      <div className="relative h-56 overflow-hidden bg-gray-50">

        <Link to={`/product/${productId}`}>
          {image ? (
            <img src={image} alt={product.name || "Product"}
              className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
              onError={(e) => { e.currentTarget.style.visibility = "hidden"; }} />
          ) : (
            <div className="flex h-56 items-center justify-center"><Package size={40} className="text-gray-300" /></div>
          )}
        </Link>

        {/* WISHLIST */}
        <button
          type="button"
          onClick={handleWishlist}
          className="absolute right-3 top-3 flex h-9 w-9 items-center justify-center rounded-full bg-white text-gray-600 shadow-sm transition hover:bg-red-50 hover:text-red-500"
          aria-label="Add to wishlist"
        >
          <Heart size={18} className={saved ? "fill-red-500 text-red-500" : ""} />
        </button>

        {/* ADD TO CART */}
        <button
          type="button"
          onClick={handleAddToCart}
          disabled={!availableVariant || product.is_active === false}
          className="absolute bottom-3 left-3 right-3 flex translate-y-2 items-center justify-center gap-2 rounded-xl bg-[#0B2E26] px-4 py-3 text-sm font-semibold text-white opacity-0 transition-all duration-300 hover:bg-[#00A86B] disabled:cursor-not-allowed disabled:bg-gray-400 group-hover:translate-y-0 group-hover:opacity-100"
        >
          <ShoppingCart size={17} />
          Add to Cart
        </button>
      </div>

      {/* PRODUCT INFORMATION */}
      <div className="p-4">

        <p className="mb-1 text-xs font-medium uppercase tracking-wide text-[#00A86B]">
          {category}
        </p>

        <Link to={`/product/${productId}`}>
          <h3 className="mb-2 line-clamp-2 min-h-10 font-semibold text-gray-800 transition hover:text-[#00A86B]">
            {product.name || "Unnamed Product"}
          </h3>
        </Link>

        {/* PRICE */}
        <div className="flex items-center gap-2">

          {price !== null ? (
            <span className="text-lg font-bold text-[#0B2E26]">
              {price.toLocaleString("en-US")} DA
            </span>
          ) : (
            <span className="text-sm font-medium text-gray-400">
              Price unavailable
            </span>
          )}

        </div>

        {/* STOCK */}
        <p className="mt-2 text-xs text-gray-500">
          {totalStock > 0
            ? `${totalStock} available`
            : "Out of stock"}
        </p>

      </div>
    </div>
  );
};

export default ProductCard;
