
import { useState } from "react";
import {
  SlidersHorizontal,
  ChevronDown,
  RotateCcw,
  ArrowUpDown,

} from "lucide-react";
import { useSelector } from "react-redux";

function ProductFilter() {

  const categoryList = useSelector((state) => state.Category.categorys);


  const [category, setCategory] = useState(categoryList ? categoryList[0] : "All");
  const [minPrice, setMinPrice] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [sort, setSort] = useState("default");


  const resetFilters = () => {
    setCategory("All");
    setMinPrice("");
    setMaxPrice("");
    setSort("default");
  };

  return (
    <div className="w-full">

      {/* FILTER BAR */}
      <div className="mx-3 mb-8 flex flex-col gap-4 rounded-xl border border-gray-200 bg-white p-4 shadow-sm sm:mx-5 lg:mx-10 lg:flex-row lg:items-center lg:justify-between">

        <div className="flex flex-wrap items-center gap-3">

          {/* TITLE */}
          <div className="flex items-center gap-2">
            <SlidersHorizontal size={19} className="text-[#00A86B]" />
            <span className="text-sm font-bold text-gray-800">
              Filter By:
            </span>
          </div>

          {/* CATEGORY */}
          <div className="relative">
            <select
              value={categoryList[0] ? category : "All"}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full cursor-pointer appearance-none rounded-lg border border-gray-200 bg-white py-2.5 pl-3 pr-9 text-sm text-gray-700 outline-none transition hover:border-[#00A86B] focus:border-[#00A86B] sm:w-48"
            >
              {categoryList.map((cat) => (
                <option key={cat.id} value={cat.name}>
                  {cat.name}
                </option>
              ))}

            </select>

            <ChevronDown
              size={15}
              className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-gray-400"
            />
          </div>

          {/* PRICE */}
          <div className="flex items-center gap-2">
            <input
              type="number"
              min="0"
              placeholder="Min DA"
              value={minPrice}
              onChange={(e) => setMinPrice(e.target.value)}
              className="w-24 rounded-lg border border-gray-200 bg-white px-3 py-2.5 text-sm text-gray-700 outline-none transition focus:border-[#00A86B]"
            />

            <span className="text-gray-400">-</span>

            <input
              type="number"
              min="0"
              placeholder="Max DA"
              value={maxPrice}
              onChange={(e) => setMaxPrice(e.target.value)}
              className="w-24 rounded-lg border border-gray-200 bg-white px-3 py-2.5 text-sm text-gray-700 outline-none transition focus:border-[#00A86B]"
            />
          </div>

          {/* RESET */}
          <button
            onClick={resetFilters}
            className="inline-flex cursor-pointer items-center gap-1 text-xs font-semibold text-gray-500 transition hover:text-[#00A86B]"
          >
            <RotateCcw size={13} />
            Reset
          </button>

        </div>

        {/* SORTING */}
        <div className="flex items-center gap-2">
          <ArrowUpDown size={17} className="text-[#00A86B]" />

          <select
            value={sort}
            onChange={(e) => setSort(e.target.value)}
            className="w-full cursor-pointer rounded-lg border border-gray-200 bg-white px-3 py-2.5 text-sm text-gray-700 outline-none transition hover:border-[#00A86B] focus:border-[#00A86B] sm:w-52"
          >
            <option value="default">Default Sorting</option>
            <option value="low">Price: Low to High</option>
            <option value="high">Price: High to Low</option>
            <option value="name">Name: A to Z</option>
          </select>
        </div>

      </div>


    </div>
  );
}

export default ProductFilter;
