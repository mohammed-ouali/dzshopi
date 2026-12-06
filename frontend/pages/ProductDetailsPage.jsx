
import { useState } from "react";
import { useSelector, useDispatch } from "react-redux";
import { Link, useNavigate, useParams } from "react-router-dom";
import { selectCategory } from "../src/redux/slace/Product";

import {
  Heart,
  Minus,
  Plus,
  ShoppingBag,
  Star,
  Truck,
  ShieldCheck,
  RotateCcw,
  Check,
  ChevronRight,
} from "lucide-react";

import ProductCard from "../src/components/ProductCard";

export default function ProductDetailsPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const dispatch = useDispatch();

  // Redux Products
  const rawProducts = useSelector(
    (state) => state?.Product?.Allproducts
  );

  const isLoading = useSelector(
    (state) => Boolean(state?.Product?.loading)
  );

  const products = Array.isArray(rawProducts) ? rawProducts : [];

  // Current Product
  const product = products.find(
    (p) => String(p._id ?? p.id) === String(id)
  );

  // Wishlist
  const wishlist = useSelector(
    (state) => state?.Wishlist?.items || []
  );

  // Local States
  const [prevId, setPrevId] = useState(id);
  const [activeImage, setActiveImage] = useState(0);
  const [quantity, setQuantity] = useState(1);
  const [color, setColor] = useState("");
  const [size, setSize] = useState("");
  const [localWishlist, setLocalWishlist] = useState({});
  const [cartMessage, setCartMessage] = useState("");

  // Reset when product changes
  if (prevId !== id) {
    setPrevId(id);
    setActiveImage(0);
    setQuantity(1);
    setColor("");
    setSize("");
    setCartMessage("");
  }

  // Loading
  if (isLoading || rawProducts === undefined) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="text-center">
          <div className="mx-auto h-12 w-12 animate-spin rounded-full border-4 border-gray-200 border-t-[#00A86B]" />

          <p className="mt-4 text-sm font-medium text-[#0B2E26]">
            Loading product details...
          </p>
        </div>
      </div>
    );
  }

  // Product Not Found
  if (!product) {
    return (
      <div className="flex min-h-[60vh] flex-col items-center justify-center px-4 text-center">
        <ShoppingBag size={55} className="text-gray-300" />

        <h1 className="mt-5 text-3xl font-bold text-[#0B2E26]">
          Product Not Found
        </h1>

        <p className="mt-3 text-sm text-gray-500">
          The product you are looking for does not exist.
        </p>

        <button
          type="button"
          onClick={() => navigate("/products")}
          className="mt-6 rounded-full bg-[#0B2E26] px-8 py-3 text-sm font-semibold text-white transition hover:bg-[#00A86B]"
        >
          Explore Products
        </button>
      </div>
    );
  }

  // Product Data
  const productId = product._id ?? product.id;

  const images =
    Array.isArray(product.images) && product.images.length > 0
      ? product.images
          .map((image) =>
            typeof image === "string"
              ? image
              : image?.url || image?.image
          )
          .filter(Boolean)
      : product.image
        ? [
            typeof product.image === "string"
              ? product.image
              : product.image?.url,
          ].filter(Boolean)
        : [];

  const displayImages =
    images.length > 0
      ? images
      : ["https://placehold.co/600x600?text=Product"];

  const colors = Array.isArray(product.colors)
    ? product.colors
    : [];

  const sizes = Array.isArray(product.sizes)
    ? product.sizes
    : [];

  const stock = Number(
    product.stock ?? product.quantity ?? 99
  );

  const originalPrice =
    product.oldPrice ?? product.originalPrice;

  // Wishlist Status
  const isInStoreWishlist = wishlist.some(
    (item) =>
      String(
        item?._id ??
          item?.id ??
          item?.productId ??
          item
      ) === String(productId)
  );

  const isLiked =
    localWishlist[productId] ?? isInStoreWishlist;

  // Format Price
  const formatPrice = (price) =>
    `${Number(price || 0).toLocaleString("en-US")} DA`;

  // Add To Cart
  const handleAddToCart = () => {
    if (stock <= 0) return false;

    if (colors.length > 0 && !color) {
      alert("Please select a color");
      return false;
    }

    if (sizes.length > 0 && !size) {
      alert("Please select a size");
      return false;
    }

    setCartMessage(
      `${quantity} × ${product.name || product.title} added to cart!`
    );

    return true;
  };

  // Wishlist
  const handleWishlist = () => {
    setLocalWishlist((prev) => ({
      ...prev,
      [productId]: !(prev[productId] ?? isInStoreWishlist),
    }));
  };

  // Related Products
  const currentCategory =
    typeof product.category === "object"
      ? product.category?.name
      : product.category;

  const relatedProducts = products
    .filter(
      (p) => String(p._id ?? p.id) !== String(productId)
    )
    .filter((p) => {
      const itemCategory =
        typeof p.category === "object"
          ? p.category?.name
          : p.category;

      return itemCategory === currentCategory;
    })
    .slice(0, 4);

  const ratingValue = Number(product.rating || 0);

  return (
    <main className="min-h-screen bg-white pb-20 text-[#0B2E26]">
      <div className="mx-auto max-w-[1250px] px-4 py-8 sm:px-6 lg:px-8">

        {/* Breadcrumb */}
        <div className="mb-8 flex flex-wrap items-center gap-2 text-xs font-medium text-gray-400">
          <Link
            to="/"
            className="transition hover:text-[#00A86B]"
          >
            Home
          </Link>

          <ChevronRight size={14} />

          <Link
            to="/products"
            className="transition hover:text-[#00A86B]"
          >
            Products
          </Link>

          <ChevronRight size={14} />

          <span className="max-w-[180px] truncate text-[#00A86B]">
            {product.name || product.title}
          </span>
        </div>

        {/* Main Product Section */}
        <section className="grid grid-cols-1 gap-10 lg:grid-cols-2 lg:gap-16">

          {/* Product Images */}
          <div className="flex flex-col-reverse gap-4 sm:flex-row">

            {/* Thumbnails */}
            <div className="flex gap-3 overflow-x-auto sm:w-[90px] sm:shrink-0 sm:flex-col sm:overflow-y-auto">
              {displayImages.map((image, index) => (
                <button
                  key={index}
                  type="button"
                  onClick={() => setActiveImage(index)}
                  className={`h-20 w-20 shrink-0 overflow-hidden rounded-2xl border-2 bg-[#F7F9F8] transition sm:h-[85px] sm:w-full ${
                    activeImage === index
                      ? "border-[#00A86B]"
                      : "border-transparent hover:border-gray-300"
                  }`}
                >
                  <img
                    src={image}
                    alt={product.name || "Product"}
                    onError={(e) => {
                      e.currentTarget.src =
                        "https://placehold.co/300x300?text=Product";
                    }}
                    className="h-full w-full object-contain p-2"
                  />
                </button>
              ))}
            </div>

            {/* Main Image */}
            <div className="group relative aspect-square w-full overflow-hidden rounded-[28px] bg-[#F7F9F8]">

              <button
                type="button"
                onClick={handleWishlist}
                aria-label="Add to wishlist"
                className="absolute right-5 top-5 z-10 flex h-11 w-11 items-center justify-center rounded-full bg-white shadow-sm transition hover:scale-110"
              >
                <Heart
                  size={20}
                  className={
                    isLiked
                      ? "fill-red-500 text-red-500"
                      : "text-[#0B2E26]"
                  }
                />
              </button>

              <img
                src={displayImages[activeImage] || displayImages[0]}
                alt={product.name || "Product"}
                onError={(e) => {
                  e.currentTarget.src =
                    "https://placehold.co/600x600?text=Product";
                }}
                className="h-full w-full object-contain p-8 transition duration-500 group-hover:scale-105 sm:p-12"
              />
            </div>
          </div>

          {/* Product Information */}
          <div className="flex flex-col">

            {/* Category */}
            {currentCategory ? (
              <Link
                to="/products"
                state={{ selectedCategory: currentCategory }}
                onClick={() => dispatch(selectCategory(currentCategory))}
                className="w-fit cursor-pointer text-xs font-bold uppercase tracking-[2px] text-[#00A86B] transition hover:underline"
              >
                {currentCategory}
              </Link>
            ) : (
              <p className="text-xs font-bold uppercase tracking-[2px] text-[#00A86B]">
                DzShopi Products
              </p>
            )}

            {/* Name */}
            <h1 className="mt-4 text-3xl font-bold leading-tight tracking-tight sm:text-4xl">
              {product.name || product.title}
            </h1>

            {/* Rating */}
            <div className="mt-5 flex flex-wrap items-center gap-3">
              <div className="flex items-center gap-1">
                {[1, 2, 3, 4, 5].map((star) => (
                  <Star
                    key={star}
                    size={17}
                    className={
                      star <= Math.round(ratingValue)
                        ? "fill-yellow-400 text-yellow-400"
                        : "text-gray-300"
                    }
                  />
                ))}
              </div>

              <span className="text-sm font-semibold">
                {ratingValue.toFixed(1)}
              </span>

              <span className="text-sm text-gray-400">
                ({product.reviews ?? 0} Reviews)
              </span>
            </div>

            {/* Price */}
            <div className="mt-7 flex flex-wrap items-center gap-4 border-b border-gray-100 pb-7">
              <span className="text-3xl font-bold text-[#0B2E26] sm:text-4xl">
                {formatPrice(product.price)}
              </span>

              {originalPrice && (
                <span className="text-lg text-gray-400 line-through">
                  {formatPrice(originalPrice)}
                </span>
              )}

              {originalPrice &&
                Number(originalPrice) > Number(product.price) && (
                  <span className="rounded-full bg-[#E8F5EF] px-3 py-1.5 text-xs font-bold text-[#00A86B]">
                    {Math.round(
                      ((Number(originalPrice) -
                        Number(product.price)) /
                        Number(originalPrice)) *
                        100
                    )}
                    % OFF
                  </span>
                )}
            </div>

            {/* Description */}
            <div className="mt-7">
              <h2 className="text-lg font-bold">
                Product Description
              </h2>

              <p className="mt-3 text-sm leading-7 text-gray-500">
                {product.description ||
                  "No description available for this product."}
              </p>
            </div>

            {/* Colors */}
            {colors.length > 0 && (
              <div className="mt-7">
                <h3 className="text-sm font-bold">
                  Select Color

                  {color && (
                    <span className="ml-2 font-normal text-[#00A86B]">
                      ({color})
                    </span>
                  )}
                </h3>

                <div className="mt-3 flex flex-wrap gap-3">
                  {colors.map((c, index) => {
                    const value =
                      typeof c === "object"
                        ? c.name || c.value
                        : c;

                    return (
                      <button
                        key={index}
                        type="button"
                        onClick={() => setColor(value)}
                        className={`rounded-xl border px-5 py-2.5 text-sm font-medium transition ${
                          color === value
                            ? "border-[#00A86B] bg-[#E8F5EF] text-[#00A86B]"
                            : "border-gray-200 text-gray-600 hover:border-[#00A86B]"
                        }`}
                      >
                        {value}

                        {color === value && (
                          <Check
                            size={14}
                            className="ml-2 inline"
                          />
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Sizes */}
            {sizes.length > 0 && (
              <div className="mt-7">
                <h3 className="text-sm font-bold">
                  Select Size
                </h3>

                <div className="mt-3 flex flex-wrap gap-3">
                  {sizes.map((s, index) => {
                    const sizeValue =
                      typeof s === "object" ? s.name : s;

                    return (
                      <button
                        key={index}
                        type="button"
                        onClick={() => setSize(sizeValue)}
                        className={`flex h-11 min-w-11 items-center justify-center rounded-xl border px-4 text-sm font-semibold transition ${
                          size === sizeValue
                            ? "border-[#0B2E26] bg-[#0B2E26] text-white"
                            : "border-gray-200 text-gray-600 hover:border-[#0B2E26]"
                        }`}
                      >
                        {sizeValue}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Quantity */}
            <div className="mt-7">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold">
                  Quantity
                </h3>

                <span
                  className={`text-xs font-semibold ${
                    stock > 0
                      ? "text-[#00A86B]"
                      : "text-red-500"
                  }`}
                >
                  {stock > 0
                    ? `${stock} Available`
                    : "Out of Stock"}
                </span>
              </div>

              <div className="mt-3 flex w-fit items-center gap-5 rounded-full border border-gray-200 p-1.5">
                <button
                  type="button"
                  disabled={quantity <= 1}
                  onClick={() =>
                    setQuantity((q) => Math.max(1, q - 1))
                  }
                  className="flex h-9 w-9 items-center justify-center rounded-full bg-[#F4F7F5] transition hover:bg-[#E8F5EF] disabled:opacity-40"
                >
                  <Minus size={15} />
                </button>

                <span className="min-w-5 text-center text-sm font-bold">
                  {quantity}
                </span>

                <button
                  type="button"
                  disabled={quantity >= stock}
                  onClick={() =>
                    setQuantity((q) => Math.min(stock, q + 1))
                  }
                  className="flex h-9 w-9 items-center justify-center rounded-full bg-[#F4F7F5] transition hover:bg-[#E8F5EF] disabled:opacity-40"
                >
                  <Plus size={15} />
                </button>
              </div>
            </div>

            {/* Buttons */}
            <div className="mt-8 grid grid-cols-1 gap-3 sm:grid-cols-2">
              <button
                type="button"
                disabled={stock <= 0}
                onClick={handleAddToCart}
                className="flex h-14 items-center justify-center gap-3 rounded-full bg-[#E8F5EF] text-sm font-bold text-[#0B2E26] transition hover:bg-[#D4EBDD] disabled:cursor-not-allowed disabled:opacity-50"
              >
                <ShoppingBag size={19} />
                Add To Cart
              </button>

              <button
                type="button"
                disabled={stock <= 0}
                onClick={() => {
                  if (handleAddToCart()) {
                    navigate("/cart");
                  }
                }}
                className="flex h-14 items-center justify-center gap-3 rounded-full bg-[#0B2E26] text-sm font-bold text-white transition hover:bg-[#00A86B] disabled:cursor-not-allowed disabled:opacity-50"
              >
                Buy Now
                <ChevronRight size={18} />
              </button>
            </div>

            {/* Cart Message */}
            {cartMessage && (
              <div className="mt-4 rounded-xl bg-[#E8F5EF] p-4 text-sm font-medium text-[#00A86B]">
                <Check size={17} className="mr-2 inline" />
                {cartMessage}
              </div>
            )}

            {/* Wishlist */}
            <button
              type="button"
              onClick={handleWishlist}
              className="mt-5 flex items-center justify-center gap-2 text-sm font-semibold text-gray-500 transition hover:text-red-500 sm:justify-start"
            >
              <Heart
                size={18}
                className={
                  isLiked ? "fill-red-500 text-red-500" : ""
                }
              />

              {isLiked
                ? "Remove From Wishlist"
                : "Add To Wishlist"}
            </button>

            {/* Services */}
            <div className="mt-9 grid grid-cols-3 gap-3 border-t border-gray-100 pt-7">
              <div className="text-center">
                <Truck
                  className="mx-auto text-[#00A86B]"
                  size={23}
                />

                <p className="mt-2 text-[11px] font-bold sm:text-xs">
                  Fast Delivery
                </p>

                <p className="mt-1 text-[10px] text-gray-400">
                  Across Algeria
                </p>
              </div>

              <div className="text-center">
                <ShieldCheck
                  className="mx-auto text-[#00A86B]"
                  size={23}
                />

                <p className="mt-2 text-[11px] font-bold sm:text-xs">
                  Secure Payment
                </p>

                <p className="mt-1 text-[10px] text-gray-400">
                  Safe & Protected
                </p>
              </div>

              <div className="text-center">
                <RotateCcw
                  className="mx-auto text-[#00A86B]"
                  size={23}
                />

                <p className="mt-2 text-[11px] font-bold sm:text-xs">
                  Easy Returns
                </p>

                <p className="mt-1 text-[10px] text-gray-400">
                  Customer Support
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* Related Products */}
        {relatedProducts.length > 0 && (
          <section className="mt-24">
            <div className="flex items-end justify-between border-b border-gray-100 pb-5">
              <div>
                <p className="text-xs font-bold uppercase tracking-[2px] text-[#00A86B]">
                  You May Also Like
                </p>

                <h2 className="mt-2 text-2xl font-bold text-[#0B2E26] sm:text-3xl">
                  Related Products
                </h2>

                <p className="mt-2 text-sm text-gray-400">
                  Discover more products you might love.
                </p>
              </div>

              <Link
                to="/products"
                className="hidden text-sm font-semibold text-[#00A86B] transition hover:text-[#0B2E26] sm:block"
              >
                View All Products →
              </Link>
            </div>

            <div className="mt-8 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
              {relatedProducts.map((item) => (
                <ProductCard
                  key={item._id ?? item.id}
                  offer={item}
                />
              ))}
            </div>

            <Link
              to="/products"
              className="mt-8 block text-center text-sm font-semibold text-[#00A86B] sm:hidden"
            >
              View All Products →
            </Link>
          </section>
        )}
      </div>
    </main>
  );
}
