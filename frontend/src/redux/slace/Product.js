



import { createSlice } from "@reduxjs/toolkit";

// ALL PRODUCTS
const Allproducts = [
  // ELECTRONICS
  {
    id: 1,
    name: "Wireless Headphones",
    category: "Electronics",
    image: "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=600",
    description: "Premium wireless headphones with high quality sound.",
    price: 8500,
    oldPrice: 12000,
    discount: 29,
    stock: 25,
    rating: 4.8,
    reviews: 120,
    isNew: true,
  },
  {
    id: 2,
    name: "Premium Camera",
    category: "Electronics",
    image: "https://images.unsplash.com/photo-1516035069371-29a1b244cc32?w=600",
    description: "Professional digital camera with advanced photography features.",
    price: 69900,
    oldPrice: 85000,
    discount: 18,
    stock: 10,
    rating: 4.9,
    reviews: 85,
    isNew: false,
  },
  {
    id: 3,
    name: "Gaming Laptop",
    category: "Electronics",
    image: "https://images.unsplash.com/photo-1593642632823-8f785ba67e45?w=600",
    description: "Powerful gaming laptop for gaming and professional work.",
    price: 185000,
    oldPrice: 210000,
    discount: 12,
    stock: 8,
    rating: 4.9,
    reviews: 95,
    isNew: true,
  },
  {
    id: 4,
    name: "Smart TV 55 Inch",
    category: "Electronics",
    image: "https://images.unsplash.com/photo-1593359677879-a4bb92f829d1?w=600",
    description: "4K Ultra HD Smart TV with excellent picture quality.",
    price: 95000,
    oldPrice: 110000,
    discount: 14,
    stock: 12,
    rating: 4.7,
    reviews: 70,
    isNew: false,
  },
  {
    id: 5,
    name: "Bluetooth Speaker",
    category: "Electronics",
    image: "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=600",
    description: "Portable Bluetooth speaker with powerful bass.",
    price: 6500,
    oldPrice: 8500,
    discount: 24,
    stock: 30,
    rating: 4.6,
    reviews: 65,
    isNew: true,
  },

  // PHONES & TABLETS
  {
    id: 6,
    name: "iPhone 15 Pro Max",
    category: "Phones & Tablets",
    image: "https://images.unsplash.com/photo-1592899677977-9c10ca588bbd?w=600",
    description: "Apple iPhone 15 Pro Max with advanced camera and performance.",
    price: 220000,
    oldPrice: 240000,
    discount: 8,
    stock: 15,
    rating: 4.9,
    reviews: 210,
    isNew: true,
  },
  {
    id: 7,
    name: "Samsung Galaxy S25",
    category: "Phones & Tablets",
    image: "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=600",
    description: "Samsung Galaxy smartphone with stunning display.",
    price: 180000,
    oldPrice: 200000,
    discount: 10,
    stock: 18,
    rating: 4.8,
    reviews: 150,
    isNew: true,
  },
  {
    id: 8,
    name: "iPad Pro",
    category: "Phones & Tablets",
    image: "https://images.unsplash.com/photo-1544244015-0df4b3ffc6b0?w=600",
    description: "Apple iPad Pro with powerful performance and Retina display.",
    price: 145000,
    oldPrice: 160000,
    discount: 9,
    stock: 9,
    rating: 4.8,
    reviews: 90,
    isNew: false,
  },

  // COMPUTERS
  {
    id: 9,
    name: "MacBook Pro M3",
    category: "Computers",
    image: "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600",
    description: "Apple MacBook Pro with M3 chip and high performance.",
    price: 280000,
    oldPrice: 310000,
    discount: 10,
    stock: 7,
    rating: 4.9,
    reviews: 130,
    isNew: true,
  },
  {
    id: 10,
    name: "Mechanical Gaming Keyboard",
    category: "Computers",
    image: "https://images.unsplash.com/photo-1587829741301-dc798b83add3?w=600",
    description: "RGB mechanical keyboard designed for gaming.",
    price: 9500,
    oldPrice: 12000,
    discount: 20,
    stock: 35,
    rating: 4.7,
    reviews: 110,
    isNew: false,
  },

  // ACCESSORIES
  {
    id: 11,
    name: "Smart Watch Series 8",
    category: "Accessories",
    image: "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=600",
    description: "Smart watch with fitness tracking and notifications.",
    price: 13500,
    oldPrice: 18000,
    discount: 25,
    stock: 20,
    rating: 4.8,
    reviews: 180,
    isNew: true,
  },
  {
    id: 12,
    name: "Modern Sunglasses",
    category: "Accessories",
    image: "https://images.unsplash.com/photo-1511499767150-a48a237f0083?w=600",
    description: "Modern sunglasses with stylish design.",
    price: 4900,
    oldPrice: 7000,
    discount: 30,
    stock: 40,
    rating: 4.5,
    reviews: 75,
    isNew: false,
  },
  {
    id: 13,
    name: "Wireless Mouse",
    category: "Accessories",
    image: "https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=600",
    description: "Ergonomic wireless mouse for work and gaming.",
    price: 3500,
    oldPrice: 4500,
    discount: 22,
    stock: 50,
    rating: 4.6,
    reviews: 95,
    isNew: true,
  },

  // FASHION
  {
    id: 14,
    name: "Premium Sneakers",
    category: "Fashion",
    image: "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=600",
    description: "Comfortable premium sneakers for everyday use.",
    price: 10500,
    oldPrice: 15000,
    discount: 30,
    stock: 30,
    rating: 4.8,
    reviews: 200,
    isNew: true,
  },
  {
    id: 15,
    name: "Modern Backpack",
    category: "Fashion",
    image: "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=600",
    description: "Stylish backpack with multiple storage compartments.",
    price: 6500,
    oldPrice: 9000,
    discount: 28,
    stock: 25,
    rating: 4.6,
    reviews: 90,
    isNew: false,
  },
  {
    id: 16,
    name: "Classic Hoodie",
    category: "Fashion",
    image: "https://images.unsplash.com/photo-1556821840-3a63f95609a7?w=600",
    description: "Comfortable cotton hoodie with modern design.",
    price: 5500,
    oldPrice: 7000,
    discount: 21,
    stock: 40,
    rating: 4.5,
    reviews: 60,
    isNew: true,
  },

  // HOME & KITCHEN
  {
    id: 17,
    name: "Modern Coffee Machine",
    category: "Home & Kitchen",
    image: "https://images.unsplash.com/photo-1495474472287-4d71bcdd2085?w=600",
    description: "Modern coffee machine for delicious coffee at home.",
    price: 18000,
    oldPrice: 22000,
    discount: 18,
    stock: 15,
    rating: 4.7,
    reviews: 100,
    isNew: true,
  },
  {
    id: 18,
    name: "Modern Table Lamp",
    category: "Home & Kitchen",
    image: "https://images.unsplash.com/photo-1507473885765-e6ed057f782c?w=600",
    description: "Elegant modern table lamp for home decoration.",
    price: 4500,
    oldPrice: 6000,
    discount: 25,
    stock: 22,
    rating: 4.6,
    reviews: 55,
    isNew: false,
  },

  // BOOKS
  {
    id: 19,
    name: "Clean Code",
    category: "Books",
    image: "https://images.unsplash.com/photo-1544947950-fa07a98d237f?w=600",
    description: "A practical guide to writing clean and maintainable code.",
    price: 3500,
    oldPrice: 4500,
    discount: 22,
    stock: 45,
    rating: 4.9,
    reviews: 320,
    isNew: false,
  },
  {
    id: 20,
    name: "The Pragmatic Programmer",
    category: "Books",
    image: "https://images.unsplash.com/photo-1512820790803-83ca734da794?w=600",
    description: "Essential programming principles for software developers.",
    price: 4200,
    oldPrice: 5000,
    discount: 16,
    stock: 30,
    rating: 4.8,
    reviews: 210,
    isNew: true,
  },

  // GAMING & LEISURE
  {
    id: 21,
    name: "PlayStation 5",
    category: "Gaming & Leisure",
    image: "https://images.unsplash.com/photo-1606813907291-d86efa9b94db?w=600",
    description: "Sony PlayStation 5 gaming console.",
    price: 115000,
    oldPrice: 130000,
    discount: 12,
    stock: 10,
    rating: 4.9,
    reviews: 270,
    isNew: true,
  },
  {
    id: 22,
    name: "Gaming Controller",
    category: "Gaming & Leisure",
    image: "https://images.unsplash.com/photo-1592840496694-26d035b52b48?w=600",
    description: "Wireless gaming controller with ergonomic design.",
    price: 8500,
    oldPrice: 10000,
    discount: 15,
    stock: 25,
    rating: 4.7,
    reviews: 130,
    isNew: false,
  },

  // FOOD
  {
    id: 23,
    name: "Premium Coffee Beans",
    category: "Food",
    image: "https://images.unsplash.com/photo-1559056199-641a0ac8b55e?w=600",
    description: "Premium roasted coffee beans with rich aroma.",
    price: 2200,
    oldPrice: 2800,
    discount: 21,
    stock: 60,
    rating: 4.8,
    reviews: 80,
    isNew: true,
  },
  {
    id: 24,
    name: "Premium Chocolate",
    category: "Food",
    image: "https://images.unsplash.com/photo-1548907040-4d42c0e3a3d6?w=600",
    description: "Delicious premium chocolate gift box.",
    price: 1800,
    oldPrice: 2200,
    discount: 18,
    stock: 70,
    rating: 4.7,
    reviews: 65,
    isNew: false,
  },

  // JEWELRY & WATCHES
  {
    id: 25,
    name: "Classic Wrist Watch",
    category: "Jewelry & Watches",
    image: "https://images.unsplash.com/photo-1524592094714-0f0654e20314?w=600",
    description: "Elegant classic wrist watch with premium design.",
    price: 22000,
    oldPrice: 28000,
    discount: 21,
    stock: 18,
    rating: 4.8,
    reviews: 100,
    isNew: true,
  },
  {
    id: 26,
    name: "Silver Bracelet",
    category: "Jewelry & Watches",
    image: "https://images.unsplash.com/photo-1611591437281-460bfbe1220a?w=600",
    description: "Elegant silver bracelet with a modern design.",
    price: 7500,
    oldPrice: 9500,
    discount: 21,
    stock: 20,
    rating: 4.6,
    reviews: 70,
    isNew: false,
  },
];



const DEFAULT_FILTERS = {
  category: "All",
  minPrice: "",
  maxPrice: "",
  sort: "default",
};

const cloneProducts = (products) =>
  Array.isArray(products) ? products.map((product) => ({ ...product })) : [];

const normalizeFilters = (payload = {}) => ({
  category: payload?.category || "All",
  minPrice:
    payload?.minPrice !== null &&
    payload?.minPrice !== undefined &&
    String(payload.minPrice).trim() !== ""
      ? String(payload.minPrice)
      : "",
  maxPrice:
    payload?.maxPrice !== null &&
    payload?.maxPrice !== undefined &&
    String(payload.maxPrice).trim() !== ""
      ? String(payload.maxPrice)
      : "",
  sort: payload?.sort || "default",
});

/**
 * Applies category, price range, and sort filters to a fresh copy of sourceProducts
 * without mutating the original array or product objects.
 */
const applyProductFilters = (sourceProducts, filters) => {
  let products = cloneProducts(sourceProducts);
  const { category, minPrice, maxPrice, sort } = filters || DEFAULT_FILTERS;

  if (category && category !== "All") {
    products = products.filter((product) => product?.category === category);
  }

  if (minPrice !== "") {
    const parsedMin = Number(minPrice);
    if (!Number.isNaN(parsedMin)) {
      products = products.filter(
        (product) => Number(product?.price ?? 0) >= parsedMin
      );
    }
  }

  if (maxPrice !== "") {
    const parsedMax = Number(maxPrice);
    if (!Number.isNaN(parsedMax)) {
      products = products.filter(
        (product) => Number(product?.price ?? 0) <= parsedMax
      );
    }
  }

  if (sort === "low") {
    products.sort((a, b) => Number(a?.price ?? 0) - Number(b?.price ?? 0));
  } else if (sort === "high") {
    products.sort((a, b) => Number(b?.price ?? 0) - Number(a?.price ?? 0));
  } else if (sort === "name") {
    products.sort((a, b) =>
      String(a?.name ?? "").localeCompare(String(b?.name ?? ""))
    );
  }

  return products;
};

const initialAllProducts = cloneProducts(Allproducts);
const initialBestDeals = cloneProducts(
  Allproducts.filter((product) => product.discount >= 15)
);
const initialNewArrivals = cloneProducts(
  Allproducts.filter((product) => product.isNew === true)
);

const initialState = {
  // Products page independent state
  Allproducts: initialAllProducts,
  FilteredProducts: cloneProducts(initialAllProducts),
  productsFilters: { ...DEFAULT_FILTERS },

  // Best Deals page independent state
  AllBestDeals: initialBestDeals,
  BestDealsProducts: cloneProducts(initialBestDeals),
  bestDealsFilters: { ...DEFAULT_FILTERS },

  // New Arrivals independent state
  AllNewArrivals: initialNewArrivals,
  NewArrivalsProducts: cloneProducts(initialNewArrivals),
  newArrivalsFilters: { ...DEFAULT_FILTERS },
};

const productSlice = createSlice({
  name: "Product",
  initialState,

  reducers: {
    // Products page filters (independent)
    selectCategory: (state, action) => {
      const rawCategory = action.payload;
      const category =
        typeof rawCategory === "object"
          ? rawCategory?.name || "All"
          : rawCategory || "All";
      const normalized = normalizeFilters({
        ...DEFAULT_FILTERS,
        category,
      });
      state.productsFilters = normalized;
      state.FilteredProducts = applyProductFilters(state.Allproducts, normalized);
    },

    filterProducts: (state, action) => {
      const normalized = normalizeFilters(action.payload);
      state.productsFilters = normalized;
      state.FilteredProducts = applyProductFilters(state.Allproducts, normalized);
    },

    resetFilters: (state) => {
      state.productsFilters = { ...DEFAULT_FILTERS };
      state.FilteredProducts = cloneProducts(state.Allproducts);
    },

    // Best Deals page filters (independent)
    filterBestDeals: (state, action) => {
      const normalized = normalizeFilters(action.payload);
      state.bestDealsFilters = normalized;
      state.BestDealsProducts = applyProductFilters(
        state.AllBestDeals,
        normalized
      );
    },

    resetBestDealsFilters: (state) => {
      state.bestDealsFilters = { ...DEFAULT_FILTERS };
      state.BestDealsProducts = cloneProducts(state.AllBestDeals);
    },

    // New Arrivals filters (independent)
    filterNewArrivals: (state, action) => {
      const normalized = normalizeFilters(action.payload);
      state.newArrivalsFilters = normalized;
      state.NewArrivalsProducts = applyProductFilters(
        state.AllNewArrivals,
        normalized
      );
    },

    resetNewArrivalsFilters: (state) => {
      state.newArrivalsFilters = { ...DEFAULT_FILTERS };
      state.NewArrivalsProducts = cloneProducts(state.AllNewArrivals);
    },
  },
});

export const {
  selectCategory,
  filterProducts,
  resetFilters,
  filterBestDeals,
  resetBestDealsFilters,
  filterNewArrivals,
  resetNewArrivalsFilters,
} = productSlice.actions;

export default productSlice.reducer;
