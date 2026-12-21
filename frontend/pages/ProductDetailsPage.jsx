import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";
import {
  ArrowLeft,
  ChevronRight,
  Heart,
  Minus,
  Package,
  PackageX,
  Plus,
  ShieldCheck,
  ShoppingCart,
  Star,
  Truck,
  Check,
} from "lucide-react";

import { addToCart } from "../src/redux/slace/Cart";
import { selectCategory, fetchProductDetails, activeVariants, getSelectedVariant, getVariantPrice } from "../src/redux/slace/Product";
import { toggleWishlist } from "../src/redux/slace/Wishlist";
import ProductCard from "../src/components/ProductCard";
import { showToast } from "../src/utils/toast";

const formatPrice = (price) => {
  const amount = getVariantPrice({ price });
  return amount === null ? "Price unavailable" : `${amount.toLocaleString("en-US")} DA`;
};

const getProductImage = (product) => {
  if (product?.image) return product.image;

  if (typeof product?.images === "string") {
    return product.images;
  }

  if (Array.isArray(product?.images) && product.images.length > 0) {
    const first = product.images[0];
    if (typeof first === "string") return first;
    return first?.url || first?.secure_url || "";
  }

  return "";
};

const getProductId = (product) => product?._id ?? product?.id;

function ProductDetailsContent({ product, relatedProducts }) {
  const dispatch = useDispatch();
  const timerRef = useRef(null);

  const [quantity, setQuantity] = useState(1);
  const [addedToCart, setAddedToCart] = useState(false);
  const wishlist = useSelector((state) => state.Wishlist.items);
  const wishlisted = wishlist.some((p) => String(p.id) === String(product.id));
  const variants = activeVariants(product);
  const [variantId, setVariantId] = useState(null);
  const selectedVariant = getSelectedVariant(product, variantId);
  const images = [product.primary_image, ...(product.images || [])].filter((img, index, all) =>
    img?.image_url && all.findIndex((entry) => entry?.image_url === img.image_url) === index);
  const [imageIndex, setImageIndex] = useState(0);

  useEffect(() => {
    return () => {
      if (timerRef.current) {
        clearTimeout(timerRef.current);
      }
    };
  }, []);

  const image = images[imageIndex]?.image_url || getProductImage(product);
  const name = product.name || product.title || "Product";
  const category =
    typeof product.category === "object"
      ? product.category?.name || ""
      : product.category || "";

  const price = getVariantPrice(selectedVariant);
  const oldPrice = 0;
  const hasDiscount = false;
  const stockCount = selectedVariant ? Math.max(0, Number(selectedVariant.stock_quantity) || 0) : 0;
  const inStock = product.is_active !== false && selectedVariant?.id != null && price !== null && stockCount > 0;

  const rating = Number(product.rating ?? 0);
  const reviews = product.reviews ?? product.numReviews ?? null;

  const handleDecrease = () => {
    setQuantity((prev) => Math.max(1, prev - 1));
  };

  const handleIncrease = () => {
    setQuantity((prev) => {
      if (stockCount !== null) {
        return Math.min(stockCount, prev + 1);
      }
      return prev + 1;
    });
  };

  const handleAddToCart = () => {
    if (!inStock) return;

    dispatch(
      addToCart({
        ...product,
        productId: product.id,
        variantId: selectedVariant.id,
        selectedVariant,
        price,
        stock_quantity: stockCount,
        cartQuantity: quantity,
      })
    );

    showToast(`${name} added to cart!`, "success");

    setAddedToCart(true);
    if (timerRef.current) {
      clearTimeout(timerRef.current);
    }
    timerRef.current = setTimeout(() => {
      setAddedToCart(false);
    }, 2200);
  };

  const handleCategoryClick = () => {
    if (!category) return;
    dispatch(selectCategory({ id: product.category_id, name: category }));
  };

  return (
    <main className="min-h-screen bg-gray-50 px-4 py-8 sm:px-6 lg:px-10">
      <div className="mx-auto max-w-7xl">
        {/* Breadcrumb */}
        <nav
          aria-label="Breadcrumb"
          className="mb-6 flex flex-wrap items-center gap-1.5 text-sm text-gray-500"
        >
          <Link
            to="/"
            className="cursor-pointer transition hover:text-[#00A86B]"
          >
            Home
          </Link>
          <ChevronRight size={15} className="text-gray-400" />
          <Link
            to="/products"
            className="cursor-pointer transition hover:text-[#00A86B]"
          >
            Products
          </Link>
          {category && (
            <>
              <ChevronRight size={15} className="text-gray-400" />
              <Link
                to="/products"
                state={{ selectedCategory: { id: product.category_id, name: category } }}
                onClick={handleCategoryClick}
                className="cursor-pointer transition hover:text-[#00A86B]"
              >
                {category}
              </Link>
            </>
          )}
          <ChevronRight size={15} className="text-gray-400" />
          <span className="truncate font-medium text-[#0B2E26]">{name}</span>
        </nav>

        {/* Product Details Card */}
        <section className="overflow-hidden rounded-2xl border border-gray-100 bg-white shadow-sm">
          <div className="grid grid-cols-1 lg:grid-cols-2">
            {/* Image Column */}
            <div className="relative flex min-h-[320px] items-center justify-center overflow-hidden bg-gray-50 sm:min-h-[440px]">
              {image ? (
                <img
                  src={image}
                  alt={name}
                  className="h-full max-h-[560px] w-full object-cover"
                />
              ) : (
                <Package size={64} className="text-gray-300" />
              )}
              {images.length > 1 && (
                <div className="absolute bottom-3 left-3 right-3 flex gap-2 overflow-auto">
                  {images.map((img, index) => (
                    <button key={img.image_url} type="button" onClick={() => setImageIndex(index)}
                      aria-label={img.alt_text || `View image ${index + 1}`}
                      className={`h-14 w-14 shrink-0 overflow-hidden rounded-lg border-2 ${index === imageIndex ? "border-emerald-500" : "border-white"}`}>
                      <img src={img.image_url} alt={img.alt_text || name} className="h-full w-full object-cover" />
                    </button>
                  ))}
                </div>
              )}

            </div>

            {/* Info Column */}
            <div className="flex flex-col p-6 sm:p-8 lg:p-10">
              {category && (
                <Link
                  to="/products"
                  state={{ selectedCategory: { id: product.category_id, name: category } }}
                  onClick={handleCategoryClick}
                  className="mb-3 inline-block w-fit cursor-pointer rounded-full bg-emerald-50 px-3.5 py-1 text-xs font-bold uppercase tracking-wider text-[#00A86B] transition hover:bg-emerald-100"
                >
                  {category}
                </Link>
              )}

              <h1 className="text-2xl font-extrabold text-[#0B2E26] sm:text-3xl">
                {name}
              </h1>

              {/* Rating & Reviews */}
              {(rating > 0 || reviews !== null) && (
                <div className="mt-3 flex flex-wrap items-center gap-2">
                  <div className="flex items-center gap-0.5">
                    {[1, 2, 3, 4, 5].map((starIndex) => {
                      const filled = starIndex <= Math.round(rating);
                      return (
                        <Star
                          key={starIndex}
                          size={16}
                          className={
                            filled
                              ? "fill-amber-400 text-amber-400"
                              : "text-gray-200"
                          }
                        />
                      );
                    })}
                  </div>
                  {rating > 0 && (
                    <span className="text-sm font-bold text-[#0B2E26]">
                      {rating.toFixed(1)}
                    </span>
                  )}
                  {reviews !== null && (
                    <span className="text-sm text-gray-500">
                      ({reviews} reviews)
                    </span>
                  )}
                </div>
              )}

              {/* Price */}
              <div className="mt-6 flex flex-wrap items-baseline gap-3">
                <span className="text-3xl font-extrabold text-[#0B2E26]">
                  {price === null ? "Price unavailable" : formatPrice(price)}
                </span>

                {oldPrice > price && (
                  <span className="text-lg text-gray-400 line-through">
                    {formatPrice(oldPrice)}
                  </span>
                )}

                {hasDiscount && oldPrice > price && (
                  <span className="rounded-lg bg-emerald-50 px-2.5 py-1 text-xs font-bold text-[#00A86B]">
                    Save {formatPrice(oldPrice - price)}
                  </span>
                )}
              </div>

              <div className="my-6 h-px bg-gray-100" />

              {/* Description */}
              <div>
                <h2 className="mb-2 text-sm font-bold uppercase tracking-wider text-gray-500">
                  Description
                </h2>
                <p className="text-sm leading-7 text-gray-600 sm:text-base">
                  {product.description ||
                    "No description available for this product."}
                </p>
              </div>

              {variants.length > 0 && (
                <div className="mt-4">
                  <label className="text-sm font-semibold text-gray-700">
                    Variant
                    <select value={selectedVariant?.id ?? ""} onChange={(e) => { setVariantId(e.target.value); setQuantity(1); }}
                      className="mt-1 block w-full rounded-lg border border-gray-200 p-2">
                      {variants.map((v) => (
                        <option key={v.id} value={v.id}>
                          {v.sku} · {formatPrice(v.price)} · {v.stock_quantity} available
                          {Object.entries(v.attributes || {}).map(([key, value]) => ` · ${key}: ${value}`).join("")}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
              )}
              {/* Availability */}
              <div className="mt-6 flex items-center gap-2">
                <span
                  className={`h-2.5 w-2.5 rounded-full ${
                    inStock ? "bg-emerald-500" : "bg-red-500"
                  }`}
                />
                <span
                  className={`text-sm font-semibold ${
                    inStock ? "text-emerald-700" : "text-red-600"
                  }`}
                >
                  {inStock
                    ? stockCount !== null
                      ? `In Stock (${stockCount} available)`
                      : "In Stock"
                    : "Out of Stock"}
                </span>
              </div>

              {/* Quantity & Actions */}
              <div className="mt-7 flex flex-col gap-3 sm:flex-row sm:items-center">
                {inStock && (
                  <div className="flex w-fit items-center rounded-xl border border-gray-200 bg-gray-50">
                    <button
                      type="button"
                      onClick={handleDecrease}
                      disabled={quantity <= 1}
                      aria-label="Decrease quantity"
                      className="cursor-pointer rounded-l-xl p-3 text-gray-600 transition hover:bg-emerald-50 hover:text-[#00A86B] disabled:cursor-not-allowed disabled:opacity-40"
                    >
                      <Minus size={16} />
                    </button>

                    <span className="min-w-10 text-center text-sm font-bold text-[#0B2E26]">
                      {quantity}
                    </span>

                    <button
                      type="button"
                      onClick={handleIncrease}
                      disabled={stockCount !== null && quantity >= stockCount}
                      aria-label="Increase quantity"
                      className="cursor-pointer rounded-r-xl p-3 text-gray-600 transition hover:bg-emerald-50 hover:text-[#00A86B] disabled:cursor-not-allowed disabled:opacity-40"
                    >
                      <Plus size={16} />
                    </button>
                  </div>
                )}

                <button
                  type="button"
                  onClick={handleAddToCart}
                  disabled={!inStock}
                  className="flex flex-1 cursor-pointer items-center justify-center gap-2 rounded-xl bg-[#0B2E26] px-6 py-3.5 text-sm font-bold text-white transition hover:bg-emerald-600 disabled:cursor-not-allowed disabled:bg-gray-300"
                >
                  {addedToCart ? (
                    <>
                      <Check size={18} />
                      Added to Cart
                    </>
                  ) : (
                    <>
                      <ShoppingCart size={18} />
                      {inStock ? "Add to Cart" : "Out of Stock"}
                    </>
                  )}
                </button>

                <button
                  type="button"
                  onClick={() => dispatch(toggleWishlist(product))}
                  aria-label="Toggle wishlist"
                  className={`flex h-12 w-12 shrink-0 cursor-pointer items-center justify-center rounded-xl border transition ${
                    wishlisted
                      ? "border-red-200 bg-red-50 text-red-500"
                      : "border-gray-200 bg-white text-gray-600 hover:border-emerald-200 hover:bg-emerald-50 hover:text-[#00A86B]"
                  }`}
                >
                  <Heart
                    size={20}
                    className={wishlisted ? "fill-red-500 text-red-500" : ""}
                  />
                </button>
              </div>

              {/* Store Guarantees */}
              <div className="mt-8 grid grid-cols-1 gap-3 border-t border-gray-100 pt-6 sm:grid-cols-2">
                <div className="flex items-center gap-3 rounded-xl bg-gray-50 p-3.5">
                  <Truck size={20} className="shrink-0 text-[#00A86B]" />
                  <div>
                    <p className="text-xs font-bold text-[#0B2E26]">
                      Fast Delivery
                    </p>
                    <p className="text-xs text-gray-500">Across Algeria</p>
                  </div>
                </div>

                <div className="flex items-center gap-3 rounded-xl bg-gray-50 p-3.5">
                  <ShieldCheck size={20} className="shrink-0 text-[#00A86B]" />
                  <div>
                    <p className="text-xs font-bold text-[#0B2E26]">
                      Quality Guarantee
                    </p>
                    <p className="text-xs text-gray-500">
                      100% Authentic Product
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Back Link */}
        <div className="mt-6">
          <Link
            to="/products"
            className="inline-flex cursor-pointer items-center gap-2 text-sm font-semibold text-gray-600 transition hover:text-[#00A86B]"
          >
            <ArrowLeft size={16} />
            Back to All Products
          </Link>
        </div>

        {/* Related Products */}
        {relatedProducts.length > 0 && (
          <section className="mt-12">
            <div className="mb-6 flex items-end justify-between gap-4">
              <div>
                <p className="mb-1 text-xs font-bold uppercase tracking-wider text-emerald-600">
                  More in {category}
                </p>
                <h2 className="text-2xl font-extrabold text-[#0B2E26]">
                  Related Products
                </h2>
              </div>

              <Link
                to="/products"
                state={{ selectedCategory: { id: product.category_id, name: category } }}
                onClick={handleCategoryClick}
                className="cursor-pointer text-sm font-semibold text-[#00A86B] transition hover:underline"
              >
                View All
              </Link>
            </div>

            <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6">
              {relatedProducts.map((item) => (
                <ProductCard key={getProductId(item)} product={item} />
              ))}
            </div>
          </section>
        )}
      </div>
    </main>
  );
}

export default function ProductDetailsPage() {
  const { id } = useParams();

  const dispatch = useDispatch();
  const products = useSelector((state) => state.Product.Allproducts);
  const product = useSelector((state) => state.Product.details[String(id)]);
  const status = useSelector((state) => state.Product.detailStatus[String(id)]);
  const error = useSelector((state) => state.Product.detailErrors[String(id)]);
  useEffect(() => {
    if (id && !status) dispatch(fetchProductDetails(id));
  }, [dispatch, id, status]);

  const relatedProducts = useMemo(() => {
    if (!product?.category) return [];
    const currentId = String(getProductId(product));
    return products
      .filter(
        (item) =>
          String(item?.category_id) === String(product.category_id) &&
          String(getProductId(item)) !== currentId
      )
      .slice(0, 6);
  }, [products, product]);

  if (!product && status !== "error") return <main className="py-16 text-center">Loading product...</main>;
  if (!product && error) return <main className="py-16 text-center text-red-600">{error}</main>;
  if (!product) {
    return (
      <main className="min-h-screen bg-gray-50 px-4 py-16 sm:px-6 lg:px-10">
        <div className="mx-auto max-w-xl rounded-2xl border border-gray-100 bg-white px-6 py-16 text-center shadow-sm">
          <div className="mx-auto mb-6 flex h-20 w-20 items-center justify-center rounded-full bg-emerald-50 text-[#00A86B]">
            <PackageX size={40} />
          </div>

          <h1 className="text-2xl font-extrabold text-[#0B2E26]">
            Product Not Found
          </h1>

          <p className="mx-auto mt-3 max-w-md text-sm leading-6 text-gray-500">
            We couldn&apos;t find the product you&apos;re looking for. It may
            have been removed or the link may be invalid.
          </p>

          <div className="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
            <Link
              to="/products"
              className="inline-flex cursor-pointer items-center justify-center gap-2 rounded-xl bg-[#0B2E26] px-6 py-3 text-sm font-bold text-white transition hover:bg-emerald-600"
            >
              <ArrowLeft size={16} />
              Browse Products
            </Link>

            <Link
              to="/"
              className="inline-flex cursor-pointer items-center justify-center rounded-xl border border-gray-200 px-6 py-3 text-sm font-bold text-[#0B2E26] transition hover:border-[#00A86B] hover:text-[#00A86B]"
            >
              Go to Home
            </Link>
          </div>
        </div>
      </main>
    );
  }

  return (
    <ProductDetailsContent
      key={String(getProductId(product))}
      product={product}
      relatedProducts={relatedProducts}
    />
  );
}
