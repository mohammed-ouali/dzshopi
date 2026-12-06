
import { useEffect, useState } from "react";
import { useSelector } from "react-redux";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Heart, Minus, Plus, ShoppingBag, Star } from "lucide-react";

export default function ProductDetailsPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const rawProducts = useSelector(
    (state) => state?.Product?.Allproducts
  );
  const isLoading = useSelector(
    (state) => Boolean(state?.Product?.loading)
  );
  const products = Array.isArray(rawProducts) ? rawProducts : [];

  const product = products.find(
    (p) => String(p._id ?? p.id) === String(id)
  );

  const wishlist = useSelector(
    (state) => state?.Wishlist?.items || []
  );

  const [prevId, setPrevId] = useState(id);
  const [activeImage, setActiveImage] = useState(0);
  const [quantity, setQuantity] = useState(1);
  const [color, setColor] = useState("");
  const [size, setSize] = useState("");
  const [localWishlist, setLocalWishlist] = useState({});
  const [cartMessage, setCartMessage] = useState("");

  if (prevId !== id) {
    setPrevId(id);
    setActiveImage(0);
    setQuantity(1);
    setColor("");
    setSize("");
    setCartMessage("");
  }

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, [id]);

  if (isLoading || rawProducts === undefined) {
    return (
      <div className="py-24 text-center">
        <div className="mx-auto h-10 w-10 animate-spin rounded-full border-4 border-gray-200 border-t-[#00A86B]" />
        <p className="mt-4 text-sm font-medium text-[#0B2E26]">
          Loading product details...
        </p>
      </div>
    );
  }

  if (!product) {
    return (
      <div className="py-24 text-center">
        <h1 className="text-2xl font-bold text-[#0B2E26]">
          Product Not Found
        </h1>
        <p className="mt-2 text-sm text-gray-500">
          The product you are looking for does not exist or has been removed.
        </p>
        <div className="mt-5 flex items-center justify-center gap-3">
          <button
            type="button"
            onClick={() => navigate("/")}
            className="cursor-pointer rounded-full bg-[#0B2E26] px-6 py-3 text-sm font-medium text-white transition hover:bg-[#00A86B]"
          >
            Back Home
          </button>
          <button
            type="button"
            onClick={() => navigate("/products")}
            className="cursor-pointer rounded-full border border-[#0B2E26] px-6 py-3 text-sm font-medium text-[#0B2E26] transition hover:bg-[#e8f1ee]"
          >
            All Products
          </button>
        </div>
      </div>
    );
  }

  const productId = product._id ?? product.id;

  const images =
    Array.isArray(product.images) && product.images.length > 0
      ? product.images
      : product.image
        ? [product.image]
        : [];

  const colors = Array.isArray(product.colors) ? product.colors : [];
  const sizes = Array.isArray(product.sizes) ? product.sizes : [];

  const stock = Number(
    product.stock ?? product.quantity ?? 99
  );

  const originalPrice = product.oldPrice ?? product.originalPrice;

  const isInStoreWishlist = wishlist.some(
    (item) =>
      String(item._id ?? item.id ?? item.productId ?? item) ===
      String(productId)
  );
  const isLiked = localWishlist[productId] ?? isInStoreWishlist;

  const handleAddToCart = () => {
    if (stock <= 0) return false;

    if (colors.length && !color) {
      alert("Please select a color");
      return false;
    }

    if (sizes.length && !size) {
      alert("Please select a size");
      return false;
    }

    setCartMessage(
      `${quantity} × ${product.name || product.title} added to cart!`
    );
    return true;
  };

  const handleWishlist = () => {
    setLocalWishlist((prev) => ({
      ...prev,
      [productId]: !(prev[productId] ?? isInStoreWishlist),
    }));
  };

  const formatPrice = (price) =>
    `${Number(price || 0).toLocaleString("en-US")} DA`;

  const relatedProducts = products
    .filter(
      (p) =>
        String(p._id ?? p.id) !== String(productId)
    )
    .filter((p) => p.category === product.category)
    .slice(0, 4);

  const ratingValue = Number(product.rating || 0);

  return (
    <main className="mx-auto max-w-[1080px] px-4 py-10 text-[#0B2E26] sm:px-6">

      <section className="flex flex-col gap-8 lg:flex-row">

        {/* Images */}
        <div className="flex flex-col-reverse gap-3 sm:flex-row lg:flex-1">

          <div className="flex gap-3 overflow-x-auto sm:w-[100px] sm:flex-col">
            {images.map((image, index) => (
              <button
                type="button"
                key={index}
                onClick={() => setActiveImage(index)}
                className={`h-20 w-20 shrink-0 cursor-pointer overflow-hidden rounded-xl border-2 ${
                  activeImage === index
                    ? "border-[#00A86B]"
                    : "border-transparent"
                }`}
              >
                <img
                  src={image}
                  alt={product.name}
                  className="h-full w-full object-cover"
                />
              </button>
            ))}
          </div>

          <div className="aspect-square w-full overflow-hidden rounded-3xl bg-[#f3f3f3]">
            <img
              src={images[activeImage] || "https://placehold.co/600"}
              alt={product.name}
              className="h-full w-full object-contain p-6"
            />
          </div>

        </div>

        {/* Product Info */}
        <div className="lg:w-[405px]">

          <p className="text-xs text-gray-500">
            DzShopi / {product.category?.name || product.category}
          </p>

          <h1 className="mt-3 text-3xl">
            {product.name || product.title}
          </h1>

          <div className="mt-4 flex items-center gap-3">
            <p className="text-3xl font-semibold">
              {formatPrice(product.price)}
            </p>

            {originalPrice && (
              <p className="text-gray-400 line-through">
                {formatPrice(originalPrice)}
              </p>
            )}
          </div>

          {/* Rating */}
          <div className="mt-4 flex items-center gap-2">
            {[1, 2, 3, 4, 5].map((star) => (
              <Star
                key={star}
                size={17}
                className={
                  star <= Math.round(ratingValue)
                    ? "fill-[#0B2E26] text-[#0B2E26]"
                    : "text-gray-300"
                }
              />
            ))}
            <span className="text-sm text-gray-500">
              ({ratingValue}) {product.reviews ?? 0} Reviews
            </span>
          </div>

          {/* Description */}
          <div className="mt-6">
            <h2 className="font-medium">Description</h2>
            <p className="mt-2 text-sm leading-6 text-gray-500">
              {product.description}
            </p>
          </div>

          {/* Colors */}
          {colors.length > 0 && (
            <div className="mt-6">
              <h2 className="font-medium">Available Color</h2>

              <div className="mt-3 flex flex-wrap gap-3">
                {colors.map((c, index) => {
                  const value =
                    typeof c === "object" ? c.name || c.value : c;

                  return (
                    <button
                      type="button"
                      key={index}
                      onClick={() => setColor(value)}
                      className={`cursor-pointer rounded-xl border px-4 py-2 text-sm ${
                        color === value
                          ? "border-[#00A86B] bg-[#e8f1ee]"
                          : "border-gray-200"
                      }`}
                    >
                      {value}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Sizes */}
          {sizes.length > 0 && (
            <div className="mt-6">
              <h2 className="font-medium">Size</h2>

              <div className="mt-3 flex flex-wrap gap-3">
                {sizes.map((s, index) => (
                  <button
                    type="button"
                    key={index}
                    onClick={() => setSize(s)}
                    className={`h-10 min-w-10 cursor-pointer rounded-xl border px-3 text-sm ${
                      size === s
                        ? "border-[#0B2E26] bg-[#0B2E26] text-white"
                        : "border-gray-200"
                    }`}
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Quantity */}
          <div className="mt-6">
            <h2 className="font-medium">Quantity</h2>

            <div className="mt-3 flex items-center gap-4">
              <button
                type="button"
                disabled={quantity <= 1}
                onClick={() => setQuantity(quantity - 1)}
                className="cursor-pointer rounded-xl bg-gray-100 p-2 disabled:cursor-not-allowed disabled:opacity-40"
              >
                <Minus size={16} />
              </button>

              <span>{quantity}</span>

              <button
                type="button"
                disabled={quantity >= stock}
                onClick={() => setQuantity(quantity + 1)}
                className="cursor-pointer rounded-xl bg-gray-100 p-2 disabled:cursor-not-allowed disabled:opacity-40"
              >
                <Plus size={16} />
              </button>
            </div>
          </div>

          {stock <= 0 && (
            <p className="mt-3 text-sm text-red-500">
              Out of Stock
            </p>
          )}

          {/* Buttons */}
          <div className="mt-8 grid grid-cols-2 gap-3">

            <button
              type="button"
              disabled={stock <= 0}
              onClick={handleAddToCart}
              className="flex h-11 cursor-pointer items-center justify-center gap-2 rounded-full bg-[#e8f1ee] text-sm hover:bg-[#d3e6e0] disabled:cursor-not-allowed disabled:opacity-50"
            >
              <ShoppingBag size={17} />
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
              className="h-11 cursor-pointer rounded-full bg-[#0B2E26] text-sm text-white hover:bg-[#00A86B] disabled:cursor-not-allowed disabled:opacity-50"
            >
              Checkout Now
            </button>

          </div>

          {cartMessage && (
            <p className="mt-3 text-xs font-medium text-[#00A86B]">
              {cartMessage}
            </p>
          )}

          {/* Wishlist */}
          <button
            type="button"
            onClick={handleWishlist}
            className="mt-5 flex cursor-pointer items-center gap-2 text-sm"
          >
            <Heart
              size={20}
              className={
                isLiked
                  ? "fill-red-500 text-red-500"
                  : ""
              }
            />
            {isLiked ? "Remove Wishlist" : "Add To Wishlist"}
          </button>

        </div>
      </section>

      {/* Related Products */}
      {relatedProducts.length > 0 && (
        <section className="mt-16">

          <h2 className="text-2xl">
            Related Products
          </h2>

          <div className="mt-6 grid grid-cols-2 gap-4 lg:grid-cols-4">

            {relatedProducts.map((item) => {
              const itemId = item._id ?? item.id;
              return (
                <Link
                  key={itemId}
                  to={`/product/${itemId}`}
                  className="block cursor-pointer"
                >
                  <div className="aspect-[245/300] overflow-hidden rounded-3xl bg-gray-100">
                    <img
                      src={
                        item.images?.[0] ||
                        item.image ||
                        "https://placehold.co/400"
                      }
                      alt={item.name}
                      className="h-full w-full object-contain p-5"
                    />
                  </div>

                  <h3 className="mt-3 truncate text-sm">
                    {item.name || item.title}
                  </h3>

                  <p className="mt-1 font-medium">
                    {formatPrice(item.price)}
                  </p>
                </Link>
              );
            })}

          </div>
        </section>
      )}

    </main>
  );
}
